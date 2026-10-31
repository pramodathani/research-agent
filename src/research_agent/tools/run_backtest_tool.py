"""The run_backtest tool: runs one backtest with the shared backtesting engine and writes its results.

The Research Analyst gives a table of asset returns and a table of target weights, both with one row per period and one column per asset, and chooses a cost model. The engine, data-and-analytics' backtesting package, runs as `python -m data_and_analytics.backtesting run` inside the Research Analyst's sandbox, so it can read only what the Research Analyst can and write only to its project and scratch folders. The results folder receives result.json, periods.csv and report.md, and the tool returns report.md's text.

Typical usage example:

  tool = RunBacktestTool(sandbox, policy)
"""

import asyncio
import sys
from pathlib import Path
from typing import Literal

import pydantic

from research_agent.tools import bash_sandbox as bash_sandbox_module
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

_TIMEOUT_SECONDS = 600.0
_MAXIMUM_OUTPUT_CHARACTERS = 12000


class RunBacktestArguments(pydantic.BaseModel):
    """The arguments of run_backtest.

    Attributes:
        returns_path: A .parquet or .csv table of returns, one row per period (such as 2024-03) and one column per asset, empty where an asset has no return.
        weights_path: A .parquet or .csv table of target weights at the start of each period, with the same periods and assets or fewer; missing ones count as zero.
        output_folder: The absolute path of a folder for the results, inside your project folder.
        benchmark_path: A one-column table of the benchmark's returns, such as the NIFTY 500 total return, or None.
        costs: The kind of trade, which decides the Indian charges.
        impact_cost: The assumed market impact per side as a fraction of the value traded.
        brokerage: The brokerage per side as a fraction, or None for the model's default.
        periods_per_year: 12 for monthly returns, about 250 for daily ones.
        newey_west_lags: The lags for the Newey-West t-statistic, or None for the automatic number.
        subperiods: How many consecutive parts to score separately.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    returns_path: str = pydantic.Field(min_length=1)
    weights_path: str = pydantic.Field(min_length=1)
    output_folder: str = pydantic.Field(min_length=1)
    benchmark_path: str | None = None
    costs: Literal['delivery', 'intraday', 'futures', 'options', 'none'] = (
        'delivery'
    )
    impact_cost: float = pydantic.Field(default=0.001, ge=0.0, le=0.1)
    brokerage: float | None = pydantic.Field(default=None, ge=0.0, le=0.1)
    periods_per_year: int = pydantic.Field(default=12, ge=1, le=366)
    newey_west_lags: int | None = pydantic.Field(default=None, ge=1, le=60)
    subperiods: int = pydantic.Field(default=2, ge=1, le=10)


class RunBacktestTool(tool.Tool):
    """Runs a backtest with the shared backtesting engine."""

    name = 'run_backtest'
    description = "Backtests target weights over asset returns with the shared backtesting engine, after Indian trading costs. Give a returns table and a weights table (.parquet or .csv, one row per period such as 2024-03, one column per asset), an output folder in your project, and optionally a benchmark's returns. Costs: delivery (shares held overnight; STT 0.1% each side), intraday, futures (on notional), options (on premium) or none. impact_cost is an assumption: about 0.001 for the 500 most traded shares, 0.003 for all shares. Weights below 1 in total leave cash; negative weights are shorts; a weight on an asset with no return that period earns nothing and is warned about. Writes result.json (everything, ready for the study's website), periods.csv and report.md, and returns the report. In your own Python code (run it with the gateway's {python_executable}, which has the engine, or install it in the study's environment with `pip install -e ~/Projects/data-and-analytics --no-deps`), build monthly returns from an export_prices file with `from data_and_analytics.backtesting.exported_prices import ExportedPrices`, and a Jegadeesh and Titman style portfolio of overlapping cohorts with `from data_and_analytics.backtesting.overlapping_cohorts import OverlappingCohorts`; data_and_analytics.backtesting.backtest, .performance_report and .strategy_comparison give the same engine for grids of strategies."
    arguments_model = RunBacktestArguments

    def __init__(
        self,
        sandbox: bash_sandbox_module.BashSandbox,
        policy: path_policy_module.PathPolicy,
        timeout_seconds: float = _TIMEOUT_SECONDS,
        python_executable: str = sys.executable,
    ):
        """Creates the tool.

        Args:
            sandbox (bash_sandbox_module.BashSandbox): The Research Analyst's sandbox, which the engine runs in.
            policy (path_policy_module.PathPolicy): The Research Analyst's file rules, which give clearer refusals than the sandbox would.
            timeout_seconds (float): How long one backtest may run.
            python_executable (str): The Python that has the backtesting engine installed; the gateway's own by default.
        """
        self.description = RunBacktestTool.description.format(
            python_executable=python_executable
        )
        self._sandbox = sandbox
        self._policy = policy
        self._timeout_seconds = timeout_seconds
        self._python_executable = python_executable

    async def run(self, arguments: RunBacktestArguments) -> tool.ToolResult:
        """Runs the backtest.

        Args:
            arguments (RunBacktestArguments): The inputs and settings.

        Returns:
            tool.ToolResult: The report and where the results are, or why the backtest could not run.
        """
        try:
            command = self._command(arguments)
        except path_policy_module.PathRefusedError as error:
            return tool.ToolResult.error(str(error))
        try:
            process = await asyncio.create_subprocess_exec(
                *self._sandbox.command(command),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except (FileNotFoundError, OSError) as error:
            return tool.ToolResult.error(
                f'The backtest could not start: {error}'
            )
        try:
            output, _ = await asyncio.wait_for(
                process.communicate(),
                timeout=self._timeout_seconds,
            )
        except TimeoutError:
            process.kill()
            await process.wait()
            return tool.ToolResult.error(
                f'The backtest ran longer than {self._timeout_seconds:.0f} seconds and was stopped. For a large grid, run the engine from your own script with job_start.'
            )
        text = output.decode('utf-8', errors='replace').strip()
        text = text[-_MAXIMUM_OUTPUT_CHARACTERS:]
        if process.returncode != 0:
            return tool.ToolResult.error(
                f'The backtesting engine stopped with exit status {process.returncode}:\n{text}'
            )
        return tool.ToolResult.success(
            f'{text}\n\nWritten to {self._output_folder(arguments)}.'
        )

    def _command(self, arguments: RunBacktestArguments) -> list[str]:
        """Builds the backtesting engine's command line with every path checked.

        Args:
            arguments (RunBacktestArguments): The inputs and settings.

        Returns:
            list[str]: The program and its arguments.

        Raises:
            path_policy_module.PathRefusedError: An input is secret, or the output folder is outside the project and scratch folders.
        """
        command = [
            self._python_executable,
            '-m',
            'data_and_analytics.backtesting',
            'run',
            '--returns',
            str(self._policy.readable(arguments.returns_path)),
            '--weights',
            str(self._policy.readable(arguments.weights_path)),
            '--output',
            str(self._output_folder(arguments)),
            '--costs',
            arguments.costs,
            '--impact-cost',
            repr(arguments.impact_cost),
            '--periods-per-year',
            str(arguments.periods_per_year),
            '--subperiods',
            str(arguments.subperiods),
        ]
        if arguments.benchmark_path is not None:
            command.extend(
                [
                    '--benchmark',
                    str(self._policy.readable(arguments.benchmark_path)),
                ]
            )
        if arguments.brokerage is not None:
            command.extend(
                [
                    '--brokerage',
                    repr(arguments.brokerage),
                ]
            )
        if arguments.newey_west_lags is not None:
            command.extend(
                [
                    '--newey-west-lags',
                    str(arguments.newey_west_lags),
                ]
            )
        return command

    def _output_folder(self, arguments: RunBacktestArguments) -> Path:
        """Resolves the output folder, which must be one the sandbox can write.

        Args:
            arguments (RunBacktestArguments): The inputs and settings.

        Returns:
            Path: The folder.

        Raises:
            path_policy_module.PathRefusedError: The folder is outside the project and scratch folders.
        """
        folder = self._policy.writable(arguments.output_folder)
        writable_roots = [self._sandbox.scratch_directory]
        if self._sandbox.project_directory is not None:
            writable_roots.append(self._sandbox.project_directory)
        for root in writable_roots:
            if folder != root and folder.is_relative_to(root):
                return folder
        raise path_policy_module.PathRefusedError(
            f'{arguments.output_folder} cannot hold backtest results; give the absolute path of a folder inside your project, such as <project folder>/results/backtests/<name>.'
        )
