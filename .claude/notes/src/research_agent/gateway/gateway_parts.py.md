# gateway_parts.py

The API needs to reach many objects the Research Analyst builder creates: each Research Analyst's session store, cron store, skills, checkpoints and tools, and the shared proposals, subagents, packages and attachments. Passing them one by one to each route group would make the application's wiring long and fragile, so the builder collects them into two plain dataclasses as it builds the Research Analysts.

`ResearchAnalystParts` is per Research Analyst and `SharedParts` is shared. Each route group takes the whole bundle but uses only the fields it needs, which is why the tests can fill unused fields with `None`: a dataclass does not check types at run time.

Milestone 17 introduced both.

## `attachments`, since 2026-10-17

The one `AttachmentStore` is a shared part because the web routes and the Telegram channel both store uploads, and both must find them again when a message names them.

## History

On 2026-10-18, when trading-agent was turned into research-agent, the trading parts were removed: each Research Analyst's price alerts, and the shared UBI reader, account snapshot reader, risk engine, risk ledger, kill switch, Research Analyst order book and market calendar.
