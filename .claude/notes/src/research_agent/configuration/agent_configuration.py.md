# agent_configuration.py

Every model uses `extra='forbid'`, so a misspelt key is reported rather than silently ignored. The rule was chosen in trading-agent, where a mistyped `mode` setting that quietly fell back to a default would have been dangerous in either direction; it still guards every other setting. It also means that a research_agent.toml still carrying a removed key, such as `mode`, `market_calendar_directory` or a `[risk]` table, is refused at start rather than silently ignored.

Research Analyst names are limited to lower-case letters, digits and underscores, because a Research Analyst name becomes a folder name and part of web addresses. In trading-agent it was also an order tag sent to UBI.

The `base_url` rule is a validator rather than a separate model per backend kind, because only that one field differs between kinds today. If the kinds grow apart, each can become its own model.

## Compression settings (milestone 12)

`[agent] compression_threshold` (0.70) and `emergency_compression_threshold` (0.85), with a check that the emergency one is higher. They apply to every backend: the local backends through `ContextCompressor`, Claude through the runner's own check and Claude Code's compaction window.

## Skills settings (milestone 13)

`[skills] archive_after_days` (30) and `[sandbox] passed_environment` (empty).

## mcp_servers_file (milestone 13)

Defaults to `mcp_servers.json` beside research_agent.toml.

## Scheduling settings (milestone 15)

Per Research Analyst, `heartbeat_minutes` (off by default) and `rollover_time` (23:30 since 2026-10-18; it was 15:45, right after the market closed, in trading-agent). Milestone 15 also added `market_calendar_directory`, UBI's calendars folder, which was removed on 2026-10-18.

## Backend prices (milestone 15)

`rupees_per_million_prompt_tokens` and `rupees_per_million_completion_tokens` on a backend let /usage show its cost.

## scheduled_checks (milestone 16)

A Research Analyst's list of HH:MM times for its routine checks.

## gateway.frontend_directory (milestone 18)

The built web page's folder, `frontend/dist` by default. It is relative to the project folder, because `bin/research-agent` changes to the project folder before starting.

## [telegram] (milestone 19)

Off by default, because it needs a bot token the user creates. `notifications` is checked against the known names when the file is read, so a typing mistake is reported at start instead of silently pushing nothing. `default_research_analyst` must be one of the Research Analysts.

## History

On 2026-10-18, when trading-agent was turned into research-agent, these settings were removed: `mode` (dry_run or live), `market_calendar_directory`, the `[risk]` table with its ownership grace period and margin rates, and the notification names `fills`, `rejections`, `alerts` and `halts`. `tradingmachine_environment_file` became optional, because research-agent may run without tradingmachine; when it is set, its secrets are still masked in the journal. The heartbeat and scheduled checks no longer run only on trading days or during market hours.

## Research Analysts in their own folders (Phase 1, 2026-10-18)

The `[[research_analysts]]` list was replaced by an `[research_analysts]` table of defaults (`backend_order`, `heartbeat_minutes`, `rollover_time`), the name of the first Research Analyst, `sleep_after_minutes` and `maximum_running`. Each Research Analyst's own settings now live in `workspace/research_analysts/<name>/research_analyst.toml`, read by `research_analysts/research_analyst_store.py`, so `ResearchAnalystConfiguration` is the shape of that file and gained `project`, `source`, `created_at` and `retired` (which replaced `enabled`). A file that still holds an `[[research_analysts]]` list is refused at load, because `extra='forbid'` and the new table's shape do not match.

Telegram's `default_research_analyst` became a plain name with the default `general`. It can no longer be checked against the Research Analysts when the file loads, since they are not in it.

`sleep_after_minutes` defaults to 30 and `maximum_running` to no limit, as the user chose on 2026-10-18.

`sleep_after_minutes = 0` means Research Analysts never sleep. It was first optional with None meaning "never", but TOML cannot write None and leaving the key out gives the default of 30, so there was no way to switch sleeping off from the file; the docs pass found this on 2026-10-18 and 0 replaced None the same day.

`[workbench]` was added on 2026-10-18 for Phase 2, with `git_author_name` and `git_author_email`. The user's research_agent.toml sets them to the author identity the user publishes under, so the commits a Research Analyst makes in a study carry the user's name, as the studies are published under it.

## ~/.cache/git is hidden (Phase 6)

git's credential cache helper (`credential.helper cache`, set on this machine) keeps recently used GitHub credentials in a daemon reached through ~/.cache/git/credential/socket. The sandbox's HOME is elsewhere, so git inside it would not find the socket by itself, but a Research Analyst could name the socket explicitly and borrow the user's login. Hiding the folder keeps every push on the gateway's approved github_push path. gh's own token is in the desktop keyring, reached over the session bus under /run/user, which was already hidden.

## A leading ~ in the two outside paths

`tradingmachine_environment_file` and `[publishing] trading_agent_command` expand a leading `~`, so the tracked research_agent.toml can name `~/Projects/...` instead of one user's home folder before research-agent is published. The systemd user service has HOME set, so the expansion gives the same path there as in a terminal. mcp_servers.json needs no code change for the same purpose, because its reader already replaces `${HOME}` in a server's command and cwd.

## [research_analyst_databases]

The section names where the Research Analysts' databases listen; the writer's passwords stay in `.env`. `database_name` and `writer_username` are restricted to lower-case identifiers because they are written into addresses and must match `docker-compose.yml`. Switching `enabled` off gives the sandboxes no addresses and hides the skill.

## The projects' key folders under ~/.config (2026-10-31)

The sandbox binds the whole filesystem read-only and hides only what `_DEFAULT_HIDDEN_PATHS` names. Until 31 October 2026 that list did not include the folders where the user's projects keep keys outside their repositories: research-agent's own Firebase service-account key at `~/.config/research-agent/firebase-service-account.json`, the matching keys of data-and-analytics and trading-agent, Google client secrets and tokens in `~/.config/moksha`, and a token in `~/.config/moksha-linux`. A test from a real bwrap sandbox built with `configuration.sandbox.hidden_paths` showed a Research Analyst could read all of them; research-agent's key read as 2,397 bytes starting `{ "type": "service_account"`. A Firebase service-account key lets its holder send notifications as the project and act on the Firebase project with the account's roles.

The data-and-analytics session found the same gap in its own sandbox, fixed it in its commit e8d9271, and asked for the same five folders to be hidden here. After the change, the same sandbox test showed each folder empty and `cat ~/.config/research-agent/firebase-service-account.json` failing with "No such file or directory". The gateway reads the key outside the sandbox, so phone notifications are unaffected. A new project that keeps a key under `~/.config` must be added to this list too.
