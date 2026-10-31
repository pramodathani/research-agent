# Backtesting

Most studies end in a backtest: a portfolio rule run over past prices to see what it would have earned. A backtest is easy to get subtly wrong, and every Research Analyst writing its own engine would repeat the same mistakes. Phase 4 of the [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) therefore added three shared parts, which the table below lists.

| Part | What it is |
|---|---|
| [The engine](#the-backtesting-engine) | The `data_and_analytics.backtesting` package of `~/Projects/data-and-analytics`, which a study's own code can import |
| [`run_backtest`](#the-run_backtest-tool) | A tool that runs the engine on files, for a quick backtest without writing code |
| [`backtest_reviewer`](#the-backtest_reviewer-subagent) | A starter subagent that checks a backtest adversarially before its results are reported |

The engine is a library rather than an agent. A backtest is a calculation that should give the same answer every time, so it is code with tests, and the judgement around it belongs to the reviewer subagent.

## The backtesting engine

The engine began as a separate project, brahmagupta, at `~/Projects/brahmagupta`. On 29 October 2026 it moved into data-and-analytics as `data_and_analytics.backtesting`, and the brahmagupta folder was deleted. The classes kept their names and their behaviour; the move added intraday backtests and two options to `Backtest`, `close_at_end` and `trade_only_changes`, which are off unless a study asks for them.

The engine takes two tables. The first holds each asset's return in each period, and the second holds the portfolio weights wanted at the start of each period. A study keeps its own logic, such as ranking shares and choosing a universe, and hands the engine only the weights that logic produces. A backtest then goes through five steps:

1. **Weights.** The study builds them, or lets `OverlappingCohorts` build them. That class forms a new selection each period and holds each one for K periods, as Jegadeesh and Titman (1993) do.
2. **Returns.** Each period's return is the weighted sum of the assets' returns. Weights that add up to less than 1 leave the rest in cash earning nothing, and negative weights are short positions.
3. **Trading.** Between rebalances the weights drift with the returns. The trading needed is the gap between the drifted weights and the next target.
4. **Costs.** A cost model charges a buy rate on what is bought and a sell rate on what is sold.
5. **Statistics.** `PerformanceReport` gives the mean return with plain and Newey-West t-statistics, compound annual return, volatility, the Sharpe ratio, drawdown episodes, alpha and beta against a benchmark, subperiods and a year-by-month grid. `StrategyComparison` scores many strategies over the months they all share.

The cost models cover each kind of NSE trade, with the rates in the table below as defaults. Every rate is a constructor argument, including market impact, which is an assumption rather than a measurement.

| Model | STT | Stamp duty on buys | Default brokerage |
|---|---|---|---|
| Delivery | 0.1% on both sides | 0.015% | none |
| Intraday | 0.025% on sells | 0.003% | 0.03% |
| Futures, on notional value | 0.05% on sells | 0.002% | 0.03% |
| Options, on premium | 0.15% on sells | 0.003% | none (brokers charge per order) |

The futures and options STT rates are the increases announced in the Union Budget 2026-27, effective 1 April 2026. They and the futures and options exchange charges come from news reports and brokers' pages rather than the official notification and NSE circular. The models therefore list them as unverified, and every results file and report repeats the warning.

## The run_backtest tool

`run_backtest` runs one backtest from files. It takes:

- a returns table and a weights table, as Parquet or CSV files with one row per period, such as `2024-03`, and one column per asset;
- an output folder inside the Research Analyst's project;
- optionally, a benchmark's returns, such as the NIFTY 500 total return;
- the cost model, the market impact and, if needed, the brokerage, the periods per year, the Newey-West lags and the number of subperiods.

The diagram below shows what happens when a Research Analyst calls it. The tool checks the Research Analyst's read and write rules in the gateway first, so a refused path gets a clear answer. It then runs `python -m data_and_analytics.backtesting run` inside the Research Analyst's own sandbox, so the engine can read only what the Research Analyst can read and write only to its project and scratch folders.

<figure class="diagram">
--8<-- "docs/assets/diagrams/backtesting.svg"
<figcaption>The orange dots are the Research Analyst's request reaching the engine in the sandbox, then the backtest moving through the engine. The blue dots are the returns and weights being read from the study's data folder, the results being written to its results folder, and report.md coming back to the Research Analyst.</figcaption>
</figure>

The output folder receives three files, which the table below describes.

| File | What it holds |
|---|---|
| `result.json` | The inputs, the cost model with its unverified rates, the summary before costs, the full report after costs with its wealth and drawdown curves, and the trading summary. It is ready for the study's website |
| `periods.csv` | Each period's gross return, bought, sold, turnover, costs, net return, weight on assets without a return, and number of holdings |
| `report.md` | A short table of the headline numbers with any warnings, which the tool also returns to the Research Analyst |

A backtest may run for up to ten minutes. A large grid of strategies belongs in the study's own code, run with `job_start`, which imports `data_and_analytics.backtesting` directly. The gateway's Python has it installed, and so can a study's own virtual environment, with `pip install -e ~/Projects/data-and-analytics --no-deps`.

## The backtest_reviewer subagent

`ResearchRules.md` asks every Research Analyst to have `backtest_reviewer` check a backtest before reporting its results. The reviewer goes through seven checks in order:

1. It restates what was tested.
2. It looks for look-ahead, such as a ranking period that overlaps the holding period, or a screen that uses future data.
3. It looks for survivorship and other data problems, using the gaps register.
4. It reruns the main strategy with `run_backtest` at double the impact cost, to see how much the result depends on the cost assumption.
5. It counts how many variants were tried, and checks whether the best one holds in both halves of the sample.
6. It checks the code: that the weights add up, that no weight sits on a share without a price, that the study's tests pass, and that one month's return recomputed by hand matches.
7. It compares the reproduced numbers with the paper's.

It writes only under the study's `results/review/` folder. It ends with a verdict, which is "sound", "sound with caveats" or "not yet reliable", followed by numbered findings with their evidence.

## Tested against the Jegadeesh and Titman India study

The engine's acceptance tests, now in data-and-analytics' `acceptance/backtesting/`, check it against the published results of the earlier Jegadeesh and Titman India study, using that study's own inputs. A script run once with the study's own Python environment exports those inputs: its monthly returns for 2005 to September 2026, its decile assignments and its benchmark. The tests then rebuild the study's portfolios with `OverlappingCohorts` and run them through `Backtest`. They passed on 18 October 2026, with the results in the table below.

| What was compared | Size | Largest difference |
|---|---|---|
| Table I: losers, winners and winners minus losers, mean and t-statistic | 32 strategies × 3 portfolios, for each of 2 universes | within 1e-9 relative |
| Net return of each long-only winners portfolio, every month | 64 portfolios, 15,744 portfolio-months | 2.8e-16 |
| Turnover of each portfolio, every month | the same | 4.4e-16 |
| The 64-portfolio comparison table, in the same order | 12 measures per portfolio | within 1e-9 relative |

The unit tests also found two cases the study never met. A benchmark whose return never changes made the market-model regression fit one parameter instead of two, and a return series that never changes made the Sharpe ratio divide by zero. Both now give "not available" instead.
