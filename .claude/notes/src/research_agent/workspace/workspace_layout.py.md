# workspace_layout.py

All paths into the workspace live in this one class, so later milestones (memory, journal, skills) add a method here instead of building paths by hand.

`create_missing` never overwrites a file. It runs at every start, so a deleted file is recreated from its template while every edited file is left alone.

A file is still a template while it contains the exact line `Status: template, not filled in yet.`. The prompt builder uses that to decide whether to add the first-run interview, and the interview's instructions tell the model to remove the line from every file it proposes, so accepting the proposals ends the interview.

The templates ship inside the package (`workspace/templates/`) and are read with `importlib.resources`, so they are found whatever the working directory is.

## Milestone 11

`notes_directory`, `sessions_directory` and `checkpoint_repository` were added; `create_missing` now also creates `notes/`. The checkpoint repositories live at `workspace/.checkpoints/<research_analyst>.git`, outside the Research Analyst folder, so the Research Analyst's file tools cannot reach them and a checkpoint restore cannot rewrite its own history.

The `Agents.md` template's line "Notes and memory tools arrive in later milestones" was replaced with a pointer to the memory section of the prompt. The user's `workspace/shared/Agents.md` was still identical to the template, so the same one-line change was made there.

## Skills (milestone 13)

`installed_skills_directory` (`shared/skills/installed/`, the user's, tracked by the project's git like the other shared files), `agent_skills_directory`, `skill_usage_file` and `skill_ledger_file` (all under `research_analysts/<research_analyst>/skills/`, which `.gitignore` leaves out like the Research Analyst's other working files).

## Knowledge, hooks and packages (milestone 13, part 3)

`knowledge_directory` (created at start-up so the user can find it), `knowledge_index_file` (ignored by git), `hooks_directory` and `packages_directory`.

## agents_directory (milestone 14)

`workspace/shared/agents/`, the user's subagent definitions. `create_missing` copies the starter subagents only when the folder does not exist yet.

## cron_directory (milestone 15)

`research_analysts/<research_analyst>/cron/`, ignored by git.

## Per-research-analyst personas (milestone 16)

`create_missing` writes `templates/personas/<research_analyst>.md` as a Research Analyst's Persona.md when such a template exists. `template_text` accepts a path with a folder for that. Since 2026-10-18 the package ships no such templates, so every Research Analyst gets the general Persona.md template, but the mechanism is kept for future starter Research Analysts.

`telegram_pairing_file` (milestone 19) is in workspace/shared, which the Research Analysts cannot write.

## `uploads/`, since 2026-10-17

`uploads_directory` is the Research Analyst's folder of files the user sent. It is not created up front; the store creates each upload's folder when one arrives.

## History

On 2026-10-18, when trading-agent was turned into research-agent, `trading_rules_file` (TradingRules.md, "the strategies and hard limits") was replaced by `research_rules_file` (ResearchRules.md, the house rules for data, costs, statistics and publishing), in the shared and user-owned file lists too. These trading paths were removed: `risk_ledger_file` (`shared/risk_ledger.db`), `research_analyst_orders_file` (`shared/research_analyst_orders.db`), `alerts_file` (each Research Analyst's `alerts.json`) and `market_watcher_state_file` (`shared/market_watcher.json`). The intraday, scalper and positional persona templates, which milestone 16 had added, were removed too.

`research_analysts_directory` and `research_analyst_file` were added on 2026-10-18 for the per-research-analyst `research_analyst.toml` records of Phase 1.

`projects_directory` and `project_directory` were added on 2026-10-18 for Phase 2. Each Research Analyst's study lives in `workspace/projects/<name>`, its own git repository, which the harness's .gitignore leaves out, as the plan decided on 2026-10-18.

`gaps_file`, the shared register `workspace/shared/tradingmachine_gaps.md`, was added on 2026-10-18 for Phase 3.

## Starter skills (Phase 5)

`create_missing` writes the starter skills from templates/skills/ only when workspace/shared/skills/installed/ does not exist, the same rule as for the starter subagents. Each skill is a folder, so the copy walks it recursively through importlib.resources rather than copying single files.

## Analysts became Research Analysts (2026-10-31)

On 31 October 2026 the user asked that every agent be called a Research Analyst, and chose to rename the code as well as the visible text. A script rewrote every tracked file: Python names became `research_analyst`, `ResearchAnalyst` and `RESEARCH_ANALYST`; TypeScript camelCase names became `researchAnalyst...`, while keys that travel between the gateway and the web page stayed snake_case on both sides; and prose became "Research Analyst". Web addresses and the command line use hyphens (`/api/research-analysts`, `bin/research-agent research-analysts`); Telegram commands keep underscores (`/research_analysts`), because Telegram does not allow hyphens in command names.

The workspace folder moved from `workspace/analysts/` to `workspace/research_analysts/`, and each record from `analyst.toml` to `research_analyst.toml`. Live data on this machine needs a one-off migration with the service stopped: move each folder, rename each record, point each checkpoint repository's `core.worktree` at the new folder, rename the keys and identifier values in the stored JSON (such as `"analyst"` and the event kinds `analyst_started`), and copy each Claude Code session folder under `~/.claude/projects/` to its new name, because Claude Code keys sessions by working directory and the backend runs in the analyst's scratch folder. Journal files keep their old absolute paths inside event text, since they are history.

The Android app calls the old addresses until it is rebuilt with `npm run android`.

## Starter skills stand on their own (2026-10-31)

The study-template, companion-site and nse-market-data skills used to point Research Analysts at the user's first Jegadeesh and Titman study, on GitHub and in `~/Projects/research/jstor/jegadeesh_and_titman/`, as the example to copy. Both copies were gone by 31 October 2026, so the user asked for the skills to stand on their own. They now describe directly what the example showed: the `pyproject.toml` and tests, the companion page's files, design and Pages workflow, and the NSE recipe for downloading bhavcopies and corporate actions and building total returns. The corporate actions API's query parameters and its cookie page were checked against NSE on that day. companion-site now publishes through `github_make_public` and `github_enable_pages` instead of `gh api` commands, which the sandbox cannot run, and no longer edits the user's GitHub profile repository, which no longer exists.
