# CronPage.tsx

The page is named Schedule in the sidebar, since "cron" means nothing to someone who has not used Unix. Built-in jobs (heartbeat, rollover, scheduled checks) can be run now but not deleted, because they come from research_agent.toml. The next runs come from the scheduler itself, so the page never computes a cron expression on its own.

The form creates repeating jobs only. One-off jobs are created by the Research Analysts with schedule_wakeup, which is the common case for them.

Jobs are plain cron since 2026-10-18: the "trading days only" and "market hours only" options and the price alerts section were removed when the harness stopped trading.
