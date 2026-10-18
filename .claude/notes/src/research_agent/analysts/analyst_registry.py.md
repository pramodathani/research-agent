# analysts/analyst_registry.py

The registry is the one place that knows which analysts are running. It was added on 2026-10-18 for Phase 1, so analysts can be created and retired without restarting the gateway.

## Shared dictionaries instead of copies

Before Phase 1 the application built a dictionary of analysts once and handed it, or copies and name lists made from it, to about a dozen parts: the route groups, the cron scheduler, Telegram, the request responder, the usage tracker and each prompt builder's list of other analysts. An analyst added later would have been invisible to most of them.

The registry now owns `analysts`, `tool_registries` and `schedules`, and the builder's `analyst_parts()` returns its own dictionary rather than a copy. Every part is given these same objects, and they all look analysts up on each use (the scheduler reads its schedules on every tick, the responder and Telegram call `.get`), so a new analyst is visible everywhere the moment `_add` puts it in. Prompts ask `builder.set_roster(registry.names)` for the other analysts' names each time they are built, so an existing analyst's next prompt names a new colleague.

The usage tracker still receives the names once, at start, because it uses them only to replay today's journals; a new analyst has no journal to replay.

## Tasks

Each analyst runs as its own asyncio task. The gateway calls `start()` in its lifespan and `stop()` when the server stops, through the `AnalystRunner` protocol in gateway_application.py. An analyst created after `start()` gets its task at once; retiring cancels its task, waits for it to close its model processes and tools, and removes it from every dictionary. A lock keeps two creations or a creation and a retirement from interleaving.

## The introduction

A new analyst is sent `INTRODUCTION` as a user message: restate the project, say whether the source can be had, propose first steps, and wait for the user to say go. The plan's first approval gate is the adaptation plan, which needs the paper read; until the project stages of Phase 4 exist, this keeps a new analyst from starting a long piece of work on its own the moment it is created, and shows the user at once that it understood the project.

## The last analyst

The last running analyst cannot be retired, because Telegram's default analyst, the web page's selected analyst and the command line's default all need at least one to talk to.
