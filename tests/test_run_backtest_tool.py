"""Tests for the run_backtest tool, run against the real bwrap and backtesting engine."""

import asyncio
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

from research_agent.tools import bash_sandbox
from research_agent.tools import path_policy
from research_agent.tools import run_backtest_tool

pytestmark = pytest.mark.skipif(
    shutil.which('bwrap') is None
    or importlib.util.find_spec('data_and_analytics.backtesting') is None,
    reason='bwrap or the backtesting engine is not installed',
)


class BacktestFolders:
    """A Research Analyst folder with a project holding a small returns and weights table.

    Attributes:
        research_analyst_directory: The Research Analyst's folder.
        project_directory: The project folder.
        tool: The run_backtest tool for this Research Analyst.
    """

    def __init__(self, root: Path):
        """Builds the folders, the tables and the tool.

        Args:
            root (Path): A temporary folder.
        """
        self.research_analyst_directory = root / 'research_analyst'
        self.project_directory = root / 'project'
        (self.project_directory / 'data').mkdir(parents=True)
        months = pd.period_range('2024-01', periods=6, freq='M')
        returns = pd.DataFrame(
            {
                'INFY': [0.02, -0.01, 0.03, 0.01, -0.02, 0.04],
                'TCS': [0.01, 0.01, 0.0, 0.02, -0.01, 0.0],
            },
            index=[str(month) for month in months],
        )
        weights = pd.DataFrame(
            {
                'INFY': [0.5] * 6,
                'TCS': [0.5] * 6,
            },
            index=returns.index,
        )
        returns.to_csv(self.project_directory / 'data' / 'returns.csv')
        weights.to_csv(self.project_directory / 'data' / 'weights.csv')
        sandbox = bash_sandbox.BashSandbox(
            self.research_analyst_directory / 'scratch',
            [],
            project_directory=self.project_directory,
        )
        policy = path_policy.PathPolicy(
            self.research_analyst_directory,
            [],
            self.project_directory,
        )
        self.tool = run_backtest_tool.RunBacktestTool(sandbox, policy)

    def arguments(
        self,
        output_folder: Path,
    ) -> run_backtest_tool.RunBacktestArguments:
        """The tool's arguments for the project's tables.

        Args:
            output_folder (Path): Where the results should go.

        Returns:
            run_backtest_tool.RunBacktestArguments: The arguments.
        """
        return run_backtest_tool.RunBacktestArguments(
            returns_path=str(self.project_directory / 'data' / 'returns.csv'),
            weights_path=str(self.project_directory / 'data' / 'weights.csv'),
            output_folder=str(output_folder),
        )


class TestRunBacktestTool:
    """The tool runs the backtesting engine in the sandbox and returns its report."""

    def test_backtest_writes_results_in_the_project(
        self,
        tmp_path: Path,
    ) -> None:
        """A small delivery backtest writes result.json, periods.csv and report.md and returns the report.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        folders = BacktestFolders(tmp_path)
        output = folders.project_directory / 'results' / 'equal'

        result = asyncio.run(folders.tool.run(folders.arguments(output)))
        saved = json.loads((output / 'result.json').read_text())

        assert not result.is_error, result.text
        assert '| Compound annual return after costs |' in result.text
        assert saved['net']['summary']['periods'] == 6
        assert saved['cost_model']['name'] == 'NSE equity delivery'
        assert (output / 'periods.csv').is_file()
        assert f"gateway's {sys.executable}" in folders.tool.description

    def test_results_outside_the_project_are_refused(
        self,
        tmp_path: Path,
    ) -> None:
        """An output folder in the Research Analyst's notes, which the sandbox cannot write, is refused before anything runs.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        folders = BacktestFolders(tmp_path)

        result = asyncio.run(
            folders.tool.run(
                folders.arguments(
                    folders.research_analyst_directory / 'notes' / 'backtest'
                )
            )
        )

        assert result.is_error
        assert 'inside your project' in result.text

    def test_unusable_inputs_report_the_engine_message(
        self,
        tmp_path: Path,
    ) -> None:
        """Weights naming an asset the returns lack come back as an error with the engine's reason.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        folders = BacktestFolders(tmp_path)
        pd.DataFrame(
            {'WIPRO': [1.0]},
            index=['2024-01'],
        ).to_csv(folders.project_directory / 'data' / 'weights.csv')

        result = asyncio.run(
            folders.tool.run(
                folders.arguments(folders.project_directory / 'results')
            )
        )

        assert result.is_error
        assert 'WIPRO' in result.text
