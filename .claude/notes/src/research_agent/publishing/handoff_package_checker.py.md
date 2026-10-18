# publishing/handoff_package_checker.py

## What trading-agent receives

The plan (Hand-off contents, answered 2026-10-18): "The strategy skill, the monthly target command, suggested risk limits, a capital minimum and the backtest summary." These became the five required `##` sections of the strategy skill, with the target command as a script in the skill's scripts/ folder, because trading-agent's packages carry skills, subagents, MCP servers, hooks and apps, and a skill folder may hold scripts.

## No order calls

The script must only build the target portfolio. trading-agent's desks trade under the user's TradingRules and risk engine; a hand-off that placed orders itself would bypass them. The check is a plain text search for tradingmachine's order methods, which catches the honest mistake; it is not a sandbox.

## Scans

Every text file is scanned for secrets, and every Markdown file with the injection scanner, because the skill is read by trading-agent's models.
