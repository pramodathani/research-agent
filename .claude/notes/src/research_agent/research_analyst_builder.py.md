# research_analyst_builder.py

All the parts of a Research Analyst are put together here, so that `Application` stays short as later milestones add the prompt builder, memory, the router and the tools.

The Research Analyst's tools and their `ToolCallExecutor` are built once and handed to whichever backend the Research Analyst uses, so Gemma and Claude share the same tools and protections.

Until the model router (milestone 4) exists, a Research Analyst uses the first backend in its `backend_order` that has been built: `claude_code` or `ollama`. OpenAI-compatible backends are skipped until milestone 4, and a Research Analyst with none falls back to the no-model runner with a warning in the log.

Claude Code runs in `workspace/research_analysts/<research_analyst>/scratch`, a folder with no `CLAUDE.md` above it inside the project, which is ignored by git.

The short built-in system prompt is a stand-in until milestone 5 builds the prompt from `Agents.md`, `User.md`, the rules file (then `TradingRules.md`, now `ResearchRules.md`) and the Research Analyst's `Persona.md`.

Since milestone 4 every backend in the Research Analyst's order becomes a route of the Research Analyst's `ModelRouter`, built by kind: `claude_code` as a Claude Code turn runner, `ollama` and `openai_compatible` as an agent loop with its own conversation.

From milestone 5 each Research Analyst gets a `PromptBuilder` instead of a fixed prompt, and the `propose_file_change` tool.

From milestone 6 each Research Analyst gets its own bash sandbox and terminal, rooted in its scratch folder, and the file, bash and web tools. The Research Analyst runtime is given the tool registry so that stopping the Research Analyst stops its terminal.

From milestone 7 each Research Analyst gets its own browser session, with its profile in `browser_profile/` and screenshots in `scratch/screenshots/`, and the seven browser tools.


## Milestone 11: memory

`build` now creates, per Research Analyst, a `Checkpoints` repository and a `SessionStore`. The store goes to the model router, the checkpoints to `write_file`, `edit_file` and the new `add_note`, and `search_sessions` gets a `SessionSearch` over the Research Analyst folder. When the turn runner is a `ModelRouter`, a `SessionKeeper` is built and handed to the Research Analyst runtime; a Research Analyst without models gets none, because it has no sessions to keep.

## Milestone 12: compression

Each agent-loop runner gets its own `ContextCompressor`, sized by its backend's `context_window`, so Qwen and Gemma each compress at their own 70%. The Claude settings get both thresholds.

## Milestone 13: skills

`build` now makes the bash sandbox itself, with `[sandbox] passed_environment`, so the skill library can check needs against what the sandbox passes. Each Research Analyst gets a `SkillLibrary`, a `SkillWriter` (with the Research Analyst's checkpoints and ledger), a `SkillCurator` handed to the session keeper, and the tools `load_skill`, `skill_create`, `skill_patch` and `skill_archive`. The library is kept per Research Analyst in `_skill_libraries` so `_prompt_builder` can add the index without threading the library through every backend-building method.

## MCP (milestone 13)

The builder receives the gateway's one `McpClientManager`. When at least one server is configured, every Research Analyst gets `tool_search` and `call_mcp_tool`, and the prompt builder gets the manager for the tool-name index. With no servers, neither tool is offered, so models are not tempted by tools that cannot work.

## Milestone 13, part 3

Every Research Analyst gets `search_knowledge`, over one knowledge base shared by all Research Analysts, and its skill library includes the skills of installed packages.

## Milestone 14: subagents

`backend_runner` (public now) takes the prompt builder and round limit as arguments, so the subagent runner builds its turn runners with the same code as the Research Analyst, through `functools.partial(self.backend_runner, research_analyst_configuration)`. Each Research Analyst gets a `SubagentRunner` and `delegate_task`; the toolbox is built from the Research Analyst's tools before delegate_task is added, so it can never reach a subagent. The prompt builder gets the subagent library for the Subagents section.

## Milestone 15: scheduling

Each Research Analyst gets a `CronJobStore`, its built-in jobs, and the tools cron_create, cron_list, cron_delete, schedule_wakeup and send_message. `research_analyst_schedule` returns what the scheduler needs for a built Research Analyst: its store, built-in jobs, a command runner on its sandbox, and its subagent runner.

## Milestone 15, part 2

The builder takes the usage tracker and hands it to every Research Analyst.

## Milestone 16: several Research Analysts

Research Analysts were already built one per `[[research_analysts]]` entry, each with its own queue, router, session store, tools and memory. The builder now passes each Research Analyst's scheduled checks to its built-in jobs, and the other enabled Research Analysts' names to its prompt.

## Milestone 17: parts for the API

While building each Research Analyst, the builder records its stores and tools in a `ResearchAnalystParts`, and `shared_parts()` returns the shared objects in a `SharedParts`. The gateway's API reads both.

## Steering inboxes (milestone 18)

The builder makes one steering inbox per Research Analyst and gives it to the Research Analyst's runtime and to the Research Analyst's own runners, through `backend_runner`'s `steering_inbox` argument. Subagent runners are built through the same method without it, so they cannot be steered.

## The attachment store, since 2026-10-17

The builder creates the one `AttachmentStore` and hands it out in the shared parts.

`send_image` and `view_image` are given every Research Analyst's file rules (`PathPolicy`), so they read exactly what `read_file` can. `send_image` also gets the one shared `AttachmentStore`, the same object the upload routes and Telegram use, so a picture a Research Analyst sends is found by `GET /api/research-analysts/{research_analyst}/attachments/{id}` like any upload.

## Command parts, since 2026-10-18

Each Research Analyst's `ResearchAnalystRuntime` gets a `slash_commands.CommandParts` with the shared subagent library and a `JournalReader` over the Research Analyst's journal folder. The `/subagents` command reads these.

## History

Before 2026-10-18 the builder also built the trading parts, all removed when trading-agent was turned into research-agent:

| Milestone | What the builder did |
|---|---|
| 8 | Every Research Analyst shared one `BrokerReader`, so the UBI lock covered all Research Analysts, and got the five read-only trading tools (instruments, quotes, candles, portfolio, orders). |
| 10 | `_build_order_services` ran once, in the constructor, so every Research Analyst shared a single risk engine, risk ledger, kill switch and Research Analyst order book, which made the engine account-wide as the plan required. Each Research Analyst got the order tools. |
| 15 | The builder owned one `MarketCalendar` and one `ExchangeHours`, shared by the risk engine and the scheduler, and passed them to cron_create and cron_list. |
| 15, part 2 | Each Research Analyst got a `PriceAlertStore` and the set_price_alert and cancel_price_alert tools, and `market_watcher` built the watcher over the built Research Analysts. |
| 16 | Each Research Analyst's runtime got a `MarketStatus` for the context line. |
| 17 | The kill switch was kept on the builder so the shared parts could hand it to the API. |
| 2026-10-18 | The command parts also carried the Research Analyst's own subagent runner, for `/review`. |

The `mode` setting, which the builder passed to the order tools, the prompt builders, the subagent runner and the Research Analyst runtime, was removed at the same time.


## The rename from desk to Research Analyst

On 2026-10-18 every "desk" in the code, the API, the configuration, the folders, the web page, the terminal, the docs and these notes became "Research Analyst", because research-agent's agents are Research Analysts rather than trading desks. The rename was mechanical, so history passages about trading-agent now say "Research Analyst" where trading-agent said "desk": "the intraday Research Analyst" in a note means trading-agent's intraday desk.

## Building for a registry (Phase 1, 2026-10-18)

`research_analyst_parts()` returns the builder's own dictionary rather than a copy, so parts of a Research Analyst built later are seen by the routes and Telegram. `forget()` drops what `build()` kept for a retired Research Analyst. The prompt's list of other Research Analysts comes from `set_roster()`, a function the registry provides, instead of the configuration's Research Analyst list, which no longer exists.

Each Research Analyst is given the sleep time from `[research_analysts] sleep_after_minutes` and the one `TurnSlots` the builder makes from `maximum_running`, shared by every Research Analyst (2026-10-18, Phase 1).

Since 2026-10-18 (Phase 2) `build()` creates the Research Analyst's project folder and gives it to the sandbox, the file policy and the prompt; `_git_environment()` turns `[workbench]` into git's author and committer variables for the sandbox.

Each Research Analyst gets a `JobRunner` over its sandbox, its `jobs/` records and its scratch folder, and the four job tools, since 2026-10-18 (Phase 2). `job_runners()` returns the builder's own dictionary, for the job watcher, as `research_analyst_parts()` does for the routes.

`find_files`, `search_text` and `screenshot_page` join the Research Analyst's tools, and `view_image` gets the screenshots folder for drawing SVG files, since 2026-10-18 (Phase 2).

`read_paper`, `view_paper_page` and `search_papers` join the Research Analyst's tools since 2026-10-18 (Phase 3).

`export_instruments` and `export_prices` join the Research Analyst's tools since 2026-10-18 (Phase 3), sharing one `MarketDataReader`, and so one UBI lock, across every Research Analyst.

One `GapRegister` is shared by every Research Analyst's `record_gap` tool since 2026-10-18 (Phase 3); building it writes the register from its template on first start.

## Database addresses in every sandbox

`_sandbox_fixed_environment` adds the Research Analysts' three database addresses to git's author variables, so every sandbox, including each long job's, which reuses the Research Analyst's sandbox, starts with them. The addresses are fixed variables rather than passed ones because the gateway's own environment does not hold them; they are built from `.env`, which the sandbox hides. The skill library is given `sandbox.environment()`, the fixed and passed variables together, so the `research-analyst-databases` skill, which requires the three variables, is shown only when they are set.
