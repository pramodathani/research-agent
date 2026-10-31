# research_analyst_routes.py

Rewritten in milestone 17 on the shared `RouteGroup` base. It answers each Research Analyst's state, models and session, and adds the persona, pause and resume.

`preferred_model` is empty until someone chooses a model with `/model`; until then the Research Analyst follows its configured order, which `models` lists. The live test on 2026-10-17, in trading-agent, showed all four Research Analysts with an empty preferred model for this reason.

The parts and layout are optional so the old two-argument form still works; the gateway uses that form when it is given no route groups, which keeps the earlier gateway tests unchanged.

## Attachments on messages, since 2026-10-17

`MessageRequest.text` may now be empty when `attachment_ids` names at least one upload; a message with neither is refused with 422 by the model validator. At most ten files go with one message.

Each identifier is looked up in the Research Analyst's own uploads, so a message cannot attach another Research Analyst's file. An unknown identifier answers 422 rather than 404, because the route was found and it is the request's content that is wrong.

## GET /api/research-analysts/{research_analyst}/commands

Added on 2026-10-18 for the terminal program and the web page's slash menu. It is per Research Analyst because each Research Analyst has its own usable skills. The answer comes from `ResearchAnalystRuntime.command_catalogue()`, which reads the skill library from disk; like the other sync routes it runs in a worker thread, and it only reads.

## History

Until 2026-10-18 the routes also offered `POST /api/research-analysts/{research_analyst}/flatten`, which deliberately ran the Research Analyst's own `flatten_research_analyst` tool rather than calling UBI directly, so that the user's flatten went through the same risk engine, Research Analyst tag, order book and journal as the Research Analyst's own; its reason was prefixed with "From the user, through the API". Each Research Analyst's summary and the list also reported the mode (dry_run or live). The flatten route, the `mode` argument and the mode field were removed when trading-agent was turned into research-agent, and the parts are now used for the context route's list of tools.
