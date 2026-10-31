# research_agent.toml

The configuration now runs one Research Analyst, `general`, which uses Claude Opus 5.5 at medium effort first, then DeepSeek V4 Pro, then Qwen, then Gemma. This is the model order the user chose on 2026-10-18 for the Research Analysts of trading-agent.

The `claude_sonnet` backend (Claude Sonnet 5.5 at low effort) is still configured although no Research Analyst uses it at the moment. It was added for the old scalper Research Analyst, whose frequent checks needed speed more than deep reasoning, and it stays available for a future Research Analyst that wakes often. Sonnet's `context_window` is set to 200,000 as a cautious value; Claude Code compacts by the real window regardless, so a smaller value only makes the Research Analyst's own flush-and-compact happen earlier.

`[approvals] tools = []` means no tool waits for the user's permission. The 5-minute expiry the user chose on 2026-10-18 is kept so that adding a tool to the list later needs no other change.

## History

- On 2026-10-18, when trading-agent was turned into research-agent, the `mode = "dry_run"` line, the `market_calendar_directory` line and the intraday, scalper and positional Research Analysts were removed. `[approvals] tools` had held `flatten_research_analyst`, which no longer exists, so it became empty. Telegram and push notifications were switched off (`enabled = false`) in the same change.
- On 2026-10-18, in Phase 1, the `[[research_analysts]]` list became an `[research_analysts]` table of defaults for new Research Analysts, with `sleep_after_minutes = 30`; the general Research Analyst's own settings moved to `workspace/research_analysts/general/research_analyst.toml`.
- On 2026-10-18, in Phase 1, Telegram was switched on with research-agent's own bot, @pramod_research_agent_bot.
- The same day, push notifications were switched on, with research-agent added as a second Android app (com.pramodathani.researchagent) in the existing Firebase project trading-agent-d3ad6 and its own copy of the project's service-account key in ~/.config/research-agent/.
- On 2026-10-18, in Phase 2, `[workbench]` set the author of Research Analysts' commits to the user's publishing identity, Pramod Athani <pramod.athani@gmail.com>.

## [agent] maximum_rounds = 200 (Phase 5)

The default of 20 model calls per turn came from trading-agent, whose turns are short. A research stage, such as writing the India plan after checking the paper and UBI, needs far more tool calls in one turn, and the user wants Research Analysts to work on their own between gates, so this machine allows 200. The loop guard still stops a turn that repeats the same tool call.
