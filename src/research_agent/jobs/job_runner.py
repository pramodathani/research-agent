"""Starts a Research Analyst's long-running jobs as systemd user units, so they outlive the gateway.

A job is a shell command run in the Research Analyst's sandbox, from its project folder, like a terminal command. Instead of being a child of the gateway, it is started with `systemd-run --user`, so systemd owns the process: when the gateway restarts, the job carries on, and the gateway finds it again from the job's record.

  scratch/jobs/<id>/command.sh   the command, as the Research Analyst gave it
  scratch/jobs/<id>/output.log   everything it prints
  scratch/jobs/<id>/exit_status  its exit status, written when it ends

A job whose unit has gone away without writing an exit status was killed or crashed, and is recorded as lost. Every job is stopped by systemd after a day at most, so a forgotten loop cannot run for ever.

Typical usage example:

  runner = JobRunner('momentum', sandbox, store, scratch_directory)
  record = await runner.start('Download bhavcopies', 'python3 -m study.download')
  record = await runner.refresh(record)
"""

import asyncio
import dataclasses
import datetime
import shutil
import uuid
import zoneinfo
from pathlib import Path

from research_agent.jobs import job_store as job_store_module
from research_agent.tools import bash_sandbox as bash_sandbox_module

_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')
_LONGEST_RUN_SECONDS = 86400
_ACTIVE_STATES = (
    'active',
    'activating',
    'reloading',
)


class JobError(RuntimeError):
    """A job could not be started, found or stopped."""


class JobRunner:
    """Starts, checks and stops one Research Analyst's jobs."""

    def __init__(
        self,
        research_analyst_name: str,
        sandbox: bash_sandbox_module.BashSandbox,
        store: job_store_module.JobStore,
        scratch_directory: Path,
    ):
        """Creates the runner.

        Args:
            research_analyst_name (str): The Research Analyst, named in each job's unit.
            sandbox (bash_sandbox_module.BashSandbox): The Research Analyst's sandbox, which each job runs in.
            store (job_store_module.JobStore): The Research Analyst's job records.
            scratch_directory (Path): The Research Analyst's scratch folder, where each job's command, output and exit status are kept.
        """
        self.research_analyst_name = research_analyst_name
        self.store = store
        self._sandbox = sandbox
        self._jobs_directory = scratch_directory.resolve() / 'jobs'

    async def start(
        self, name: str, command: str
    ) -> job_store_module.JobRecord:
        """Starts a job.

        Args:
            name (str): A name for people.
            command (str): The shell command.

        Returns:
            job_store_module.JobRecord: The new job's record.

        Raises:
            JobError: systemd-run is missing or refused to start the job.
        """
        systemd_run = shutil.which('systemd-run')
        if systemd_run is None:
            raise JobError('systemd-run is not installed, so jobs cannot run.')
        job_id = uuid.uuid4().hex[:8]
        folder = self.folder(job_id)
        folder.mkdir(parents=True)
        script = folder / 'command.sh'
        script.write_text(command + '\n', encoding='utf-8')
        log = folder / 'output.log'
        log.touch()
        unit = f'research-agent-job-{self.research_analyst_name}-{job_id}'
        inside = self._sandbox.command(
            [
                'bash',
                '--noprofile',
                '--norc',
                '-c',
                f'bash {script}; echo $? > {folder / "exit_status"}',
            ]
        )
        arguments = [
            systemd_run,
            '--user',
            '--quiet',
            '--collect',
            '--unit',
            unit,
            '--property',
            f'StandardOutput=append:{log}',
            '--property',
            f'StandardError=append:{log}',
            '--property',
            f'RuntimeMaxSec={_LONGEST_RUN_SECONDS}',
            *inside,
        ]
        process = await asyncio.create_subprocess_exec(
            *arguments,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        output, _ = await process.communicate()
        if process.returncode != 0:
            raise JobError(
                f'systemd-run refused the job: {output.decode(errors="replace").strip()}'
            )
        record = job_store_module.JobRecord(
            job_id=job_id,
            name=name,
            command=command,
            unit=unit,
            started_at=self._now(),
        )
        self.store.add(record)
        return record

    async def refresh(
        self, record: job_store_module.JobRecord
    ) -> job_store_module.JobRecord:
        """Checks whether a running job has ended, and saves it if so.

        Args:
            record (job_store_module.JobRecord): The job.

        Returns:
            job_store_module.JobRecord: The job as it now stands.
        """
        if record.state != job_store_module.RUNNING:
            return record
        if await self._unit_state(record.unit) in _ACTIVE_STATES:
            return record
        exit_file = self.folder(record.job_id) / 'exit_status'
        state = job_store_module.LOST
        exit_status = None
        if exit_file.is_file():
            text = exit_file.read_text(encoding='utf-8').strip()
            if text.lstrip('-').isdigit():
                state = job_store_module.FINISHED
                exit_status = int(text)
        ended = dataclasses.replace(
            record,
            state=state,
            exit_status=exit_status,
            finished_at=self._now(),
        )
        self.store.replace(ended)
        return ended

    async def refresh_all(self) -> list[job_store_module.JobRecord]:
        """Checks every running job.

        Returns:
            list[job_store_module.JobRecord]: The jobs that were found to have ended just now.
        """
        ended = []
        for record in self.store.running():
            refreshed = await self.refresh(record)
            if refreshed.state != job_store_module.RUNNING:
                ended.append(refreshed)
        return ended

    async def stop(self, job_id: str) -> job_store_module.JobRecord:
        """Stops a running job.

        Args:
            job_id (str): The job.

        Returns:
            job_store_module.JobRecord: The job, now stopped or already ended.

        Raises:
            JobError: There is no such job.
        """
        record = self.store.find(job_id)
        if record is None:
            raise JobError(f'No job with id {job_id}.')
        if record.state != job_store_module.RUNNING:
            return record
        process = await asyncio.create_subprocess_exec(
            'systemctl',
            '--user',
            'stop',
            record.unit,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await process.wait()
        stopped = dataclasses.replace(
            record,
            state=job_store_module.STOPPED,
            finished_at=self._now(),
            reported=True,
        )
        self.store.replace(stopped)
        return stopped

    def mark_reported(self, record: job_store_module.JobRecord) -> None:
        """Records that the Research Analyst has been told the job ended.

        Args:
            record (job_store_module.JobRecord): The job.
        """
        self.store.replace(dataclasses.replace(record, reported=True))

    def log_tail(self, job_id: str, line_count: int) -> str:
        """The last lines a job printed.

        Args:
            job_id (str): The job.
            line_count (int): How many lines to return.

        Returns:
            str: The lines, or a note that there is no output yet.
        """
        log = self.folder(job_id) / 'output.log'
        if not log.is_file():
            return '(no output yet)'
        lines = log.read_text(encoding='utf-8', errors='replace').splitlines()
        if not lines:
            return '(no output yet)'
        return '\n'.join(lines[-line_count:])

    def folder(self, job_id: str) -> Path:
        """The folder holding one job's command, output and exit status.

        Args:
            job_id (str): The job.

        Returns:
            Path: scratch/jobs/<id>.
        """
        return self._jobs_directory / job_id

    async def _unit_state(self, unit: str) -> str:
        """Asks systemd whether a job's unit is still running.

        Args:
            unit (str): The unit's name.

        Returns:
            str: Such as "active", or "inactive" once the unit has ended and been removed.
        """
        process = await asyncio.create_subprocess_exec(
            'systemctl',
            '--user',
            'is-active',
            unit,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        output, _ = await process.communicate()
        return output.decode().strip()

    def _now(self) -> str:
        """The current India time.

        Returns:
            str: An ISO 8601 string to the second.
        """
        return datetime.datetime.now(_INDIA).isoformat(timespec='seconds')
