"""The job_log tool: shows the end of a long-running job's output.

Typical usage example:

  tool = JobLogTool(runner)
"""

import pydantic

from research_agent.jobs import job_runner as job_runner_module
from research_agent.tools import tool


class JobLogArguments(pydantic.BaseModel):
    """The arguments of job_log.

    Attributes:
        job_id: The job's id, from job_start or job_list.
        lines: How many of the last lines to show.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    job_id: str = pydantic.Field(min_length=1)
    lines: int = pydantic.Field(default=50, ge=1, le=500)


class JobLogTool(tool.Tool):
    """Shows a job's output."""

    name = 'job_log'
    description = 'Shows the last lines a background job printed, and whether it is still running.'
    arguments_model = JobLogArguments

    def __init__(self, runner: job_runner_module.JobRunner):
        """Creates the tool.

        Args:
            runner (job_runner_module.JobRunner): The Research Analyst's job runner.
        """
        self._runner = runner

    async def run(self, arguments: JobLogArguments) -> tool.ToolResult:
        """Reads the job's output.

        Args:
            arguments (JobLogArguments): The job and how many lines.

        Returns:
            tool.ToolResult: The job's state and its last lines, or why there are none.
        """
        record = self._runner.store.find(arguments.job_id)
        if record is None:
            return tool.ToolResult.error(
                f'No job with id {arguments.job_id}; see job_list.'
            )
        record = await self._runner.refresh(record)
        tail = self._runner.log_tail(record.job_id, arguments.lines)
        return tool.ToolResult.success(f'{record.describe()}\n{tail}')
