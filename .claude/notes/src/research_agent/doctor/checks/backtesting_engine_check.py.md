# doctor/checks/backtesting_engine_check.py

The engine is not listed in pyproject.toml's dependencies, for the same reason tradingmachine is not: both are sibling projects installed in editable mode from `../`, and neither is published to a package index. The check makes a missing install visible in `doctor` rather than as a failed `run_backtest` call.

Until 2026-10-29 this was `brahmagupta_check.py`, which looked for the separate brahmagupta project. brahmagupta moved into data-and-analytics as `data_and_analytics.backtesting` in that project's Phase 2, and on 2026-10-29 research-agent was repointed to it and the brahmagupta folder deleted. data-and-analytics is installed with `--no-deps`, because the backtesting package needs only numpy, pandas and statsmodels, which research-agent already pins to the same versions, and the rest of data-and-analytics' dependencies would only risk clashing with research-agent's own pins.

The check looks for `data_and_analytics` before `data_and_analytics.backtesting`, because `find_spec` of a submodule imports its parent and raises when the parent is missing.
