# workspace_layout.py

All paths into the workspace live in this one class, so later milestones (memory, journal, skills) add a method here instead of building paths by hand.

`create_missing` never overwrites a file. It runs at every start, so a deleted file is recreated from its template while every edited file is left alone.

A file is still a template while it contains the exact line `Status: template, not filled in yet.`. The prompt builder uses that to decide whether to add the first-run interview, and the interview's instructions tell the model to remove the line from every file it proposes, so accepting the proposals ends the interview.

The templates ship inside the package (`workspace/templates/`) and are read with `importlib.resources`, so they are found whatever the working directory is.

## Milestone 11

`notes_directory`, `sessions_directory` and `checkpoint_repository` were added; `create_missing` now also creates `notes/`. The checkpoint repositories live at `workspace/.checkpoints/<analyst>.git`, outside the analyst folder, so the analyst's file tools cannot reach them and a checkpoint restore cannot rewrite its own history.

The `Agents.md` template's line "Notes and memory tools arrive in later milestones" was replaced with a pointer to the memory section of the prompt. The user's `workspace/shared/Agents.md` was still identical to the template, so the same one-line change was made there.

## Skills (milestone 13)

`installed_skills_directory` (`shared/skills/installed/`, the user's, tracked by the project's git like the other shared files), `agent_skills_directory`, `skill_usage_file` and `skill_ledger_file` (all under `analysts/<analyst>/skills/`, which `.gitignore` leaves out like the analyst's other working files).

## Knowledge, hooks and packages (milestone 13, part 3)

`knowledge_directory` (created at start-up so the user can find it), `knowledge_index_file` (ignored by git), `hooks_directory` and `packages_directory`.

## agents_directory (milestone 14)

`workspace/shared/agents/`, the user's subagent definitions. `create_missing` copies the starter subagents only when the folder does not exist yet.

## cron_directory (milestone 15)

`analysts/<analyst>/cron/`, ignored by git.

## Per-analyst personas (milestone 16)

`create_missing` writes `templates/personas/<analyst>.md` as an analyst's Persona.md when such a template exists. `template_text` accepts a path with a folder for that. Since 2026-10-18 the package ships no such templates, so every analyst gets the general Persona.md template, but the mechanism is kept for future starter analysts.

`telegram_pairing_file` (milestone 19) is in workspace/shared, which the analysts cannot write.

## `uploads/`, since 2026-10-17

`uploads_directory` is the analyst's folder of files the user sent. It is not created up front; the store creates each upload's folder when one arrives.

## History

On 2026-10-18, when trading-agent was turned into research-agent, `trading_rules_file` (TradingRules.md, "the strategies and hard limits") was replaced by `research_rules_file` (ResearchRules.md, the house rules for data, costs, statistics and publishing), in the shared and user-owned file lists too. These trading paths were removed: `risk_ledger_file` (`shared/risk_ledger.db`), `analyst_orders_file` (`shared/analyst_orders.db`), `alerts_file` (each analyst's `alerts.json`) and `market_watcher_state_file` (`shared/market_watcher.json`). The intraday, scalper and positional persona templates, which milestone 16 had added, were removed too.

`analysts_directory` and `analyst_file` were added on 2026-10-18 for the per-analyst `analyst.toml` records of Phase 1.

`projects_directory` and `project_directory` were added on 2026-10-18 for Phase 2. Each analyst's study lives in `workspace/projects/<name>`, its own git repository, which the harness's .gitignore leaves out, as the plan decided on 2026-10-18.

`gaps_file`, the shared register `workspace/shared/tradingmachine_gaps.md`, was added on 2026-10-18 for Phase 3.

## Starter skills (Phase 5)

`create_missing` writes the starter skills from templates/skills/ only when workspace/shared/skills/installed/ does not exist, the same rule as for the starter subagents. Each skill is a folder, so the copy walks it recursively through importlib.resources rather than copying single files.
