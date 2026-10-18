"""Lists the files under a folder that are worth searching, leaving out tools' noise.

find_files and search_text share it, so both skip the same folders: git's history, virtual environments, caches and installed JavaScript packages, which hold thousands of files no analyst means to search.

Typical usage example:

  for path in FileWalker().files(project_directory, '**/*.py'):
      ...
"""

from collections.abc import Iterator
from pathlib import Path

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
    """Finds files by a glob pattern, skipping noise folders."""

    def files(self, folder: Path, pattern: str) -> Iterator[Path]:
        """The files under a folder that match a pattern, in name order.

        Args:
            folder (Path): The folder to search under.
            pattern (str): A glob pattern relative to the folder, such as "**/*.py".

        Yields:
            Path: Each matching file outside the skipped folders.
        """
        for path in sorted(folder.glob(pattern)):
            if not path.is_file():
                continue
            relative_parts = path.relative_to(folder).parts
            skipped = False
            for part in relative_parts[:-1]:
                if part in SKIPPED_FOLDER_NAMES:
                    skipped = True
            if not skipped:
                yield path
