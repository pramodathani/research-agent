# publishing/handoff_package_checker.py

## What trading-agent receives

The plan (Hand-off contents, answered 2026-10-18): "The strategy skill, the monthly target command, suggested risk limits, a capital minimum and the backtest summary." These became the five required `##` sections of the strategy skill, with the target command as a script in the skill's scripts/ folder, because trading-agent's packages carry skills, subagents, MCP servers, hooks and apps, and a skill folder may hold scripts.

## No order calls

The script must only build the target portfolio. trading-agent's desks trade under the user's TradingRules and risk engine; a hand-off that placed orders itself would bypass them. The check is a plain text search for tradingmachine's order methods, which catches the honest mistake; it is not a sandbox.

## Scans

Every text file is scanned for secrets, and every Markdown file with the injection scanner, because the skill is read by trading-agent's models.

## The strategy brief

On 31 October 2026 the user asked for a Markdown and an HTML file that trading-agent's agent can read to turn a study into its own trading strategy. The brief lives at `skills/<strategy>/references/strategy_brief.md` and `.html` rather than at the package's top level, because trading-agent's `packages install` copies the whole folder and its desks find a strategy through the skill, which must point to the brief.

The eight required sections are the parts a trader needs to rebuild the strategy without the paper or the code. The HTML page must not load scripts from other sites, so it opens offline and runs nothing from outside when the user or a desk opens it; inline styles and inline SVG charts are allowed. HTML files are scanned for prompt injection like Markdown, because trading-agent's models read them too. The two pilot packages built before this rule have no brief, so `check_handoff_package` now reports problems for them until they are rebuilt.
