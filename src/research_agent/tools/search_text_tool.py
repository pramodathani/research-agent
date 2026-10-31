"""The search_text tool: finds lines matching a regular expression in text files, by default in the Research Analyst's project folder.

ripgrep is not installed on this machine outside Claude Code, so the search is done in Python. Files larger than a megabyte and files that look binary are skipped.

Typical usage example:

  tool = SearchTextTool(policy)
"""

import asyncio
import re
from pathlib import Path

import pydantic

from research_agent.tools import file_walker
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

_MOST_MATCHES = 100
_LARGEST_FILE_BYTES = 1_000_000
_LONGEST_LINE = 200


class SearchTextArguments(pydantic.BaseModel):
    """The arguments of search_text.

    Attributes:
        pattern: A Python regular expression, such as "def run_study" or "TODO|FIXME".
        folder: The folder to search; empty for your project folder.
        file_pattern: A glob pattern choosing which files to search, such as "**/*.py".
        ignore_case: Whether upper and lower case match each other.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    pattern: str = pydantic.Field(min_length=1)
    folder: str = ''
    file_pattern: str = '**/*'
    ignore_case: bool = False


class SearchTextTool(tool.Tool):
    """Searches file contents."""

    name = 'search_text'
    description = 'Finds lines that match a regular expression in the text files of your project folder, or of another folder you may read, and lists them as path:line: text. file_pattern narrows the files, such as "**/*.py". Folders such as .git and .venv, files over a megabyte and binary files are skipped. At most 100 matches are listed.'
    arguments_model = SearchTextArguments

    def __init__(self, policy: path_policy_module.PathPolicy):
        """Creates the tool.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's file rules, which also name its project folder.
        """
        self._policy = policy
        self._walker = file_walker.FileWalker(policy)

    async def run(self, arguments: SearchTextArguments) -> tool.ToolResult:
        """Searches the files.

        Args:
            arguments (SearchTextArguments): The pattern, folder and file pattern.

        Returns:
            tool.ToolResult: One match per line, or why there are none.
        """
        flags = re.IGNORECASE if arguments.ignore_case else 0
        try:
            expression = re.compile(arguments.pattern, flags)
        except re.error as error:
            return tool.ToolResult.error(
                f'{arguments.pattern!r} is not a valid regular expression: {error}'
            )
        try:
            folder = self._folder(arguments.folder)
        except path_policy_module.PathRefusedError as error:
            return tool.ToolResult.error(str(error))
        if not folder.is_dir():
            return tool.ToolResult.error(f'{folder} is not a folder.')
        matches = await asyncio.to_thread(
            self._search, folder, arguments.file_pattern, expression
        )
        if not matches:
            return tool.ToolResult.success(
                f'No lines under {folder} match {arguments.pattern!r}.'
            )
        lines = [f'Under {folder}:', *matches[:_MOST_MATCHES]]
        if len(matches) > _MOST_MATCHES:
            lines.append(
                '... more matches were found; narrow the pattern or file_pattern.'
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

    def _search(
        self,
        folder: Path,
        file_pattern: str,
        expression: re.Pattern,
    ) -> list[str]:
        """Searches every chosen text file, stopping one match past the most shown.

        Args:
            folder (Path): The folder.
            file_pattern (str): The glob pattern choosing files.
            expression (re.Pattern): The compiled expression.

        Returns:
            list[str]: The matches as "path:line: text".
        """
        matches = []
        for path in self._walker.files(folder, file_pattern):
            if path.stat().st_size > _LARGEST_FILE_BYTES:
                continue
            content = path.read_bytes()
            if b'\0' in content[:1024]:
                continue
            text = content.decode('utf-8', errors='replace')
            relative = path.relative_to(folder).as_posix()
            for number, line in enumerate(text.splitlines(), start=1):
                if expression.search(line):
                    matches.append(
                        f'{relative}:{number}: {line.strip()[:_LONGEST_LINE]}'
                    )
                    if len(matches) > _MOST_MATCHES:
                        return matches
        return matches
