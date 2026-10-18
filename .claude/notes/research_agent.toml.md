# research_agent.toml

The configuration now runs one analyst, `general`, which uses Claude Opus 5.5 at medium effort first, then DeepSeek V4 Pro, then Qwen, then Gemma. This is the model order the user chose on 2026-10-18 for the analysts of trading-agent.

The `claude_sonnet` backend (Claude Sonnet 5.5 at low effort) is still configured although no analyst uses it at the moment. It was added for the old scalper analyst, whose frequent checks needed speed more than deep reasoning, and it stays available for a future analyst that wakes often. Sonnet's `context_window` is set to 200,000 as a cautious value; Claude Code compacts by the real window regardless, so a smaller value only makes the analyst's own flush-and-compact happen earlier.

`[approvals] tools = []` means no tool waits for the user's permission. The 5-minute expiry the user chose on 2026-10-18 is kept so that adding a tool to the list later needs no other change.

## History

- On 2026-10-18, when trading-agent was turned into research-agent, the `mode = "dry_run"` line, the `market_calendar_directory` line and the intraday, scalper and positional analysts were removed. `[approvals] tools` had held `flatten_analyst`, which no longer exists, so it became empty. Telegram and push notifications were switched off (`enabled = false`) in the same change.
- On 2026-10-18, in Phase 1, the `[[analysts]]` list became an `[analysts]` table of defaults for new analysts, with `sleep_after_minutes = 30`; the general analyst's own settings moved to `workspace/analysts/general/analyst.toml`.
- On 2026-10-18, in Phase 1, Telegram was switched on with research-agent's own bot, @pramod_research_agent_bot.
- The same day, push notifications were switched on, with research-agent added as a second Android app (com.pramodathani.researchagent) in the existing Firebase project trading-agent-d3ad6 and its own copy of the project's service-account key in ~/.config/research-agent/.
- On 2026-10-18, in Phase 2, `[workbench]` set the author of analysts' commits to the user's publishing identity, Pramod Athani <pramod.athani@gmail.com>.
