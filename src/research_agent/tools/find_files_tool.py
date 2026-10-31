"""The find_files tool: lists files by a glob pattern, by default in the Research Analyst's project folder.

Typical usage example:

  tool = FindFilesTool(policy)
"""

import asyncio
from pathlib import Path

import pydantic

from research_agent.tools import file_walker
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

_MOST_FILES = 200


class FindFilesArguments(pydantic.BaseModel):
    """The arguments of find_files.

    Attributes:
        pattern: A glob pattern, such as "**/*.py" or "results/*.csv".
        folder: The folder to look in; empty for your project folder.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    pattern: str = pydantic.Field(min_length=1)
    folder: str = ''


class FindFilesTool(tool.Tool):
    """Finds files by name."""

    name = 'find_files'
    description = 'Lists files whose paths match a glob pattern, such as "**/*.py" or "results/**/*.csv", in your project folder unless you name another folder you may read. Folders such as .git, .venv, node_modules and caches are skipped. At most 200 paths are listed, relative to the folder.'
    arguments_model = FindFilesArguments

    def __init__(self, policy: path_policy_module.PathPolicy):
        """Creates the tool.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's file rules, which also name its project folder.
        """
        self._policy = policy
        self._walker = file_walker.FileWalker(policy)

    async def run(self, arguments: FindFilesArguments) -> tool.ToolResult:
        """Lists the matching files.

        Args:
            arguments (FindFilesArguments): The pattern and folder.

        Returns:
            tool.ToolResult: One path per line, or why there are none.
        """
        try:
            folder = self._folder(arguments.folder)
        except path_policy_module.PathRefusedError as error:
            return tool.ToolResult.error(str(error))
        if not folder.is_dir():
            return tool.ToolResult.error(f'{folder} is not a folder.')
        paths = await asyncio.to_thread(
            self._matches, folder, arguments.pattern
        )
        if not paths:
            return tool.ToolResult.success(
                f'No files under {folder} match {arguments.pattern}.'
            )
        lines = [f'Under {folder}:']
        for path in paths[:_MOST_FILES]:
            lines.append(path.relative_to(folder).as_posix())
        if len(paths) > _MOST_FILES:
            lines.append(
                f'... and {len(paths) - _MOST_FILES} more; narrow the pattern.'
            )
        return tool.ToolResult.success('\n'.join(lines))

    def _folder(self, requested: str) -> Path:
        """The folder to search: the one asked for, or the project folder.

        Args:
            requested (str): The folder as the model wrote it, or an empty string.

        Returns:
            Path: The resolved folder.

        Raises:
            PathRefusedError: The folder may not be read, or there is no project folder and none was named.
        """
        if requested:
            return self._policy.readable(requested)
        if self._policy.project_directory is None:
            raise path_policy_module.PathRefusedError(
                'You have no project folder; name the folder to search.'
            )
        return self._policy.project_directory

    def _matches(self, folder: Path, pattern: str) -> list[Path]:
        """Collects every matching file.

        Args:
            folder (Path): The folder.
            pattern (str): The glob pattern.

        Returns:
            list[Path]: The files.
        """
        return list(self._walker.files(folder, pattern))
