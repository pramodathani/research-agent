"""The github_create_repository tool: creates a private GitHub repository for the study, after the user approves.

The gateway runs gh with the user's login, so the token never enters the sandbox. The repository is private, becomes the study's origin remote, and receives nothing until github_push.

Typical usage example:

  tool = GitHubCreateRepositoryTool(client, project_directory)
"""

from pathlib import Path

import pydantic

from research_agent.publishing import github_client as github_client_module
from research_agent.tools import tool


class GitHubCreateRepositoryArguments(pydantic.BaseModel):
    """The arguments of github_create_repository.

    Attributes:
        name: The repository's name, as the study-template skill describes, such as "Research-Paper-Jegadeesh-Titman-Momentum-India"; the "Research-Paper-" prefix is added when it is missing.
        description: One line saying what the study is; the "Research Paper - " prefix is added when it is missing.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    name: str = pydantic.Field(min_length=1, max_length=100)
    description: str = pydantic.Field(min_length=10, max_length=350)


class GitHubCreateRepositoryTool(tool.Tool):
    """Creates the study's private repository."""

    name = 'github_create_repository'
    description = 'Creates a private repository for your study under the user\'s GitHub account and makes it your project\'s origin remote, without pushing anything. Every study repository\'s name starts with "Research-Paper-" and its description with "Research Paper - "; the tool adds either prefix when it is missing. The user approves every call on an approval card. Use it once per study, when the user wants the study on GitHub; push with github_push afterwards.'
    arguments_model = GitHubCreateRepositoryArguments

    def __init__(
        self,
        client: github_client_module.GitHubClient,
        project_directory: Path,
    ):
        """Creates the tool.

        Args:
            client (github_client_module.GitHubClient): Runs gh with the user's login.
            project_directory (Path): The Research Analyst's project folder.
        """
        self._client = client
        self._project_directory = project_directory

    async def approval_details(
        self, arguments: GitHubCreateRepositoryArguments
    ) -> str:
        """Says what will be created, or refuses when the study already has an origin.

        Args:
            arguments (GitHubCreateRepositoryArguments): The name and description.

        Returns:
            str: The details for the approval card.

        Raises:
            tool.ApprovalRefusedError: The name is invalid, the folder is not a git repository, or it already has an origin.
        """
        name = self._client.study_repository_name(arguments.name)
        description = self._client.study_description(arguments.description)
        try:
            self._client.check_name(name)
            origin = await self._client.origin_repository(
                self._project_directory
            )
        except github_client_module.GitHubError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        if origin is not None:
            raise tool.ApprovalRefusedError(
                f'Your study already has a repository, {self._client.repository_url(origin)}; push to it with github_push.'
            )
        return f'Create the **private** repository {self._client.repository_url(name)}, described as "{description}", and set it as the origin of `{self._project_directory}`. Nothing is pushed yet.'

    async def run(
        self, arguments: GitHubCreateRepositoryArguments
    ) -> tool.ToolResult:
        """Creates the repository.

        Args:
            arguments (GitHubCreateRepositoryArguments): The name and description.

        Returns:
            tool.ToolResult: The repository's address, or why gh refused.
        """
        try:
            address = await self._client.create_repository(
                self._client.study_repository_name(arguments.name),
                self._client.study_description(arguments.description),
                self._project_directory,
            )
        except github_client_module.GitHubError as error:
            return tool.ToolResult.error(str(error))
        return tool.ToolResult.success(
            f'Created the private repository {address} and set it as origin. Push with github_push.'
        )
