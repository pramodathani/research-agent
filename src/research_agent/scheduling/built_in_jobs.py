"""The two jobs every Research Analyst gets from research_agent.toml rather than from its jobs file.

- The heartbeat wakes the Research Analyst every few minutes to look at its running jobs and plans. It is off unless the Research Analyst's heartbeat_minutes is set, because every heartbeat is a model turn. A heartbeat the Research Analyst answers with NOTHING_TO_DO produces no message.
- The rollover runs /rollover once a day, 23:30 by default, so the day's summary and the skill review happen at the end of the day instead of with the next morning's first message.
- Each scheduled check wakes the Research Analyst at a set time each day, such as 09:05, to follow its Persona.md's routine for that time; the Research Analyst may answer NOTHING_TO_DO.

Typical usage example:

  jobs = BuiltInJobs().jobs(heartbeat_minutes=15, rollover_time='23:30')
"""

from research_agent.scheduling import cron_job as cron_job_module

HEARTBEAT_TEXT = '[Heartbeat] Look at your running background jobs and your plans, and act if something needs doing. If nothing does, reply with exactly NOTHING_TO_DO and nothing else.'
NOTHING_TO_DO = 'NOTHING_TO_DO'
CHECK_TEXT = '[Scheduled check at {time}] Do what your Persona.md says for this time of day. If nothing needs doing, reply with exactly NOTHING_TO_DO and nothing else.'


class BuiltInJobs:
    """Makes a Research Analyst's built-in jobs."""

    def jobs(
        self,
        heartbeat_minutes: int | None,
        rollover_time: str,
        scheduled_checks: list[str] | None = None,
    ) -> list[cron_job_module.CronJob]:
        """The built-in jobs for a Research Analyst's settings.

        Args:
            heartbeat_minutes (int | None): Minutes between heartbeats, or None for no heartbeat.
            rollover_time (str): "HH:MM" India time each day when the session rolls over.
            scheduled_checks (list[str] | None): "HH:MM" India times each day for the Research Analyst's routine checks.

        Returns:
            list[cron_job_module.CronJob]: The rollover job, each scheduled check, and the heartbeat when it is on.
        """
        hour, minute = rollover_time.split(':')
        jobs = [
            cron_job_module.CronJob(
                job_id='rollover',
                name='Daily rollover',
                kind=cron_job_module.AGENT,
                schedule=f'{int(minute)} {int(hour)} * * *',
                run_at=None,
                text='/rollover',
                created_by='built-in',
                catch_up=True,
            ),
        ]
        for check_time in scheduled_checks or []:
            check_hour, check_minute = check_time.split(':')
            jobs.append(
                cron_job_module.CronJob(
                    job_id=f'check-{check_hour}{check_minute}',
                    name=f'Scheduled check at {check_time}',
                    kind=cron_job_module.AGENT,
                    schedule=f'{int(check_minute)} {int(check_hour)} * * *',
                    run_at=None,
                    text=CHECK_TEXT.format(time=check_time),
                    created_by='built-in',
                    catch_up=False,
                )
            )
        if heartbeat_minutes is not None:
            jobs.append(
                cron_job_module.CronJob(
                    job_id='heartbeat',
                    name='Heartbeat',
                    kind=cron_job_module.AGENT,
                    schedule=f'*/{heartbeat_minutes} * * * *',
                    run_at=None,
                    text=HEARTBEAT_TEXT,
                    created_by='built-in',
                    catch_up=False,
                )
            )
        return jobs
