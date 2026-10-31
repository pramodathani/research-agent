# index.md

The home page was rewritten on 2026-10-18, when research-agent was made from a copy of trading-agent. It leads with what research-agent is for, which is replacing Claude Code run by hand for paper-reproduction research such as the Jegadeesh and Titman study in `~/Projects/research`, then says where it stands, which is Phase 0 of the plan, and how to use it.

The plan itself is a claude.ai artifact, linked from this page, the Research Analysts page and the README, because the phases are described there and not in the repository.

The doctor output and the `/status` output on the page are real, copied from runs against the running service on 2026-10-18. The doctor's one warning is the Telegram pairing check, which warns whenever no phone is paired, and Telegram is off by design until research-agent has its own bot.

The "Going live" card and the "Who approves the orders?" and "How do I stop it?" rows were removed with live trading. A "Does it trade?" row replaces them, because a reader who knows trading-agent will ask.

## Phase 1, 2026-10-18

"Where it stands" now says Phase 1, Research Analysts on demand: Research Analysts are created, retired and restored while the gateway runs, kept in `workspace/research_analysts/<name>/research_analyst.toml`, and sleep after 30 idle minutes (`[research_analysts] sleep_after_minutes`). The Telegram and notifications row names what the user still has to do: make research-agent's own bot with BotFather, and add research-agent as a second Android app in the Firebase project trading-agent already uses.

## Phase 2, 2026-10-18

"Where it stands" now says Phase 2, the workbench, is finished and Phase 3 adds research tools, with rows for project folders and long jobs. The tool count in the Agent card went from 37 to 44, and "What can it change?" includes the project folder.

## Phase 3, 2026-10-18

"Where it stands" now says Phase 3, research tools, is finished and Phase 4, a backtesting engine called brahmagupta, is next, with rows for papers, market data and the gaps register. The 24-second export of every NSE share's 2026 daily candles is the figure from commit 48aa991. The Telegram and notifications row said both were switched off; commits 4eb5ff7 and 1a11fdf had switched them on, so the row now says so. The doctor's output was replaced with a real run made during the docs pass on 2026-10-18, which shows the tradingmachine MCP server, Telegram's bot and a paired chat, and no warnings. The agent card counts 50 tools.
