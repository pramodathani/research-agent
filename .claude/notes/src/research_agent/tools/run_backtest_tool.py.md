# tools/run_backtest_tool.py

## Why the engine runs in the sandbox, not the gateway

The tool could import the engine and run it in the gateway, as `export_prices` runs tradingmachine there. It does not, because a backtest reads files the Research Analyst names and writes a results folder. Running it in the Research Analyst's bwrap sandbox means the kernel enforces the same limits as for the Research Analyst's own commands: hidden secrets read as empty, and only the project and scratch folders are writable. A slow or memory-hungry backtest also cannot stall the gateway's event loop.

The PathPolicy checks happen first anyway, so a refused path gets a clear message instead of a confusing failure from inside the sandbox. The output folder must be inside the sandbox's writable folders (project or scratch); `PathPolicy.writable` alone would also allow the Research Analyst's memory and notes folders, which the sandbox cannot write.

## Why sys.executable

The gateway's Python has the engine installed (`pip install -e ../data-and-analytics --no-deps`), and the sandbox sees the whole filesystem read-only, so the same interpreter works inside it. A study's own virtual environment may have a different version; the tool always uses the gateway's, so results from `run_backtest` are comparable across studies.

## Timeout

Ten minutes. The tool description points large grids to `job_start`, which has no such limit and survives a gateway restart.

## Exit status

The engine exits with 2 and a one-line message for unusable inputs, which the tool passes back as an error. Any other non-zero status is a bug in the engine, and its traceback is passed back, trimmed to the last 12,000 characters.

## Naming the engine's modules in the description

In the live test on 18 October 2026 the general Research Analyst guessed `from brahmagupta import ExportedPrices`, which fails, and had to read the package to find the module. The description now names the import lines and the interpreter that has the engine installed. The interpreter's path is filled in when the tool is created, so the description is right on any machine.

## The engine's move

Until 2026-10-29 the engine was the separate brahmagupta project, run as `python -m brahmagupta run`. It moved into data-and-analytics as `data_and_analytics.backtesting`, whose command line takes the same arguments for `run`, so only the module name changed. Its messages for unusable inputs now start with `backtesting:` instead of `brahmagupta:`.
