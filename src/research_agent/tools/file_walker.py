"""Lists the files under a folder that are worth searching and that the Research Analyst may read.

find_files and search_text share it, so both skip the same folders (git's history, virtual environments, caches and installed JavaScript packages) and both keep to the Research Analyst's read rules. The rules are checked for every file, not only the folder searched, because the tools run in the gateway, outside the sandbox that hides secret files: a folder may hold a hidden .env, and a Research Analyst may have made a link to one. Each file is checked where it really is, after following links.

Skipped folders are pruned before the walk enters them, so a study's large .venv costs nothing.

Typical usage example:

  for path in FileWalker(policy).files(project_directory, '**/*.py'):
      ...
"""

import os
from collections.abc import Iterator
from pathlib import Path
from pathlib import PurePosixPath

from research_agent.tools import path_policy as path_policy_module

SKIPPED_FOLDER_NAMES = (
    '.git',
    '.venv',
    'venv',
    'node_modules',
    '__pycache__',
    '.pytest_cache',
    '.ruff_cache',
    '.mypy_cache',
)


class FileWalker:
    """Finds readable files by a glob pattern, skipping noise folders."""

    def __init__(self, policy: path_policy_module.PathPolicy):
        """Creates the walker.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules, checked for every file.
        """
        self._policy = policy

    def files(self, folder: Path, pattern: str) -> Iterator[Path]:
        """The readable files under a folder that match a pattern, in name order.

        Args:
            folder (Path): The folder to search under.
            pattern (str): A glob pattern relative to the folder, such as "**/*.py".

        Yields:
            Path: Each matching file outside the skipped folders that the read rules allow.
        """
        for root, folder_names, file_names in os.walk(folder):
            kept_folders = []
            for name in sorted(folder_names):
                if name not in SKIPPED_FOLDER_NAMES:
                    kept_folders.append(name)
            folder_names[:] = kept_folders
            for name in sorted(file_names):
                path = Path(root) / name
                relative = PurePosixPath(path.relative_to(folder).as_posix())
                if not relative.full_match(pattern):
                    continue
                if self._readable(path):
                    yield path

    def _readable(self, path: Path) -> bool:
        """Says whether the Research Analyst may read a file, wherever it really is.

        Args:
            path (Path): The file as found, possibly a link.

        Returns:
            bool: True when it is a file the read rules allow.
        """
        try:
            resolved = self._policy.readable(str(path))
        except path_policy_module.PathRefusedError:
            return False
        return resolved.is_file()
