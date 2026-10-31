"""Decides which files a Research Analyst's file tools may read and write.

A relative path is taken from the Research Analyst's own folder, so "Memory.md" and "notes/today.md" mean the Research Analyst's files. Every path is resolved to where it really is before it is checked, so neither "../" nor a link can lead outside the allowed places.

- Reading is allowed anywhere except the hidden secret files and folders that the bash sandbox also hides.
- Writing is allowed only in the Research Analyst's memory, notes and scratch folders, its Memory.md, and its project folder, where its study lives. The user's files can only be changed through propose_file_change.

Typical usage example:

  policy = PathPolicy(research_analyst_directory, hidden_paths)
  path = policy.readable('Memory.md')
"""

from collections.abc import Sequence
from pathlib import Path

_WRITABLE_FOLDER_NAMES = (
    'memory',
    'notes',
    'scratch',
)
_WRITABLE_FILE_NAMES = ('Memory.md',)


class PathRefusedError(ValueError):
    """A file tool asked for a path it may not use."""


class PathPolicy:
    """The read and write rules for one Research Analyst's file tools.

    Attributes:
        research_analyst_directory: The Research Analyst's own folder, where relative paths start.
        project_directory: The Research Analyst's project folder, where it may also write, or None.
    """

    def __init__(
        self,
        research_analyst_directory: Path,
        hidden_paths: Sequence[Path],
        project_directory: Path | None = None,
    ):
        """Creates the policy.

        Args:
            research_analyst_directory (Path): The Research Analyst's own folder.
            hidden_paths (Sequence[Path]): Resolved secret files and folders that may not be read.
            project_directory (Path | None): The Research Analyst's project folder, or None.
        """
        self.research_analyst_directory = research_analyst_directory.resolve()
        self.project_directory = None
        if project_directory is not None:
            self.project_directory = project_directory.resolve()
        self._hidden_paths = [Path(path).resolve() for path in hidden_paths]

    def readable(self, requested: str) -> Path:
        """Resolves a path the Research Analyst wants to read.

        Args:
            requested (str): The path as the model wrote it.

        Returns:
            Path: The resolved path.

        Raises:
            PathRefusedError: The path is, or is inside, a hidden secret.
        """
        path = self._resolve(requested)
        for hidden in self._hidden_paths:
            if path == hidden or path.is_relative_to(hidden):
                raise PathRefusedError(
                    f'{requested} holds secrets and cannot be read.'
                )
        return path

    def writable(self, requested: str) -> Path:
        """Resolves a path the Research Analyst wants to write.

        Args:
            requested (str): The path as the model wrote it.

        Returns:
            Path: The resolved path.

        Raises:
            PathRefusedError: The path is outside the Research Analyst's own writable places.
        """
        path = self._resolve(requested)
        for file_name in _WRITABLE_FILE_NAMES:
            if path == self.research_analyst_directory / file_name:
                return path
        for folder_name in _WRITABLE_FOLDER_NAMES:
            folder = self.research_analyst_directory / folder_name
            if path != folder and path.is_relative_to(folder):
                return path
        if (
            self.project_directory is not None
            and path != self.project_directory
            and path.is_relative_to(self.project_directory)
        ):
            return path
        raise PathRefusedError(
            f"{requested} cannot be written. You may write only inside your project folder, inside memory/, notes/ and scratch/ of your Research Analyst folder, and your Memory.md. Propose changes to the user's files with propose_file_change."
        )

    def _resolve(self, requested: str) -> Path:
        """Turns the model's path into a real, absolute one.

        Args:
            requested (str): The path as the model wrote it.

        Returns:
            Path: The absolute path with every link and ".." resolved.
        """
        path = Path(requested).expanduser()
        if not path.is_absolute():
            path = self.research_analyst_directory / path
        return path.resolve()
