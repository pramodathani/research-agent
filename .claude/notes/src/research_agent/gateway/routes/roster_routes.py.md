# gateway/routes/roster_routes.py

The routes that change which Research Analysts exist were added on 2026-10-18 for Phase 1. They are a group of their own rather than more routes in research_analyst_routes.py, because they need the Research Analyst registry while the Research Analyst routes only read running Research Analysts, and research_analyst_routes.py was already the largest route group.

- `POST /api/research-analysts` takes the name, project, source, instructions, an optional backend order and `introduce`. It answers 201 with the record, or 400 with the store's reason (a bad or taken name, an empty project, an unknown backend). `introduce` defaults to true; the tests and the command line's scripted uses can switch it off so no model turn is started.
- `POST /api/research-analysts/{research_analyst}/retire` and `/restore` answer 400 rather than 404 for an unknown Research Analyst, because the registry's refusal says why (no such running Research Analyst, the last one, not retired) in one message.
- `GET /api/research-analyst-records` lists every record with a `running` flag. It is not `/api/research-analysts/records`, which the Research Analyst routes would read as a Research Analyst named "records".

Verified live on 2026-10-18: `research-agent research-analysts new probe-momentum --project ... --source ...` created and started the Research Analyst through these routes, it answered its introduction with a plan that asked for the paywalled PDF and waited for the go-ahead, and `retire` stopped it and listed it as retired.
