# types.ts

These interfaces mirror the JSON the gateway's routes return. They are written by hand from the route code rather than generated, which keeps the build simple; when a route's answer changes, this file must change with it.

## `Attachment`, since 2026-10-17

Mirrors `Attachment.to_json_dictionary` in Python, minus the absolute `path`, which the page has no use for.

## `AnalystRecord` and `NewAnalyst`, since 2026-10-18

`AnalystRecord` mirrors `RosterRoutes._record_document`. `running` is optional because only the list route adds it; the create, retire and restore routes answer with the record alone. `NewAnalyst` is the body of `POST /api/analysts`; the page leaves `backend_order` out so the gateway uses its defaults.

`AnalystSummary.state` stays a plain string. Besides `idle`, `busy` and `stopped` it can now be `sleeping` and `waiting`, which `analystStateWords` puts into words.
