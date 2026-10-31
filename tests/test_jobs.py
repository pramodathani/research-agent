"""Tests for long-running jobs, run against the real systemd user manager and bwrap."""

import asyncio
import shutil
from pathlib import Path

import pytest

from research_agent.jobs import job_runner
from research_agent.jobs import job_store
from research_agent.jobs import job_watcher
from research_agent.runtime import trigger as trigger_module
from research_agent.tools import bash_sandbox

pytestmark = pytest.mark.skipif(
    shutil.which('systemd-run') is None or shutil.which('bwrap') is None,
    reason='systemd-run or bwrap is not installed',
)


class _RecordingResearchAnalyst:
    """Stands in for a running Research Analyst and records the triggers it is given.

    Attributes:
        triggers: The triggers submitted, in order.
    """

    def __init__(self):
        """Creates the stand-in with no triggers."""
        self.triggers: list[trigger_module.Trigger] = []

    def submit(self, trigger: trigger_module.Trigger) -> None:
        """Records a trigger.

        Args:
            trigger (trigger_module.Trigger): The trigger.
        """
        self.triggers.append(trigger)


class _Folders:
    """A Research Analyst's scratch, project and jobs folders, and a way to build its runner.

    Attributes:
        scratch: The scratch folder.
        project: The project folder.
        jobs: The folder of the job records.
    """

    def __init__(self, tmp_path: Path):
        """Creates the folders.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        self.scratch = tmp_path / 'scratch'
        self.scratch.mkdir()
        self.project = tmp_path / 'project'
        self.jobs = tmp_path / 'jobs'

    def runner(self) -> job_runner.JobRunner:
        """Builds a job runner, as the gateway does each time it starts.

        Returns:
            job_runner.JobRunner: A runner over the same folders as any other built here.
        """
        sandbox = bash_sandbox.BashSandbox(
            self.scratch,
            [],
            project_directory=self.project,
        )
        return job_runner.JobRunner(
            'test-research-analyst',
            sandbox,
            job_store.JobStore(self.jobs),
            self.scratch,
        )


async def _until_ended(
    runner: job_runner.JobRunner, job_id: str
) -> job_store.JobRecord:
    """Waits up to ten seconds for a job to end.

    Args:
        runner (job_runner.JobRunner): The runner.
        job_id (str): The job.

    Returns:
        job_store.JobRecord: The ended job.

    Raises:
        AssertionError: It was still running after ten seconds.
    """
    for _ in range(100):
        record = await runner.refresh(runner.store.find(job_id))
        if record.state != job_store.RUNNING:
            return record
        await asyncio.sleep(0.1)
    raise AssertionError(f'Job {job_id} is still running')


class TestJobs:
    """Jobs run under systemd, report how they ended, and can be stopped."""

    def test_finished_job_is_reported_once(self, tmp_path: Path) -> None:
        """A job runs in the project folder, its exit status and output are kept, and the Research Analyst is told once.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        folders = _Folders(tmp_path)
        runner = folders.runner()
        research_analyst = _RecordingResearchAnalyst()
        watcher = job_watcher.JobWatcher(
            {
                'test-research-analyst': research_analyst,
            },
            {
                'test-research-analyst': runner,
            },
        )

        async def scenario() -> tuple[job_store.JobRecord, int, int]:
            """Starts a job, waits for it, and checks twice.

            Returns:
                tuple[job_store.JobRecord, int, int]: The ended job, and how many Research Analysts each check told.
            """
            started = await runner.start(
                'Write a file', 'pwd; echo made > made.txt; exit 3'
            )
            ended = await _until_ended(runner, started.job_id)
            return ended, await watcher.check(), await watcher.check()

        ended, first, second = asyncio.run(scenario())

        assert ended.state == job_store.FINISHED
        assert ended.exit_status == 3
        assert (folders.project / 'made.txt').read_text() == 'made\n'
        assert str(folders.project.resolve()) in runner.log_tail(
            ended.job_id, 5
        )
        assert first == 1
        assert second == 0
        assert (
            research_analyst.triggers[0].source
            == trigger_module.TriggerSource.JOB
        )
        assert 'exit status 3' in research_analyst.triggers[0].text

    def test_job_outlives_its_runner_and_can_be_stopped(
        self, tmp_path: Path
    ) -> None:
        """A job keeps running when the runner that started it is gone, a new runner finds it, and stopping it ends it.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        folders = _Folders(tmp_path)

        async def scenario() -> tuple[str, str, job_store.JobRecord]:
            """Starts a long job with one runner, then checks and stops it with another.

            Returns:
                tuple[str, str, job_store.JobRecord]: The job's state seen by the second runner, its unit's state after stopping, and the stopped record.
            """
            started = await folders.runner().start('Sleep', 'sleep 60')
            second_runner = folders.runner()
            seen = await second_runner.refresh(
                second_runner.store.find(started.job_id)
            )
            stopped = await second_runner.stop(started.job_id)
            process = await asyncio.create_subprocess_exec(
                'systemctl',
                '--user',
                'is-active',
                started.unit,
                stdout=asyncio.subprocess.PIPE,
            )
            output, _ = await process.communicate()
            return seen.state, output.decode().strip(), stopped

        seen_state, unit_state, stopped = asyncio.run(scenario())

        assert seen_state == job_store.RUNNING
        assert unit_state != 'active'
        assert stopped.state == job_store.STOPPED
