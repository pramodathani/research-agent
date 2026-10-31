"""The export_prices tool: saves candles for many instruments of one UBI segment to one file.

A study needs years of prices for hundreds or thousands of shares, far more than a tool answer can carry, so this tool writes them to a file instead, normally in the study's data folder. It asks UBI's batch prices route 200 instruments at a time, as the Jegadeesh and Titman study did, through the gateway's market data reader, so the Research Analyst never handles tradingmachine's credentials. The answer says how many rows were saved, which instruments had no candles and why, and the date range covered.

Typical usage example:

  tool = ExportPricesTool(reader, policy)
"""

import functools
from pathlib import Path
from typing import Any, Literal

import pandas as pd
import pydantic
from tradingmachine.unified_broker_interface import exceptions as ubi_exceptions

from research_agent.market_data import (
    market_data_reader as market_data_reader_module,
)
from research_agent.market_data import table_file
from research_agent.tools import export_instruments_tool
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

PRICES_PATH = '/api/instruments/prices'
_BATCH_SIZE = 200
_EXCLUDED_SYMBOL_FRAGMENTS = ('NSETEST',)
_MOST_MISSING_NAMED = 20
_INDIA_TIME_ZONE = 'Asia/Kolkata'
_DATED_INTERVALS = (
    'day',
    'week',
    'month',
)


class ExportPricesArguments(pydantic.BaseModel):
    """The arguments of export_prices.

    Attributes:
        exchange: The exchange, such as "nse".
        segment: UBI's segment, such as "equities" or "equity_indices".
        symbols: The symbols to export; empty with no symbols_file exports the whole segment.
        symbols_file: A .csv or .parquet file with a "symbol" column, such as a universe you saved, or an empty string.
        interval: The candle interval, such as "day" or "5minute".
        from_date: The first day, as YYYY-MM-DD.
        to_date: The last day, as YYYY-MM-DD.
        adjusted: Whether prices are adjusted for splits and bonuses.
        output_path: An absolute path ending in .parquet or .csv, normally in your project's data folder.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    exchange: str = pydantic.Field(min_length=1)
    segment: str = pydantic.Field(min_length=1)
    symbols: list[str] = []
    symbols_file: str = ''
    interval: Literal[
        'day', 'week', 'month', 'minute', '5minute', '15minute', '60minute'
    ] = 'day'
    from_date: str = pydantic.Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    to_date: str = pydantic.Field(pattern=r'^\d{4}-\d{2}-\d{2}$')
    adjusted: bool = True
    output_path: str = pydantic.Field(min_length=1)


class ExportPricesTool(tool.Tool):
    """Saves many instruments' candles."""

    name = 'export_prices'
    description = 'Saves candles for many instruments of one UBI segment to one .parquet or .csv file where you may write, normally your project\'s data folder: the symbols you name, the symbols in a file you saved (a "symbol" column), or with neither the whole segment, such as every NSE share. Each row is one candle with its symbol and instrument id; its time is in UTC, so day, week and month candles also get a date column holding the Indian trading date. Prices are adjusted for splits and bonuses unless you say otherwise, not for dividends. UBI\'s daily history starts around December 2019 and holds only instruments listed now, so it carries survivorship bias; say so in your study, and find older or delisted data elsewhere. The answer lists the instruments that had no candles. A whole segment takes a few minutes.'
    arguments_model = ExportPricesArguments
    timeout_seconds = 1800.0

    def __init__(
        self,
        reader: market_data_reader_module.MarketDataReader,
        policy: path_policy_module.PathPolicy,
    ):
        """Creates the tool.

        Args:
            reader (market_data_reader_module.MarketDataReader): Reads from UBI.
            policy (path_policy_module.PathPolicy): The Research Analyst's read and write rules.
        """
        self._reader = reader
        self._policy = policy
        self._table_file = table_file.TableFile()

    async def run(self, arguments: ExportPricesArguments) -> tool.ToolResult:
        """Looks the instruments up, fetches their candles in batches and writes them.

        Args:
            arguments (ExportPricesArguments): What to export and where.

        Returns:
            tool.ToolResult: A summary of what was saved and what was missing, or why nothing was saved.
        """
        try:
            path = self._policy.writable(arguments.output_path)
            self._table_file.check(path)
            wanted = self._wanted_symbols(arguments)
        except (
            path_policy_module.PathRefusedError,
            table_file.TableFileError,
            ValueError,
        ) as error:
            return tool.ToolResult.error(str(error))
        try:
            master = await self._reader.call(
                functools.partial(
                    self._reader.get,
                    export_instruments_tool.MASTER_PATH,
                    {
                        'exchange': arguments.exchange,
                        'segment': arguments.segment,
                    },
                )
            )
            listed = self._listed(master, wanted)
            if not listed:
                return tool.ToolResult.error(
                    f'None of the instruments asked for is listed in {arguments.exchange} {arguments.segment}.'
                )
            frames = []
            missing: dict[str, str] = {}
            for start in range(0, len(listed), _BATCH_SIZE):
                batch = listed[start : start + _BATCH_SIZE]
                response = await self._reader.call(
                    functools.partial(
                        self._reader.post,
                        PRICES_PATH,
                        self._body(batch, arguments),
                    )
                )
                self._collect(
                    response, batch, frames, missing, arguments.interval
                )
        except market_data_reader_module.MarketDataError as error:
            return tool.ToolResult.error(str(error))
        except ubi_exceptions.UnifiedBrokerInterfaceError as error:
            return tool.ToolResult.error(f'UBI refused a request: {error}')
        not_listed = sorted(set(wanted) - {row['symbol'] for row in listed})
        for symbol in not_listed:
            missing[symbol] = 'not listed in this segment'
        if not frames:
            return tool.ToolResult.error(
                f'No candles came back for any of the {len(listed)} instruments in that range.'
            )
        prices = pd.concat(frames, ignore_index=True)
        self._table_file.write(prices, path)
        asked_count = len(listed) + len(not_listed)
        summary = self._summary(prices, asked_count, missing, path, arguments)
        if not wanted:
            left_out = len(master) - len(listed)
            summary = f'{summary}\nThe segment lists {len(master)} instruments; {left_out} exchange test symbols ({", ".join(_EXCLUDED_SYMBOL_FRAGMENTS)}) were left out, so {len(listed)} were asked for.'
        return tool.ToolResult.success(summary)

    def _wanted_symbols(self, arguments: ExportPricesArguments) -> list[str]:
        """The symbols asked for, from the list and the file; empty means the whole segment.

        Args:
            arguments (ExportPricesArguments): The request.

        Returns:
            list[str]: The symbols, without repeats, in the order given.

        Raises:
            ValueError: The symbols file cannot be read or has no "symbol" column.
            PathRefusedError: The symbols file may not be read.
        """
        symbols = list(arguments.symbols)
        if arguments.symbols_file:
            source = self._policy.readable(arguments.symbols_file)
            if source.suffix.lower() == '.parquet':
                frame = pd.read_parquet(source)
            else:
                frame = pd.read_csv(source)
            if 'symbol' not in frame.columns:
                raise ValueError(
                    f'{arguments.symbols_file} has no "symbol" column.'
                )
            symbols.extend(str(value) for value in frame['symbol'].dropna())
        return list(dict.fromkeys(symbols))

    def _listed(
        self, master: list[dict[str, Any]], wanted: list[str]
    ) -> list[dict[str, Any]]:
        """The master's rows for the wanted symbols, or for every real instrument when none are named.

        Args:
            master (list[dict[str, Any]]): UBI's instrument master for the segment.
            wanted (list[str]): The symbols asked for, or an empty list.

        Returns:
            list[dict[str, Any]]: The rows, each with at least instrument_id and symbol.
        """
        if wanted:
            wanted_set = set(wanted)
            listed = []
            for row in master:
                if row.get('symbol') in wanted_set:
                    listed.append(row)
            return listed
        listed = []
        for row in master:
            symbol = str(row.get('symbol', ''))
            excluded = False
            for fragment in _EXCLUDED_SYMBOL_FRAGMENTS:
                if fragment in symbol:
                    excluded = True
            if not excluded:
                listed.append(row)
        return listed

    def _body(
        self,
        batch: list[dict[str, Any]],
        arguments: ExportPricesArguments,
    ) -> dict[str, Any]:
        """Builds one batch request.

        Args:
            batch (list[dict[str, Any]]): The instruments' master rows.
            arguments (ExportPricesArguments): The interval, range and adjustment.

        Returns:
            dict[str, Any]: The request body.
        """
        named_instruments = []
        for row in batch:
            named_instruments.append(
                {
                    'instrument_id': row['instrument_id'],
                }
            )
        return {
            'instruments': named_instruments,
            'interval': arguments.interval,
            'from': arguments.from_date,
            'to': arguments.to_date,
            'adjusted': 'true' if arguments.adjusted else 'false',
        }

    def _collect(
        self,
        response: dict[str, Any],
        batch: list[dict[str, Any]],
        frames: list[pd.DataFrame],
        missing: dict[str, str],
        interval: str,
    ) -> None:
        """Turns one batch's answer into tables, noting the instruments that had none.

        A day, week or month candle's time is midnight India time written in UTC, which reads as the evening before, so such candles also get a date column holding the Indian trading date.

        Args:
            response (dict[str, Any]): UBI's answer, one result per instrument.
            batch (list[dict[str, Any]]): The instruments' master rows, in request order.
            frames (list[pd.DataFrame]): Gains one table per instrument with candles.
            missing (dict[str, str]): Gains each instrument without candles and why.
            interval (str): The candle interval.
        """
        for result in response['results']:
            row = batch[result['request_index']]
            if result['status'] != 200:
                missing[row['symbol']] = str(
                    result.get('error') or result['status']
                )
                continue
            data = result['data']
            if not data['candles']:
                missing[row['symbol']] = 'no candles in the range'
                continue
            frame = pd.DataFrame(data['candles'], columns=data['columns'])
            if interval in _DATED_INTERVALS and 'time' in frame.columns:
                india_times = pd.to_datetime(
                    frame['time'], utc=True
                ).dt.tz_convert(_INDIA_TIME_ZONE)
                frame.insert(0, 'date', india_times.dt.date)
            frame.insert(0, 'instrument_id', row['instrument_id'])
            frame.insert(0, 'symbol', row['symbol'])
            frames.append(frame)

    def _summary(
        self,
        prices: pd.DataFrame,
        asked_count: int,
        missing: dict[str, str],
        path: Path,
        arguments: ExportPricesArguments,
    ) -> str:
        """Describes what was saved.

        Args:
            prices (pd.DataFrame): The candles saved.
            asked_count (int): How many instruments were asked for, listed or not.
            missing (dict[str, str]): The instruments without candles and why.
            path (Path): The file written.
            arguments (ExportPricesArguments): The request.

        Returns:
            str: The summary.
        """
        with_candles = prices['symbol'].nunique()
        time_column = 'time'
        if 'date' in prices.columns:
            time_column = 'date'
        elif 'time' not in prices.columns:
            time_column = prices.columns[2]
        lines = [
            f'Saved {len(prices)} {arguments.interval} candles of {with_candles} instruments to {path}.',
            f'They run from {prices[time_column].min()} to {prices[time_column].max()}. Columns: {", ".join(prices.columns)}.',
        ]
        if missing:
            named = []
            for symbol, reason in list(missing.items())[:_MOST_MISSING_NAMED]:
                named.append(f'{symbol} ({reason})')
            more = ''
            if len(missing) > _MOST_MISSING_NAMED:
                more = f' and {len(missing) - _MOST_MISSING_NAMED} more'
            lines.append(
                f'{len(missing)} of {asked_count} had no candles: {"; ".join(named)}{more}.'
            )
        return '\n'.join(lines)
