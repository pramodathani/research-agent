"""The github_make_public tool: makes the study's repository public, after its Publish gate and the user's approval.

Making a repository public publishes every commit it holds, so the whole history on GitHub is scanned for secrets first, and a finding refuses the call before the user is asked.

Typical usage example:

  tool = GitHubMakePublicTool(client, scanner, requirement, project_directory, 'momentum')
"""

from pathlib import Path

import pydantic

from research_agent.publishing import github_client as github_client_module
from research_agent.publishing import secret_scanner as secret_scanner_module
from research_agent.publishing import stage_requirement as requirement_module
from research_agent.tools import tool


class GitHubMakePublicArguments(pydantic.BaseModel):
    """The arguments of github_make_public.

    Attributes:
        branch: The branch on GitHub whose whole history is scanned first, usually "main".
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    branch: str = pydantic.Field(default='main', min_length=1, max_length=100)


class GitHubMakePublicTool(tool.Tool):
    """Makes the study's repository public."""

    name = 'github_make_public'
    description = "Makes your study's GitHub repository public. Only after the user has passed your Publish gate, and the user approves this call too. The whole history on GitHub is scanned for secrets first; any finding refuses the call. Push the final version with github_push before this."
    arguments_model = GitHubMakePublicArguments

    def __init__(
        self,
        client: github_client_module.GitHubClient,
        scanner: secret_scanner_module.SecretScanner,
        requirement: requirement_module.StageRequirement,
        project_directory: Path,
        research_analyst_name: str,
    ):
        """Creates the tool.

        Args:
            client (github_client_module.GitHubClient): Runs gh and git with the user's login.
            scanner (secret_scanner_module.SecretScanner): Looks for secrets.
            requirement (requirement_module.StageRequirement): Holds the call until the Publish gate is passed.
            project_directory (Path): The Research Analyst's project folder.
            research_analyst_name (str): The Research Analyst.
        """
        self._client = client
        self._scanner = scanner
        self._requirement = requirement
        self._project_directory = project_directory
        self._research_analyst_name = research_analyst_name

    async def approval_details(
        self, arguments: GitHubMakePublicArguments
    ) -> str:
        """Says what becomes public, or refuses.

        Args:
            arguments (GitHubMakePublicArguments): The branch to scan.

        Returns:
            str: The details for the card.

        Raises:
            tool.ApprovalRefusedError: The gate is not passed, there is no repository, it is public already, or the scan found a secret.
        """
        repository, commit_count = await self._checked(arguments)
        return f'Make {self._client.repository_url(repository)} **public**. Everyone will be able to read all {commit_count} commits of `{arguments.branch}` and every other branch on GitHub. The secret scan of the whole history of `origin/{arguments.branch}` found nothing.'

    async def run(
        self, arguments: GitHubMakePublicArguments
    ) -> tool.ToolResult:
        """Checks again and makes the repository public.

        Args:
            arguments (GitHubMakePublicArguments): The branch to scan.

        Returns:
            tool.ToolResult: The repository's address, or why it stayed private.
        """
        try:
            repository, commit_count = await self._checked(arguments)
            await self._client.make_public(repository)
        except tool.ApprovalRefusedError as error:
            return tool.ToolResult.error(str(error))
        except github_client_module.GitHubError as error:
            return tool.ToolResult.error(str(error))
        del commit_count
        return tool.ToolResult.success(
            f"{self._client.repository_url(repository)} is now public. Publish its companion page on the user's website with publish_site."
        )

    async def _checked(
        self, arguments: GitHubMakePublicArguments
    ) -> tuple[str, int]:
        """Checks the gate, the repository and the history.

        Args:
            arguments (GitHubMakePublicArguments): The branch to scan.

        Returns:
            tuple[str, int]: The repository's name and how many commits the branch has on GitHub.

        Raises:
            tool.ApprovalRefusedError: The call cannot go ahead.
        """
        self._requirement.require_past(
            self._research_analyst_name,
            'publish',
            'make your repository public',
        )
        try:
            repository = await self._client.origin_repository(
                self._project_directory
            )
            if repository is None:
                raise tool.ApprovalRefusedError(
                    'Your study has no GitHub repository yet; create it with github_create_repository and push with github_push.'
                )
            if await self._client.visibility(repository) == 'public':
                raise tool.ApprovalRefusedError(
                    f'{self._client.repository_url(repository)} is public already.'
                )
        except github_client_module.GitHubError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        await self._client.run_git(self._project_directory, ['fetch', 'origin'])
        remote_branch = f'origin/{arguments.branch}'
        history = await self._client.run_git(
            self._project_directory,
            ['log', '-p', '--format=commit %h', '--unified=0', remote_branch],
        )
        if history.exit_status != 0:
            raise tool.ApprovalRefusedError(
                f'GitHub has no branch {arguments.branch}; push it with github_push first.'
            )
        added_lines = []
        for line in history.output.splitlines():
            if line.startswith('+') and not line.startswith('+++'):
                added_lines.append(line[1:])
        names = await self._client.run_git(
            self._project_directory,
            ['log', '--format=', '--name-only', remote_branch],
        )
        findings = self._scanner.scan_text(
            '\n'.join(added_lines), f'the history of {remote_branch}'
        )
        findings.extend(
            self._scanner.scan_file_names(sorted(set(names.output.split())))
        )
        if findings:
            listed = '\n'.join(f'- {finding}' for finding in findings)
            raise tool.ApprovalRefusedError(
                f"The repository stays private, because the secret scan of its history found:\n{listed}\nRewrite the history to remove them and force the corrected history only with the user's explicit agreement."
            )
        count = await self._client.run_git(
            self._project_directory, ['rev-list', '--count', remote_branch]
        )
        return repository, int(count.output.strip() or '0')
