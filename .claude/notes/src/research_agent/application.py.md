# application.py

`Application` reads the command line and the configuration, then either runs the doctor or serves the gateway. It is the only place that builds the components and connects them, so every other class receives what it needs through its constructor.

The server is started with `uvicorn.Config` and `uvicorn.Server` rather than `uvicorn.run`, so that the token-redacting log filter can be installed after uvicorn configures its logging. `uvicorn.run` swallows the `KeyboardInterrupt` that Ctrl+C causes after a graceful shutdown, so `_serve` does the same; under systemd the server is stopped with SIGTERM, which does not raise it.

From milestone 5 the application creates any missing workspace files before every command, so the doctor, `send` and `proposals` all see a complete workspace. Commands other than `serve` log warnings only, to keep their output readable.

From milestone 8 the application builds the secret redactor and the trade journal and hands them to the gateway.

## checkpoints command (milestone 11)

`research-agent checkpoints list|restore` is handled before the gateway is built, like `proposals`. An unknown `--research-analyst` exits with status 1 rather than creating an empty checkpoint repository for a Research Analyst that does not exist.

## Skills (milestone 13)

`research-agent skills list|import` runs before the gateway is built. The gateway runs `SkillUsageTracker` as a second background worker beside the journal.

## MCP (milestone 13)

`mcp_servers.json` is read once at start-up, before any command that needs it; an invalid file exits with status 2. `research-agent mcp list` checks the servers on its own. `serve` passes the manager to the Research Analyst builder and runs it as a third background worker.

## Packages and hooks (milestone 13, part 3)

`research-agent packages install|list|remove` runs before the MCP file is read, so a package with a broken MCP file can always be removed. The MCP server list includes installed packages' servers, and `serve` runs the hook runner as a fourth background worker.

## subagents command (milestone 14)

`research-agent subagents list` runs before the gateway is built, over the user's and packages' definitions.

## Scheduler (milestone 15)

`serve` builds a `CronScheduler` over every Research Analyst's schedule and runs it as a fifth background worker.

## Webhooks and usage (milestone 15, part 2)

`serve` creates the usage tracker before the Research Analysts, runs it and the scheduler as background workers, and gives the gateway the webhook token. The skill-usage tracker's variable was renamed `skill_uses` to keep the two trackers apart.

## The API's route groups (milestone 17)

`_route_groups` builds the API's route groups from the Research Analyst builder's parts, the scheduler, the usage tracker, the MCP manager and the redactor. It is a separate method because `_serve` was already long, and the list of route groups will grow with later milestones.

## Telegram (milestone 19)

`_telegram_channel` builds the channel only when `[telegram] enabled` is true and a token is set; enabled without a token logs a warning and runs without Telegram, rather than refusing to start the Research Analysts. The channel runs as one of the gateway's background workers. `research-agent pairing` works without the gateway.

## Attachments, since 2026-10-17

`_route_groups` adds `AttachmentRoutes` and gives `ResearchAnalystRoutes` the attachment store; `_telegram_channel` gives the channel the same store.

## History

On 2026-10-18, when trading-agent was turned into research-agent, the `preflight` command, the market watcher worker, the account routes and every use of the trading `mode` were removed. The scheduler is no longer given the market calendar and exchange hours, and the Telegram commands are no longer given the shared parts. Milestone 15 part 2 had run the market watcher as a background worker beside the usage tracker and the scheduler.

## The Research Analyst registry (Phase 1, 2026-10-18)

Every command now reads the Research Analysts from the `ResearchAnalystStore` instead of research_agent.toml, and calls `ensure_first()` before anything else, so a fresh workspace, or one from before Research Analyst records, gets its `general` Research Analyst. `serve` builds an `ResearchAnalystRegistry`, loads the active Research Analysts and hands the registry's own dictionaries to every part, and the registry to the gateway as its Research Analyst runner; see the registry's note for why copies were replaced by shared dictionaries.

The job watcher runs among the background workers since 2026-10-18 (Phase 2), over the registry's Research Analysts and the builder's job runners.

## Database addresses for the skills command and the journal

The `skills` command builds its sandbox with the database addresses too, so `skills list` shows the same skills a Research Analyst would see. The redactor is given `.env` so the database passwords, which live only there, are masked in the journal.
