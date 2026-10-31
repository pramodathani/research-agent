"""The job_list tool: lists the Research Analyst's long-running jobs.

Typical usage example:

  tool = JobListTool(runner)
"""

from research_agent.jobs import job_runner as job_runner_module
from research_agent.tools import tool


class JobListTool(tool.Tool):
    """Lists the jobs."""

    name = 'job_list'
    description = "Lists your background jobs from job_start, newest last, with each one's id and whether it is running, finished (with its exit status), stopped or lost."

    def __init__(self, runner: job_runner_module.JobRunner):
        """Creates the tool.

        Args:
            runner (job_runner_module.JobRunner): The Research Analyst's job runner.
        """
        self._runner = runner

    async def run(self, arguments: tool.NoArguments) -> tool.ToolResult:
        """Checks the running jobs, then lists every job.

        Args:
            arguments (tool.NoArguments): No arguments.

        Returns:
            tool.ToolResult: One line per job.
        """
        del arguments
        await self._runner.refresh_all()
        lines = []
        for record in self._runner.store.records():
            lines.append(record.describe())
        if not lines:
            return tool.ToolResult.success('You have no background jobs.')
        return tool.ToolResult.success('\n'.join(lines))
