# schedule_routes.py

The job list joins three sources: the built-in jobs from research_agent.toml (heartbeat, rollover, scheduled checks), the jobs the Research Analyst or user created, and the run log. Each job gets its next three runs from the scheduler itself, so the list shows exactly what the scheduler will do.

A new job takes `instructions` or `command`, never both, the same split `cron_create` uses since the milestone 15 fix where Qwen put a sentence in the command field. Jobs created here are marked `created_by: user`.

Built-in jobs cannot be deleted here, because they would come back at the next start; the answer says to change research_agent.toml instead. On 2026-10-17 the live test in trading-agent showed this answer on the scalper Research Analyst, and "No job" on the main Research Analyst, which has no heartbeat.

"Run now" starts the job through the scheduler's normal path (`CronScheduler.run_now`), so it is recorded in runs.jsonl and its result arrives as a `cron_result` event like any other run. The heartbeat's own rule still applies: a heartbeat started while the Research Analyst is busy is skipped.

## History

On 2026-10-18, when trading-agent was turned into research-agent, the price alert routes (`GET /api/research-analysts/{research_analyst}/alerts` and `DELETE /api/research-analysts/{research_analyst}/alerts/{alert_id}`) and the job options `trading_days_only` and `market_hours_only` were removed. Until then the next runs shown in the list also skipped exchange holidays and the hours when NSE was closed.
