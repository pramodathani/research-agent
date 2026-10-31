"""Checks that the shared backtesting engine is installed, because the run_backtest tool and the Research Analysts' studies use it.

The engine is the data_and_analytics.backtesting package of the data-and-analytics project beside this one.

Typical usage example:

  result = BacktestingEngineCheck().run()
"""

import importlib.metadata
import importlib.util

from research_agent.doctor import doctor_check


class BacktestingEngineCheck(doctor_check.DoctorCheck):
    """Checks the backtesting engine."""

    name = 'Backtesting engine'

    def run(self) -> doctor_check.CheckResult:
        """Looks for the data_and_analytics.backtesting package in the gateway's Python.

        Returns:
            doctor_check.CheckResult: OK with its version when installed, failed with the install command otherwise.
        """
        if importlib.util.find_spec('data_and_analytics') is None:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.FAILED,
                'data_and_analytics.backtesting is not installed; run: .venv/bin/pip install -e ../data-and-analytics --no-deps',
            )
        if importlib.util.find_spec('data_and_analytics.backtesting') is None:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.FAILED,
                'data-and-analytics is installed but has no backtesting package; update ../data-and-analytics',
            )
        version = importlib.metadata.version('data-and-analytics')
        return doctor_check.CheckResult(
            doctor_check.CheckStatus.OK,
            f'data_and_analytics.backtesting from data-and-analytics {version} is installed.',
        )
