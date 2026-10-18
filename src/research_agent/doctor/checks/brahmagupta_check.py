"""Checks that the brahmagupta backtesting engine is installed, because the run_backtest tool and the analysts' studies use it.

Typical usage example:

  result = BrahmaguptaCheck().run()
"""

import importlib.metadata
import importlib.util

from research_agent.doctor import doctor_check


class BrahmaguptaCheck(doctor_check.DoctorCheck):
    """Checks the backtesting engine."""

    name = 'Backtesting engine (brahmagupta)'

    def run(self) -> doctor_check.CheckResult:
        """Looks for the brahmagupta package in the gateway's Python.

        Returns:
            doctor_check.CheckResult: OK with its version when installed, failed with the install command otherwise.
        """
        if importlib.util.find_spec('brahmagupta') is None:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.FAILED,
                'brahmagupta is not installed; run: .venv/bin/pip install -e ../brahmagupta',
            )
        version = importlib.metadata.version('brahmagupta')
        return doctor_check.CheckResult(
            doctor_check.CheckStatus.OK,
            f'brahmagupta {version} is installed.',
        )
