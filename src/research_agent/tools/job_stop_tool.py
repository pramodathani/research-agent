"""The job_stop tool: stops one of the Research Analyst's long-running jobs.

Typical usage example:

  tool = JobStopTool(runner)
"""

import pydantic

from research_agent.jobs import job_runner as job_runner_module
from research_agent.tools import tool


class JobStopArguments(pydantic.BaseModel):
    """The arguments of job_stop.

    Attributes:
        job_id: The job's id, from job_start or job_list.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    job_id: str = pydantic.Field(min_length=1)


class JobStopTool(tool.Tool):
    """Stops a job."""

    name = 'job_stop'
    description = 'Stops one of your running background jobs, such as a preview server you no longer need or a download that went wrong.'
    arguments_model = JobStopArguments

    def __init__(self, runner: job_runner_module.JobRunner):
        """Creates the tool.

        Args:
            runner (job_runner_module.JobRunner): The Research Analyst's job runner.
        """
        self._runner = runner

    async def run(self, arguments: JobStopArguments) -> tool.ToolResult:
        """Stops the job.

        Args:
            arguments (JobStopArguments): The job.

        Returns:
            tool.ToolResult: The job's state now, or why it could not be stopped.
        """
        try:
            record = await self._runner.stop(arguments.job_id)
        except job_runner_module.JobError as error:
            return tool.ToolResult.error(str(error))
        return tool.ToolResult.success(record.describe())
