"""Tests for export_instruments and export_prices, with a stand-in for UBI."""

import asyncio
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

from research_agent.market_data import market_data_reader
from research_agent.tools import export_instruments_tool
from research_agent.tools import export_prices_tool
from research_agent.tools import path_policy

_MASTER = [
    {
        'instrument_id': 'nse-infy',
        'symbol': 'INFY',
    },
    {
        'instrument_id': 'nse-tcs',
        'symbol': 'TCS',
    },
    {
        'instrument_id': 'nse-test',
        'symbol': 'NSETEST',
    },
]


class _StandInReader:
    """Answers like UBI: a fixed master, candles for INFY and an error for TCS.

    Attributes:
        batches: The instrument ids of each prices request, in order.
    """

    def __init__(self):
        """Creates the stand-in."""
        self.batches: list[list[str]] = []

    async def call(self, work: Callable[[], Any]) -> Any:
        """Runs the work at once.

        Args:
            work (Callable[[], Any]): The work.

        Returns:
            Any: Its result.
        """
        return work()

    def get(self, path: str, parameters: dict[str, Any] | None = None) -> Any:
        """Answers the instrument master.

        Args:
            path (str): The route.
            parameters (dict[str, Any] | None): Ignored.

        Returns:
            Any: The master rows.
        """
        del path, parameters
        return list(_MASTER)

    def post(self, path: str, body: dict[str, Any]) -> Any:
        """Answers a batch prices request.

        Args:
            path (str): The route.
            body (dict[str, Any]): The request.

        Returns:
            Any: One result per instrument.
        """
        del path
        identifiers = [entry['instrument_id'] for entry in body['instruments']]
        self.batches.append(identifiers)
        results = []
        for index, identifier in enumerate(identifiers):
            if identifier == 'nse-tcs':
                results.append(
                    {
                        'request_index': index,
                        'status': 404,
                        'error': 'no data',
                    }
                )
                continue
            results.append(
                {
                    'request_index': index,
                    'status': 200,
                    'data': {
                        'columns': [
                            'time',
                            'close',
                        ],
                        'candles': [
                            [
                                '2025-12-31T18:30:00+00:00',
                                1500.0,
                            ],
                            [
                                '2026-01-01T18:30:00+00:00',
                                1510.0,
                            ],
                        ],
                    },
                }
            )
        return {
            'results': results,
        }


class _Study:
    """A Research Analyst folder, a project folder and the rules over them.

    Attributes:
        project: The project folder.
        policy: The read and write rules.
    """

    def __init__(self, tmp_path: Path):
        """Creates the folders.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        research_analyst = tmp_path / 'research_analysts' / 'momentum'
        research_analyst.mkdir(parents=True)
        self.project = tmp_path / 'projects' / 'momentum'
        self.project.mkdir(parents=True)
        self.policy = path_policy.PathPolicy(research_analyst, [], self.project)


class TestExportPrices:
    """export_prices saves candles, names what is missing and keeps to the write rules."""

    def test_named_symbols_and_a_symbols_file(self, tmp_path: Path) -> None:
        """INFY is saved with its Indian dates; TCS's error and an unlisted symbol are named.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        (study.project / 'universe.csv').write_text(
            'symbol\nTCS\nGHOST\n', encoding='utf-8'
        )
        tool = export_prices_tool.ExportPricesTool(
            _StandInReader(), study.policy
        )
        output = study.project / 'data' / 'prices.csv'

        result = asyncio.run(
            tool.run(
                export_prices_tool.ExportPricesArguments(
                    exchange='nse',
                    segment='equities',
                    symbols=[
                        'INFY',
                    ],
                    symbols_file=str(study.project / 'universe.csv'),
                    from_date='2026-01-01',
                    to_date='2026-01-31',
                    output_path=str(output),
                )
            )
        )
        saved = pd.read_csv(output)

        assert not result.is_error
        assert 'Saved 2 day candles of 1 instruments' in result.text
        assert 'They run from 2026-01-01 to 2026-01-02' in result.text
        assert '2 of 3 had no candles' in result.text
        assert 'TCS (no data)' in result.text
        assert 'GHOST (not listed in this segment)' in result.text
        assert list(saved['date']) == [
            '2026-01-01',
            '2026-01-02',
        ]
        assert list(saved['symbol']) == [
            'INFY',
            'INFY',
        ]

    def test_whole_segment_leaves_out_test_symbols(
        self, tmp_path: Path
    ) -> None:
        """With no symbols, every listed instrument but the exchange's test symbol is asked for, and Parquet is written.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        reader = _StandInReader()
        tool = export_prices_tool.ExportPricesTool(reader, study.policy)
        output = study.project / 'data' / 'all.parquet'

        result = asyncio.run(
            tool.run(
                export_prices_tool.ExportPricesArguments(
                    exchange='nse',
                    segment='equities',
                    from_date='2026-01-01',
                    to_date='2026-01-31',
                    output_path=str(output),
                )
            )
        )

        assert not result.is_error
        assert (
            '1 exchange test symbols (NSETEST) were left out, so 2 were asked for'
            in result.text
        )
        assert reader.batches == [
            [
                'nse-infy',
                'nse-tcs',
            ],
        ]
        assert len(pd.read_parquet(output)) == 2

    def test_files_outside_the_project_are_refused(
        self, tmp_path: Path
    ) -> None:
        """A file outside the Research Analyst's writable places, or with an unknown ending, is refused before UBI is asked.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        reader = _StandInReader()
        tool = export_prices_tool.ExportPricesTool(reader, study.policy)

        outside = asyncio.run(
            tool.run(
                export_prices_tool.ExportPricesArguments(
                    exchange='nse',
                    segment='equities',
                    symbols=[
                        'INFY',
                    ],
                    from_date='2026-01-01',
                    to_date='2026-01-31',
                    output_path=str(tmp_path / 'elsewhere.parquet'),
                )
            )
        )
        wrong_format = asyncio.run(
            tool.run(
                export_prices_tool.ExportPricesArguments(
                    exchange='nse',
                    segment='equities',
                    symbols=[
                        'INFY',
                    ],
                    from_date='2026-01-01',
                    to_date='2026-01-31',
                    output_path=str(study.project / 'data' / 'prices.xlsx'),
                )
            )
        )

        assert outside.is_error
        assert wrong_format.is_error
        assert reader.batches == []


class TestExportInstruments:
    """export_instruments saves the segment's master."""

    def test_master_is_saved(self, tmp_path: Path) -> None:
        """Every master row is saved, the test symbol included, since the Research Analyst decides what to leave out.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        tool = export_instruments_tool.ExportInstrumentsTool(
            _StandInReader(), study.policy
        )
        output = study.project / 'data' / 'shares.parquet'

        result = asyncio.run(
            tool.run(
                export_instruments_tool.ExportInstrumentsArguments(
                    exchange='nse',
                    segment='equities',
                    output_path=str(output),
                )
            )
        )

        assert 'Saved 3 instruments' in result.text
        assert len(pd.read_parquet(output)) == 3


class TestPrivateConfiguration:
    """tradingmachine's settings are read without entering the process environment."""

    def test_settings_stay_out_of_the_environment(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """The UBI address and a password are read from the file, and neither appears in os.environ.

        Args:
            tmp_path (Path): A temporary folder from pytest.
            monkeypatch (pytest.MonkeyPatch): Clears the variables for this test.
        """
        for name in (
            'TRADINGMACHINE_UBI_BASE_URL',
            'TRADINGMACHINE_MONGODB_PASSWORD',
            'PYTHONPATH',
        ):
            monkeypatch.delenv(name, raising=False)
        environment_file = tmp_path / '.env'
        environment_file.write_text(
            'TRADINGMACHINE_UBI_BASE_URL=http://127.0.0.1:8080\nTRADINGMACHINE_MONGODB_PASSWORD=hunter2\nPYTHONPATH=/somewhere\n',
            encoding='utf-8',
        )

        settings = market_data_reader.PrivateConfiguration(environment_file)

        assert settings.ubi_base_url == 'http://127.0.0.1:8080'
        assert settings.mongodb_password == 'hunter2'
        assert 'TRADINGMACHINE_MONGODB_PASSWORD' not in os.environ
        assert 'PYTHONPATH' not in os.environ
