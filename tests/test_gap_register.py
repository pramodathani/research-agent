"""Tests for the shared register of gaps in tradingmachine and the record_gap tool."""

import asyncio
import threading
from pathlib import Path

from research_agent.tools import record_gap_tool
from research_agent.workspace import gap_register
from research_agent.workspace import workspace_layout


class TestGapRegister:
    """The register starts from the study's gaps and numbers each new one."""

    def test_new_gap_follows_the_study_gaps(self, tmp_path: Path) -> None:
        """A new workspace's register holds the study's 22 gaps, and a gap recorded through the tool becomes number 23 with its Research Analyst.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path / 'workspace')
        register = gap_register.GapRegister(layout)
        tool = record_gap_tool.RecordGapTool(register, 'momentum')

        result = asyncio.run(
            tool.run(
                record_gap_tool.RecordGapArguments(
                    gap='No total-return index for NIFTY 500 | e.g. TRI',
                    workaround='Price index plus a twelfth of the yield',
                    possible_fix='Add NSE total-return series',
                )
            )
        )
        lines = layout.gaps_file.read_text(encoding='utf-8').splitlines()

        assert '| 22 | No funds or margin check before buying' in '\n'.join(
            lines
        )
        assert result.text.startswith('Recorded gap 23')
        assert lines[-1].startswith(
            '| 23 | No total-return index for NIFTY 500 / e.g. TRI | momentum, '
        )
        assert lines[-1].count('|') == 6

    def test_simultaneous_gaps_get_their_own_numbers(
        self, tmp_path: Path
    ) -> None:
        """Gaps added at the same moment from many threads get distinct numbers.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path / 'workspace')
        register = gap_register.GapRegister(layout)
        numbers = []

        def add(index: int) -> None:
            """Adds one gap.

            Args:
                index (int): Which thread this is, named in the gap.
            """
            numbers.append(
                register.add(
                    f'Research Analyst-{index}',
                    f'Gap from thread {index}',
                    'none',
                    'none',
                )
            )

        threads = [
            threading.Thread(target=add, args=(index,)) for index in range(8)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert sorted(numbers) == list(range(23, 31))
