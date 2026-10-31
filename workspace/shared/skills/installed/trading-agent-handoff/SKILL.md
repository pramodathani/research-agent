---
name: trading-agent-handoff
description: How to build a study's hand-off package for trading-agent, with its strategy skill, its strategy brief in Markdown and HTML, monthly target script, risk limits, capital minimum and backtest summary, and how it is checked and installed. Use it at the Hand-off stage.
---

# Hand-off package for trading-agent

Only a project whose paper can become a trading or investment strategy reaches this stage. You decided that at the Adapt to India stage with complete_stage's `tradeable` argument; a project that is not tradeable skips Hand-off.

A finished strategy reaches trading-agent as a package: a folder that trading-agent's own `packages install` copies into its workspace. The package explains the strategy to trading-agent's desks and gives them a command that builds each month's target portfolio. **The package never places orders.** trading-agent's desks decide what to trade, under the user's own trading rules and risk engine.

## Layout

Build the package in your project, at `handoff/<package-name>/`:

```
handoff/<package-name>/
├── package.toml
└── skills/<strategy-name>/
    ├── SKILL.md
    ├── scripts/build_targets.py
    └── references/
        ├── strategy_brief.md        required: the strategy explained for trading-agent's agent
        ├── strategy_brief.html      required: the same brief as a web page
        └── backtest_summary.md      optional: longer tables than SKILL.md holds
```

`package.toml`:

```toml
[package]
name = "<package-name>"
description = "One line: the strategy and the study it comes from"
version = "<YYYY.MM.DD>"
```

Names use lower-case letters, digits and hyphens, such as `jt-momentum-india`.

## The strategy skill's SKILL.md

The frontmatter has `name` and a `description` that says when a trading desk should use the skill. The body must have these five `##` sections, which `check_handoff_package` requires:

1. **`## Strategy`:** what the strategy holds and why, in a few paragraphs a trader can follow. It covers the universe, the signal, the rebalance date and the holding rule. Link the paper and the study's public repository.
2. **`## Monthly target command`:** the exact command that builds the month's targets, naming `scripts/build_targets.py`. Say what it needs installed, when to run it (for example the first trading day of the month, after the previous month's prices are in UBI), what it prints and writes, and how long it takes.
3. **`## Risk limits`:** suggested limits for trading-agent's TradingRules.md. These cover the most per share, the most per sector, the number of holdings, and when to stop: for example, pause after a drawdown worse than the backtest's worst plus a margin. Say these are suggestions for the user to set.
4. **`## Capital minimum`:** the smallest capital at which the portfolio works, worked out from the number of holdings, the smallest weight, share prices and the fixed costs per trade. Give the number in rupees with its reasoning.
5. **`## Backtest summary`:** the results after Indian costs, from the backtesting engine's `result.json`. Give the period, compound annual return, benchmark, excess return with its t-statistic, volatility, Sharpe ratio, worst drawdown, turnover and costs. Add the reviewer's verdict and the main caveats, such as survivorship, the short sample or price-only returns.

## The strategy brief

trading-agent's agent turns your study into a trading strategy of its own, and the strategy brief is what it reads to do that. Write it so a capable trader who has not read the paper or your code could rebuild the strategy from it alone. `SKILL.md`'s `## Strategy` section must point to `references/strategy_brief.md`, so a desk that loads the skill finds the brief.

`references/strategy_brief.md` starts with a `#` title naming the strategy and the paper, and has these eight `##` sections, which `check_handoff_package` requires:

1. **`## Summary`:** the strategy in one paragraph, and the one number that tells the story, such as the excess return after costs with its t-statistic.
2. **`## Universe`:** which shares or instruments are eligible, how the list is built each month (liquidity, price and listing-age filters), and its usual size.
3. **`## Signal`:** exactly how each instrument is scored, with the formula, the look-back window, any skipped period and the data it needs.
4. **`## Portfolio construction`:** how scores become holdings and weights, such as the top decile equally weighted, with any caps per share or sector.
5. **`## Rebalancing`:** when the portfolio is rebuilt, on which day and at which price, overlapping holdings if any, and what happens to a share that stops trading.
6. **`## Backtest results`:** the after-cost results table from the backtesting engine: period, compound annual return, benchmark, excess return and its t-statistic, volatility, Sharpe ratio, worst drawdown, turnover and costs.
7. **`## Risks and caveats`:** when the strategy has lost, how badly and for how long, and the study's caveats, such as survivorship, the short sample or costs assumed constant.
8. **`## Sources`:** the paper's full reference, the study's public repository and companion site, and the data sources.

`references/strategy_brief.html` is the same brief as a single web page, for the user and for a desk that prefers to read a page. Build it from the Markdown, for example with a short script in the study's own code, so the two never disagree. It starts with `<!doctype html>`, keeps its styles inside the page, and loads no scripts from other sites; `check_handoff_package` refuses a page that does. Tables and an inline SVG chart of the strategy's growth against its benchmark are welcome.

## The target script

`scripts/build_targets.py` builds and prints the target portfolio for the coming month. Write it like the study's own code (study-template skill), as an application class run by `python scripts/build_targets.py`. It must follow these rules:

- **Its inputs** are prices from UBI through tradingmachine, which trading-agent's sandbox can reach. If it needs the study's package, it installs it from the public repository with `pip install git+https://github.com/pramodathani/<repository>`.
- **Its output** is a CSV of `symbol,weight`, with weights adding up to 1, written to the path given as its first argument, and a short summary printed: the month, the number of holdings, the largest weight, and the joiners and leavers against last month if a previous file is given.
- **It must never place, modify or cancel orders.** `check_handoff_package` refuses a script that calls `place_order`, `modify_order`, `cancel_order` or `flatten`.
- **It must be deterministic.** The same prices give the same targets, and it checks that the data reaches the end of the last month before building.

Test it in your sandbox against UBI's data, and compare its weights for a past month with the backtest's weights for that month. They must match.

## Checking and installing

1. Run `check_handoff_package` with the package folder until it reports no problems. It also scans for secrets and for text that looks like instructions to an AI model.
2. Optionally dry-run one or two of the target's orders with `preview_test_order`, to check the shares are tradeable through UBI.
3. Finish the Hand-off stage with `complete_stage`, summarising the package for the user.
4. After the user passes the gate, install with `install_into_trading_agent`, which the user approves again. A later version replaces the installed one.
5. Tell the user that trading-agent's desks see the skill and its strategy brief from their next turn, and that the risk limits are suggestions for them to put into TradingRules.md.
