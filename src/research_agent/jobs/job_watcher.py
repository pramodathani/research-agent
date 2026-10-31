"""Notices when Research Analysts' long-running jobs end, and wakes each Research Analyst with the outcome.

The watcher runs beside the Research Analysts in the gateway. Every few seconds it asks each running Research Analyst's job runner which of its jobs have ended, and gives the Research Analyst a message naming the job, its exit status and the last lines of its output, so the Research Analyst can carry on without polling. A job that ended while the gateway was down is noticed on the first check after the restart, because the job runs under systemd and its record and exit status are on disk.

Typical usage example:

  watcher = JobWatcher(registry.research_analysts, builder.job_runners())
  await watcher.run()
"""

import asyncio
import logging
from collections.abc import Mapping

from research_agent.jobs import job_runner as job_runner_module
from research_agent.jobs import job_store as job_store_module
from research_agent.runtime import research_analyst_runtime
from research_agent.runtime import trigger as trigger_module

_LOGGER = logging.getLogger(__name__)
_CHECK_SECONDS = 10.0
_REPORTED_LINES = 30


class JobWatcher:
    """Tells Research Analysts when their jobs end."""

    def __init__(
        self,
        research_analysts: Mapping[
            str, research_analyst_runtime.ResearchAnalystRuntime
        ],
        runners: Mapping[str, job_runner_module.JobRunner],
        check_seconds: float = _CHECK_SECONDS,
    ):
        """Creates the watcher.

        Args:
            research_analysts (Mapping[str, research_analyst_runtime.ResearchAnalystRuntime]): The running Research Analysts, shared with the registry.
            runners (Mapping[str, job_runner_module.JobRunner]): Each Research Analyst's job runner, shared with the builder.
            check_seconds (float): How long to wait between checks.
        """
        self._research_analysts = research_analysts
        self._runners = runners
        self._check_seconds = check_seconds

    async def check(self) -> int:
        """Checks every running Research Analyst's jobs once and reports each that ended.

        Returns:
            int: How many Research Analysts were told about an ended job.
        """
        told = 0
        for research_analyst_name, runner in list(self._runners.items()):
            research_analyst = self._research_analysts.get(
                research_analyst_name
            )
            if research_analyst is None:
                continue
            await runner.refresh_all()
            for record in runner.store.records():
                if record.state == job_store_module.RUNNING or record.reported:
                    continue
                research_analyst.submit(
                    trigger_module.Trigger.now(
                        trigger_module.TriggerSource.JOB,
                        research_analyst_name,
                        self._message(runner, record),
                    )
                )
                runner.mark_reported(record)
                told += 1
        return told

    async def run(self) -> None:
        """Checks every few seconds until cancelled."""
        while True:
            try:
                await self.check()
            except (OSError, ValueError) as error:
                _LOGGER.warning(
                    "Could not check the Research Analysts' jobs: %s", error
                )
            await asyncio.sleep(self._check_seconds)

    def _message(
        self,
        runner: job_runner_module.JobRunner,
        record: job_store_module.JobRecord,
    ) -> str:
        """Writes the message that tells a Research Analyst its job ended.

        Args:
            runner (job_runner_module.JobRunner): The Research Analyst's job runner, for the output.
            record (job_store_module.JobRecord): The job.

        Returns:
            str: The message.
        """
        if record.state == job_store_module.FINISHED:
            outcome = f'finished with exit status {record.exit_status}'
        else:
            outcome = (
                'ended without an exit status, so it was killed or crashed'
            )
        tail = runner.log_tail(record.job_id, _REPORTED_LINES)
        return '\n'.join(
            [
                f'[Background job ended] {record.name} (job {record.job_id}) {outcome}. It started at {record.started_at}.',
                f'Its last {_REPORTED_LINES} lines of output:',
                tail,
                'Carry on with your work from here; job_log shows more of its output.',
            ]
        )
