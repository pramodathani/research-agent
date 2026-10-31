"""The job_start tool: starts a long-running command that outlives the gateway.

Typical usage example:

  tool = JobStartTool(runner)
"""

import pydantic

from research_agent.jobs import job_runner as job_runner_module
from research_agent.tools import tool


class JobStartArguments(pydantic.BaseModel):
    """The arguments of job_start.

    Attributes:
        name: A short name for the job, such as "Download bhavcopies 2005-2026".
        command: The shell command, run in your sandbox from your project folder.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    name: str = pydantic.Field(min_length=1, max_length=80)
    command: str = pydantic.Field(min_length=1)


class JobStartTool(tool.Tool):
    """Starts a job."""

    name = 'job_start'
    description = 'Starts a long-running shell command as a background job, such as a large download, a long backtest grid or a preview web server, and returns its id at once. It runs in your sandbox from your project folder, keeps running if the gateway restarts, and is stopped after a day at most. When it ends you get a message with its exit status and the end of its output, so do not wait or poll for it; job_list and job_log show how it is going. Use bash_run for anything that finishes within a couple of minutes.'
    arguments_model = JobStartArguments

    def __init__(self, runner: job_runner_module.JobRunner):
        """Creates the tool.

        Args:
            runner (job_runner_module.JobRunner): The Research Analyst's job runner.
        """
        self._runner = runner

    async def run(self, arguments: JobStartArguments) -> tool.ToolResult:
        """Starts the job.

        Args:
            arguments (JobStartArguments): The job.

        Returns:
            tool.ToolResult: The job's id, or why it could not start.
        """
        try:
            record = await self._runner.start(arguments.name, arguments.command)
        except job_runner_module.JobError as error:
            return tool.ToolResult.error(str(error))
        return tool.ToolResult.success(
            f'Started job {record.job_id} ({record.name}). You will get a message when it ends.'
        )
