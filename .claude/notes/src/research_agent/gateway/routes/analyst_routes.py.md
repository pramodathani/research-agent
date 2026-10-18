# analyst_routes.py

Rewritten in milestone 17 on the shared `RouteGroup` base. It answers each analyst's state, models and session, and adds the persona, pause and resume.

`preferred_model` is empty until someone chooses a model with `/model`; until then the analyst follows its configured order, which `models` lists. The live test on 2026-10-17, in trading-agent, showed all four analysts with an empty preferred model for this reason.

The parts and layout are optional so the old two-argument form still works; the gateway uses that form when it is given no route groups, which keeps the earlier gateway tests unchanged.

## Attachments on messages, since 2026-10-17

`MessageRequest.text` may now be empty when `attachment_ids` names at least one upload; a message with neither is refused with 422 by the model validator. At most ten files go with one message.

Each identifier is looked up in the analyst's own uploads, so a message cannot attach another analyst's file. An unknown identifier answers 422 rather than 404, because the route was found and it is the request's content that is wrong.

## GET /api/analysts/{analyst}/commands

Added on 2026-10-18 for the terminal program and the web page's slash menu. It is per analyst because each analyst has its own usable skills. The answer comes from `AnalystRuntime.command_catalogue()`, which reads the skill library from disk; like the other sync routes it runs in a worker thread, and it only reads.

## History

Until 2026-10-18 the routes also offered `POST /api/analysts/{analyst}/flatten`, which deliberately ran the analyst's own `flatten_analyst` tool rather than calling UBI directly, so that the user's flatten went through the same risk engine, analyst tag, order book and journal as the analyst's own; its reason was prefixed with "From the user, through the API". Each analyst's summary and the list also reported the mode (dry_run or live). The flatten route, the `mode` argument and the mode field were removed when trading-agent was turned into research-agent, and the parts are now used for the context route's list of tools.
