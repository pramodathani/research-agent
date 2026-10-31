"""The github_enable_pages tool: turns on GitHub Pages for the study's public repository, after its Publish gate and the user's approval.

Pages is built by the study's own workflow, `.github/workflows/pages.yml`, as the companion-site skill describes, and the repository's homepage is set to the Pages address.

Typical usage example:

  tool = GitHubEnablePagesTool(client, requirement, project_directory, 'momentum')
"""

from pathlib import Path

from research_agent.publishing import github_client as github_client_module
from research_agent.publishing import stage_requirement as requirement_module
from research_agent.tools import tool

_WORKFLOW = Path('.github/workflows/pages.yml')


class GitHubEnablePagesTool(tool.Tool):
    """Turns on the study's companion page."""

    name = 'github_enable_pages'
    description = "Turns on GitHub Pages for your study's public repository, built by its .github/workflows/pages.yml, and sets the repository's homepage to the page's address. Only after the user has passed your Publish gate and the repository is public; the user approves this call too. It also starts the first build; tell the user the address, which works once the build finishes."
    arguments_model = tool.NoArguments

    def __init__(
        self,
        client: github_client_module.GitHubClient,
        requirement: requirement_module.StageRequirement,
        project_directory: Path,
        research_analyst_name: str,
    ):
        """Creates the tool.

        Args:
            client (github_client_module.GitHubClient): Runs gh with the user's login.
            requirement (requirement_module.StageRequirement): Holds the call until the Publish gate is passed.
            project_directory (Path): The Research Analyst's project folder.
            research_analyst_name (str): The Research Analyst.
        """
        self._client = client
        self._requirement = requirement
        self._project_directory = project_directory
        self._research_analyst_name = research_analyst_name

    async def approval_details(self, arguments: tool.NoArguments) -> str:
        """Says what will be turned on, or refuses.

        Args:
            arguments (tool.NoArguments): None.

        Returns:
            str: The details for the card.

        Raises:
            tool.ApprovalRefusedError: The gate is not passed, there is no public repository, or the workflow is missing.
        """
        del arguments
        repository = await self._checked()
        return f"Turn on GitHub Pages for {self._client.repository_url(repository)}, built by `{_WORKFLOW}`, at {self._client.pages_url(repository)}, and set it as the repository's homepage."

    async def run(self, arguments: tool.NoArguments) -> tool.ToolResult:
        """Checks again and turns Pages on.

        Args:
            arguments (tool.NoArguments): None.

        Returns:
            tool.ToolResult: The page's address, or why it was not turned on.
        """
        del arguments
        try:
            repository = await self._checked()
            address = await self._client.enable_pages(repository)
            run = await self._client.run_gh(
                [
                    'workflow',
                    'run',
                    _WORKFLOW.name,
                    '--repo',
                    f'{self._client.owner}/{repository}',
                ]
            )
        except tool.ApprovalRefusedError as error:
            return tool.ToolResult.error(str(error))
        except github_client_module.GitHubError as error:
            return tool.ToolResult.error(str(error))
        started = 'The first build was started.'
        if run.exit_status != 0:
            started = f'Starting the first build failed ({run.output.strip()[-300:]}); it starts with the next push that touches the site.'
        return tool.ToolResult.success(
            f'GitHub Pages is on at {address}. {started} Check the address once the build finishes, in a few minutes.'
        )

    async def _checked(self) -> str:
        """Checks the gate, the repository's visibility and the workflow.

        Returns:
            str: The repository's name.

        Raises:
            tool.ApprovalRefusedError: The call cannot go ahead.
        """
        self._requirement.require_past(
            self._research_analyst_name, 'publish', 'turn on GitHub Pages'
        )
        if not (self._project_directory / _WORKFLOW).is_file():
            raise tool.ApprovalRefusedError(
                f'Your study has no {_WORKFLOW}; add it as the companion-site skill describes, commit and push it first.'
            )
        try:
            repository = await self._client.origin_repository(
                self._project_directory
            )
            if repository is None:
                raise tool.ApprovalRefusedError(
                    'Your study has no GitHub repository yet.'
                )
            if await self._client.visibility(repository) != 'public':
                raise tool.ApprovalRefusedError(
                    'Free GitHub Pages needs a public repository; make it public with github_make_public first.'
                )
        except github_client_module.GitHubError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        return repository
