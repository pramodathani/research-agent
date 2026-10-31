# jobs/job_runner.py

Long jobs were added on 2026-10-18 for Phase 2. In the Jegadeesh and Titman study, Claude Code's background downloads (an hour of NSE bhavcopies, then the index files) died twice when its session ended, and the work had to be redone in foreground chunks of under ten minutes. The plan's acceptance test for this phase is that a one-hour download survives a gateway restart.

## Why systemd-run

The terminal's own background jobs (`bash_background`) are children of the Research Analyst's bash process, which is a child of the gateway, so they die with either. A job started with `systemd-run --user` is a transient unit of the user's systemd manager instead: the gateway only asks systemd to start it, and a restart of the gateway, or of the research-agent service, leaves it running. systemd is already how the gateway itself is kept running, so nothing new needs installing. The job still runs inside the Research Analyst's bwrap sandbox, built exactly as for the terminal, so it can write only to the scratch and project folders and sees no secrets.

## Files

The command is written to `scratch/jobs/<id>/command.sh` and run as `bash command.sh; echo $? > exit_status`, so the exit status survives even though the unit is collected (`--collect`) as soon as it ends. systemd appends the output to `output.log`. These are in scratch because the job must be able to write its exit status from inside the sandbox; the record itself is in the Research Analyst's `jobs/jobs.json`, outside the sandbox, so a job cannot rewrite its own record.

## States

A job is `running` while its unit is active; `finished` with its status once the unit is gone and `exit_status` exists; `lost` when the unit is gone without one (killed, or the machine restarted); `stopped` when the Research Analyst or user stopped it, which counts as already reported. `RuntimeMaxSec` stops any job after a day, so a forgotten server or loop cannot run for ever.

Verified on 2026-10-18 by tests against the real systemd: a job's exit status 3 and its output were recorded, and a job started by one runner was found running by a second runner, as after a gateway restart, and stopped by it.

A job can write its own `exit_status` file, since it lives in scratch, which the job may write. That only lets a job misreport its own outcome to its own Research Analyst; the record in `jobs.json` stays outside the sandbox. This was judged acceptable on 2026-10-18.
