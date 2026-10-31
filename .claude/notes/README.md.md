# README.md

The project had no README until milestone 21. It gives what the user needs day to day (the web address, the guides, the commands) and leaves design reasoning to these notes.

## research-agent's README, since 2026-10-18

The README was rewritten when research-agent was made from trading-agent. It now leads with what research-agent is for, recreating published quantitative-finance research for Indian markets in place of Claude Code run by hand, and with where it stands, Phase 0 of the plan, whose phases are described in the linked plan artifact. The trading rows (going live, preflight) are gone, the example `send` asks the general Research Analyst a research question, and the layout no longer lists `packages/`, because the sridhara sample package was removed.

## Phase 1, 2026-10-18

"Where it stands" moved from Phase 0 to Phase 1, Research Analysts on demand, with the four ways to create a Research Analyst in the Research Analysts row and a commands row for `research-agent research-analysts new|list|retire|restore`. The layout's workspace line says git tracks only general's Research Analyst folder, because `.gitignore` ignores the others as the user's own data.

## Phase 2, 2026-10-18

"Where it stands" now says Phase 2, the workbench, is finished and Phase 3 adds research tools. It gained rows for the project folders, with the `[workbench]` git author, and for long jobs, with the systemctl command that lists them. The layout shows `workspace/projects/`, which `.gitignore` ignores because each study is its own repository.

## Phase 3, 2026-10-18

"Where it stands" now says Phase 3, research tools, is finished and Phase 4, the backtesting engine brahmagupta, is next. It gained rows for papers, market data and the gaps register, and the layout names `workspace/shared/` with the git-ignored register. The Telegram and notifications row said both were switched off; commits 4eb5ff7 and 1a11fdf had switched them on, so that row and the Telegram row of "Using it" were corrected.

On 2026-10-29 "Where it stands" was brought up to Phase 6, matching docs/index.md, after it had stayed at Phase 3 since 2026-10-18. Rows were added for projects, backtesting, starter skills and outputs, and backtest_reviewer joined the subagents.

"Where it stands" was brought up to date on 31 October 2026: all seven phases are finished, the Phase 7 pilot (jt-pilot on Jegadeesh and Titman, bab-pilot on Betting Against Beta) ran on 18 and 19 October, the user deleted the pilots on 31 October so the workspace starts with only general, and the day's four changes (the Research Analyst name, the databases, `Research-Paper-` repository names, and the strategy brief with the Hand-off skip) are listed. docs/index.md says the same.
