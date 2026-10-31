# cron_job.py

A job is either repeating (five cron fields in India time, through `croniter`) or one-off (`run_at`). The next and previous runs come straight from `croniter`, with no filtering.

`catch_up` decides whether a run missed while the gateway was down is made up after a restart: on for user and Research Analyst jobs and the rollover, off for the heartbeat, where an old heartbeat has no value.

Jobs are frozen dataclasses checked in `__post_init__`, so an invalid job can never be stored or run; an invalid entry in jobs.json is skipped with a warning.

## History

Until 2026-10-18 a repeating job had two options: `trading_days_only` (default on) skipped weekends and holidays from the market calendar, and `market_hours_only` kept only times when NSE equities were open according to `ExchangeHours`, which handled the 09:15 start that cron fields cannot express. Candidates were searched up to 2,000 steps, enough for a five-minute heartbeat across a long holiday weekend. Both options, and the search, were removed when trading-agent was turned into research-agent. An old jobs.json entry that still carries the two fields now fails in `from_json_dictionary` with a `TypeError` for the unknown fields, so the job store skips it with a warning, like any other invalid entry.
