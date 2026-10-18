# doctor/checks/brahmagupta_check.py

brahmagupta is not listed in pyproject.toml's dependencies, for the same reason tradingmachine is not: both are sibling projects installed in editable mode from `../`, and neither is published to a package index yet. The check makes a missing install visible in `doctor` rather than as a failed `run_backtest` call. When brahmagupta is published on GitHub, pyproject.toml can name it with a `git+https` URL instead.
