# Scheduling and webhooks

An agent that only answers messages is not always on. Two parts of the gateway wake the Research Analysts without a message from you: the **cron scheduler**, which runs on the clock, and **webhooks**, which let your own scripts wake a Research Analyst. A third, the job watcher, wakes a Research Analyst when one of its long jobs ends, as [The workbench](workbench.md#long-jobs) explains.

## The cron scheduler

Every Research Analyst has built-in jobs from its record, `workspace/research_analysts/<name>/research_analyst.toml`, and its own jobs from `cron/jobs.json`. A new Research Analyst's record gets `heartbeat_minutes` and `rollover_time` from the `[research_analysts]` defaults in `research_agent.toml`. Schedules are five-field cron expressions in India time, such as `0 9 * * 1-5` for 09:00 on weekdays, and the table below lists the kinds of job.

| Job | Set by | What it does |
|---|---|---|
| Heartbeat | `heartbeat_minutes` | Wakes the Research Analyst to look at its running background jobs and its plans; it answers `NOTHING_TO_DO` silently when nothing needs doing. It is off unless set, because every heartbeat is a model turn. A heartbeat is skipped while the Research Analyst is busy, waiting for a turn slot, or has messages queued; a sleeping Research Analyst still gets it, and wakes for it |
| Scheduled checks | `scheduled_checks` | Wakes the Research Analyst at set times each day to do what its Persona.md says for that time |
| Rollover | `rollover_time`, 23:30 by default | Summarises the day and starts a fresh session |
| The Research Analyst's own jobs | `cron_create`, `schedule_wakeup`, or the Schedule page | An instruction to the Research Analyst, a shell command run in the sandbox without a model, or a task for a subagent |

A Research Analyst would use its own jobs for work such as re-running a study's tests each night. A long download needs no scheduled check, because a download started with `job_start` wakes the Research Analyst when it ends.

<figure class="diagram">
--8<-- "docs/assets/diagrams/scheduler.svg"
<figcaption>The scheduler times every Research Analyst's jobs on the India clock. The orange dots wake the Research Analyst, run a command job or start a subagent job; the blue dots are results.</figcaption>
</figure>

A run missed while the gateway was down is made up once after it starts again, if it was due within the last 24 hours, and every run is recorded and shown on the Schedule page.

## Webhooks

`POST /hooks/wake/<research_analyst>` lets your own scripts, or another service, wake a Research Analyst with a message. The body is the message, as plain text or as JSON with a `text` or `message` field. The webhook's own token goes in a `token` query parameter, for services that cannot set headers, or in an `X-Webhook-Token` header. It is a separate token from the gateway's, so pasting it into another service never exposes the token that controls the gateway. Without `RESEARCH_AGENT_WEBHOOK_TOKEN` in `.env`, the route answers 404 as if it did not exist.

For example, a download script could tell the Research Analyst when it has finished:

```bash
curl -X POST "http://127.0.0.1:8140/hooks/wake/general?token=$WEBHOOK_TOKEN" \
     -d "The NSE bhavcopy download for 2000 to 2025 has finished."
```
