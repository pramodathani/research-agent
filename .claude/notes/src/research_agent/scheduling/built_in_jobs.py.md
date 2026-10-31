# built_in_jobs.py

The heartbeat and the daily rollover come from the Research Analyst's settings in research_agent.toml (`heartbeat_minutes`, `rollover_time`), not from jobs.json, so the Research Analyst cannot delete them; `cron_list` shows them.

- **Heartbeat**: off by default, because every heartbeat is a model turn (on Claude, part of the Max subscription's limits). When on, it runs every N minutes, around the clock, and asks the Research Analyst to look at its running background jobs and plans. The Research Analyst may answer `NOTHING_TO_DO`.
- **Rollover**: `/rollover` once a day at 23:30 India time by default, so the day's summary and skill review run at the end of the day. The session keeper's lazy rollover on the first turn of a new date still exists as a fallback.

## Scheduled checks (milestone 16)

A Research Analyst's `scheduled_checks` times become built-in jobs `check-HHMM` every day, telling the Research Analyst to do what its Persona.md says for that time; it may answer NOTHING_TO_DO. They do not catch up after a restart, because a routine planned for one time of day is usually of little use hours later. cron_delete refuses them like the other built-ins.

## History

On 2026-10-18, when trading-agent was turned into research-agent, the market-hours and trading-day limits were removed. Until then the heartbeat ran only while NSE equities traded, and looked at positions, orders and price alerts; the rollover ran at 15:45 on trading days, right after the close, and was called "After-close rollover"; and scheduled checks ran only on trading days.
