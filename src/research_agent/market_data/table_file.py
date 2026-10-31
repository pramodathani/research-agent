"""Writes a table to the file a Research Analyst named, as Parquet or CSV by the file's ending.

Parquet is the default for a study's market data, as in the Jegadeesh and Titman study, because it keeps column types and is a tenth of the size of CSV; CSV is offered for small tables a person may want to open.

Typical usage example:

  TableFile().write(frame, Path('/.../projects/momentum/data/prices.parquet'))
"""

from pathlib import Path

import pandas as pd

_SUFFIXES = (
    '.parquet',
    '.csv',
)


class TableFileError(ValueError):
    """The file name does not end in a supported table format."""


class TableFile:
    """Saves tables."""

    def check(self, path: Path) -> None:
        """Checks that a path ends in a supported format, before any work is done.

        Args:
            path (Path): The file to be written.

        Raises:
            TableFileError: The path does not end in .parquet or .csv.
        """
        if path.suffix.lower() not in _SUFFIXES:
            raise TableFileError(f'{path.name} must end in .parquet or .csv.')

    def write(self, frame: pd.DataFrame, path: Path) -> None:
        """Writes the table, creating its folder.

        Args:
            frame (pd.DataFrame): The table.
            path (Path): The file; its ending chooses the format.

        Raises:
            TableFileError: The path does not end in .parquet or .csv.
        """
        self.check(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix.lower() == '.parquet':
            frame.to_parquet(path, index=False)
        else:
            frame.to_csv(path, index=False)
