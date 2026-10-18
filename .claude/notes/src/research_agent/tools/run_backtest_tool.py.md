# tools/run_backtest_tool.py

## Why brahmagupta runs in the sandbox, not the gateway

The tool could import brahmagupta and run it in the gateway, as `export_prices` runs tradingmachine there. It does not, because a backtest reads files the analyst names and writes a results folder. Running it in the analyst's bwrap sandbox means the kernel enforces the same limits as for the analyst's own commands: hidden secrets read as empty, and only the project and scratch folders are writable. A slow or memory-hungry backtest also cannot stall the gateway's event loop.

The PathPolicy checks happen first anyway, so a refused path gets a clear message instead of a confusing failure from inside the sandbox. The output folder must be inside the sandbox's writable folders (project or scratch); `PathPolicy.writable` alone would also allow the analyst's memory and notes folders, which the sandbox cannot write.

## Why sys.executable

The gateway's Python has brahmagupta installed (`pip install -e ../brahmagupta`), and the sandbox sees the whole filesystem read-only, so the same interpreter works inside it. A study's own virtual environment may have a different brahmagupta version; the tool always uses the gateway's, so results from `run_backtest` are comparable across studies.

## Timeout

Ten minutes. The tool description points large grids to `job_start`, which has no such limit and survives a gateway restart.

## Exit status

brahmagupta exits with 2 and a one-line message for unusable inputs, which the tool passes back as an error. Any other non-zero status is a bug in brahmagupta, and its traceback is passed back, trimmed to the last 12,000 characters.

## Naming brahmagupta's modules in the description

In the live test on 18 October 2026 the general analyst guessed `from brahmagupta import ExportedPrices`, which fails, and had to read the package to find the module. The description now names the import lines and the interpreter that has brahmagupta installed. The interpreter's path is filled in when the tool is created, so the description is right on any machine.
