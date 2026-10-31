"""The export_instruments tool: saves every instrument in one UBI segment to a file.

A study's universe starts from the instrument list, such as every NSE share. The tool asks UBI's instrument master through the gateway's market data reader, so the Research Analyst never handles tradingmachine's credentials, and writes the table where the Research Analyst may write, normally its study's data folder.

Typical usage example:

  tool = ExportInstrumentsTool(reader, policy)
"""

import functools

import pandas as pd
import pydantic
from tradingmachine.unified_broker_interface import exceptions as ubi_exceptions

from research_agent.market_data import (
    market_data_reader as market_data_reader_module,
)
from research_agent.market_data import table_file
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

MASTER_PATH = '/api/instruments/master'


class ExportInstrumentsArguments(pydantic.BaseModel):
    """The arguments of export_instruments.

    Attributes:
        exchange: The exchange, such as "nse" or "bse".
        segment: UBI's segment, such as "equities" or "equity_indices"; tradingmachine's list_segments names them.
        output_path: An absolute path ending in .parquet or .csv, normally in your project's data folder.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    exchange: str = pydantic.Field(min_length=1)
    segment: str = pydantic.Field(min_length=1)
    output_path: str = pydantic.Field(min_length=1)


class ExportInstrumentsTool(tool.Tool):
    """Saves a segment's instrument list."""

    name = 'export_instruments'
    description = "Saves every instrument UBI lists in one segment, such as every NSE share (exchange nse, segment equities) or every NSE index (segment equity_indices), to a .parquet or .csv file where you may write, normally your project's data folder. Use it to build a study's universe. It lists the instruments that exist now; shares delisted in the past are not in it. tradingmachine's list_segments tool names the segments."
    arguments_model = ExportInstrumentsArguments
    timeout_seconds = 300.0

    def __init__(
        self,
        reader: market_data_reader_module.MarketDataReader,
        policy: path_policy_module.PathPolicy,
    ):
        """Creates the tool.

        Args:
            reader (market_data_reader_module.MarketDataReader): Reads from UBI.
            policy (path_policy_module.PathPolicy): The Research Analyst's write rules.
        """
        self._reader = reader
        self._policy = policy
        self._table_file = table_file.TableFile()

    async def run(
        self, arguments: ExportInstrumentsArguments
    ) -> tool.ToolResult:
        """Reads the instrument master and writes it.

        Args:
            arguments (ExportInstrumentsArguments): The segment and the file.

        Returns:
            tool.ToolResult: How many instruments were saved and the table's columns, or why nothing was saved.
        """
        try:
            path = self._policy.writable(arguments.output_path)
            self._table_file.check(path)
        except (
            path_policy_module.PathRefusedError,
            table_file.TableFileError,
        ) as error:
            return tool.ToolResult.error(str(error))
        try:
            rows = await self._reader.call(
                functools.partial(
                    self._reader.get,
                    MASTER_PATH,
                    {
                        'exchange': arguments.exchange,
                        'segment': arguments.segment,
                    },
                )
            )
        except market_data_reader_module.MarketDataError as error:
            return tool.ToolResult.error(str(error))
        except ubi_exceptions.UnifiedBrokerInterfaceError as error:
            return tool.ToolResult.error(f'UBI refused the request: {error}')
        if not rows:
            return tool.ToolResult.error(
                f'UBI lists no instruments for exchange {arguments.exchange!r}, segment {arguments.segment!r}; check the names with list_segments.'
            )
        frame = pd.DataFrame(rows)
        self._table_file.write(frame, path)
        return tool.ToolResult.success(
            f'Saved {len(frame)} instruments of {arguments.exchange} {arguments.segment} to {path}. Columns: {", ".join(frame.columns)}.'
        )
