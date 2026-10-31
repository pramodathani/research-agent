# jobs/job_watcher.py

The watcher tells a Research Analyst when one of its jobs ends, so the Research Analyst never has to poll: it gets a message with the job's name, how it ended and its last 30 lines of output, and carries on from there. The message's trigger source is `job`, and a Research Analyst's answer to it is pushed to Telegram and the phone like answers to scheduled jobs, because the user is usually not watching when a long job ends.

It checks every ten seconds. A job that ended while the gateway was down is reported on the first check after the restart, because its record and exit status are on disk. Retired Research Analysts are skipped; their jobs are reported if they are restored. Added on 2026-10-18 for Phase 2.
