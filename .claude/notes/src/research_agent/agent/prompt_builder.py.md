# prompt_builder.py

The prompt is rebuilt before every turn, so an edit to a workspace file reaches the Research Analyst on its next turn without a restart. It holds only slow-changing text: the Research Analyst's name, what research-agent is, the other Research Analysts and the files. The time and the trigger go in the user message (see `research_analyst_runtime.py`), because anything that changes every turn in the system prompt would make the model's prompt cache miss every time.

The order is Agents.md, Persona.md, User.md, ResearchRules.md, Memory.md: general rules first, then the Research Analyst's own style, then the user and the house rules for research, then lessons. The caps (20,000 characters per file, 60,000 in total) come from OpenClaw's bootstrap-file limits, and keep a runaway Memory.md from filling Gemma's 32,768-token context.

The fingerprint is the first 16 hex digits of the text's SHA-256. The Claude runner compares it with the fingerprint its Claude Code process was started with, and restarts the process (resuming the same session) when they differ, because Claude Code takes its system prompt only at start.

## How your memory works (milestone 11)

A fixed section after the header explains sessions, the rollover, `add_note`, `search_sessions` and checkpoints. It lives in code rather than in `Agents.md` because it describes how the program works, which the user should not have to keep in step with the code. The header line now mentions it. Changing it changed every Research Analyst's prompt fingerprint once, so Claude received the new instructions inside its next message.

## Skills index (milestone 13)

With a skill library, the index of usable skills comes last in the prompt, after Memory.md. It changes only when a skill is imported, written, patched or archived, so the prompt cache keeps working between those events.

## MCP tool names (milestone 13)

With MCP servers configured, a last section lists each server's tool names (or its state when not ready) and how to use `tool_search` and `call_mcp_tool`. It changes when a server connects or fails, which changes the prompt's fingerprint; Claude then receives the updated instructions inside its next message.

## Subagents (milestone 14)

With a subagent library, the Subagents section (names, descriptions and how delegate_task works) comes after the skills index.

## Other Research Analysts (milestone 16)

The header names the other enabled Research Analysts and says that each works on its own projects and that their folders are not this Research Analyst's to change.

## History

On 2026-10-18, when trading-agent was turned into research-agent, the header's mode line ("Mode: dry_run" or "Mode: live", saying whether orders reached the exchange) and the `mode` argument were removed, and TradingRules.md was replaced by ResearchRules.md. The other-research-analysts line had said that the Research Analysts shared one broker account and that the risk engine gave each instrument to one Research Analyst at a time; it now describes Research Analysts working side by side on research. The memory section stopped speaking of "India trading days" and of the journal of orders.

`other_research_analysts` became a function on 2026-10-18 (Phase 1). It is asked afresh for each prompt, so when the user creates a Research Analyst, every other Research Analyst's next prompt names it.

The header names the Research Analyst's project folder since 2026-10-18 (Phase 2), says the terminal starts there, and asks for absolute paths to it in the file tools.

The header also says who git commits as, when `[workbench]` names an author (2026-10-18, Phase 2). In the Phase 2 acceptance run the Research Analyst did not know the author was already set, passed it with `git -c user.name=...` on every commit, and noted that as a lesson to keep; the sentence tells it a plain `git commit` is enough.
