"""The github_push tool: pushes one commit of the study to its GitHub repository, after the user approves.

The approval card shows every commit and file the push sends, after a secret scan of every line those commits add; a push with a finding is refused before the user is asked. The Research Analyst names the exact commit to push, and the gateway pushes that commit, so commits made after the card was shown are not sent with it.

Typical usage example:

  tool = GitHubPushTool(client, preview, project_directory)
"""

import re
from pathlib import Path

import pydantic

from research_agent.publishing import github_client as github_client_module
from research_agent.publishing import push_preview as push_preview_module
from research_agent.tools import tool

_COMMIT_PATTERN = re.compile(r'^[0-9a-f]{7,40}$')


class GitHubPushArguments(pydantic.BaseModel):
    """The arguments of github_push.

    Attributes:
        branch: The branch to push, usually "main".
        commit: The commit that branch should point to on GitHub, as `git rev-parse <branch>` prints it; it must be the branch's tip.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    branch: str = pydantic.Field(default='main', min_length=1, max_length=100)
    commit: str = pydantic.Field(min_length=7, max_length=40)


class GitHubPushTool(tool.Tool):
    """Pushes the study to GitHub."""

    name = 'github_push'
    description = 'Pushes a branch of your study to its GitHub repository, made with github_create_repository. Give the branch and its tip commit from `git rev-parse main`. The user approves every push on a card that lists the commits and files, after a secret scan of every added line; a push with a secret, a .env or a key file is refused, and you must then remove it from the history before trying again. Commit first; the push sends exactly the commit you name.'
    arguments_model = GitHubPushArguments

    def __init__(
        self,
        client: github_client_module.GitHubClient,
        preview: push_preview_module.PushPreview,
        project_directory: Path,
    ):
        """Creates the tool.

        Args:
            client (github_client_module.GitHubClient): Runs git with the user's login.
            preview (push_preview_module.PushPreview): Works out and scans what a push sends.
            project_directory (Path): The Research Analyst's project folder.
        """
        self._client = client
        self._preview = preview
        self._project_directory = project_directory

    async def approval_details(self, arguments: GitHubPushArguments) -> str:
        """Lists what the push sends, or refuses it.

        Args:
            arguments (GitHubPushArguments): The branch and commit.

        Returns:
            str: The commits, files and scan result for the card.

        Raises:
            tool.ApprovalRefusedError: The commit is not the branch's tip, there is nothing to push, or the scan found a secret.
        """
        summary = await self._checked_summary(arguments)
        visibility = await self._visibility(summary.repository)
        return summary.markdown(
            self._client.repository_url(summary.repository), visibility
        )

    async def run(self, arguments: GitHubPushArguments) -> tool.ToolResult:
        """Checks again and pushes exactly the named commit.

        Args:
            arguments (GitHubPushArguments): The branch and commit.

        Returns:
            tool.ToolResult: git's report, or why the push was refused.
        """
        try:
            summary = await self._checked_summary(arguments)
            report = await self._client.push_commit(
                self._project_directory, arguments.commit, arguments.branch
            )
        except tool.ApprovalRefusedError as error:
            return tool.ToolResult.error(str(error))
        except github_client_module.GitHubError as error:
            return tool.ToolResult.error(str(error))
        return tool.ToolResult.success(
            f'Pushed {len(summary.commits)} commits of {arguments.branch} to {self._client.repository_url(summary.repository)}.\n{report}'
        )

    async def _checked_summary(
        self, arguments: GitHubPushArguments
    ) -> push_preview_module.PushSummary:
        """Builds the push's summary and checks it may go ahead.

        Args:
            arguments (GitHubPushArguments): The branch and commit.

        Returns:
            push_preview_module.PushSummary: The summary.

        Raises:
            tool.ApprovalRefusedError: The push cannot go ahead.
        """
        if not _COMMIT_PATTERN.fullmatch(arguments.commit):
            raise tool.ApprovalRefusedError(
                f'{arguments.commit!r} is not a commit hash'
            )
        tip = await self._client.run_git(
            self._project_directory, ['rev-parse', arguments.branch]
        )
        if tip.exit_status != 0 or not tip.output.strip().startswith(
            arguments.commit
        ):
            raise tool.ApprovalRefusedError(
                f'{arguments.commit} is not the tip of {arguments.branch}, which is {tip.output.strip()[:12]}; commit your work and give the new tip.'
            )
        try:
            summary = await self._preview.build(
                self._project_directory, arguments.branch
            )
        except github_client_module.GitHubError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        if summary.findings:
            listed = '\n'.join(f'- {finding}' for finding in summary.findings)
            raise tool.ApprovalRefusedError(
                f'The push was refused, because the secret scan found:\n{listed}\nRemove these from every commit being pushed, rewriting the history if a secret was committed, then try again.'
            )
        return summary

    async def _visibility(self, repository: str) -> str:
        """Reads the repository's visibility for the card.

        Args:
            repository (str): The repository's name.

        Returns:
            str: "public", "private", or "visibility unknown".
        """
        try:
            return await self._client.visibility(repository)
        except github_client_module.GitHubError:
            return 'visibility unknown'
