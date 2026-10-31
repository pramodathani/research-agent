"""The shared register of gaps in tradingmachine, which every Research Analyst reads and adds to.

Each study finds things tradingmachine and UBI cannot do, and the Jegadeesh and Titman study kept them in its own file. Kept per study, the same gap would be found and worked around again by every Research Analyst. The register is one Markdown table in the workspace's shared folder, started from the study's 22 gaps. Research Analysts read it with read_file and add a row with record_gap; they cannot edit it directly, because it is outside their writable folders, so earlier rows stay as written.

Typical usage example:

  register = GapRegister(layout)
  number = register.add('momentum', 'No total-return indices', 'Price returns used', 'Add NSE TRI series')
"""

import datetime
import threading
import zoneinfo

from research_agent.workspace import workspace_layout

_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')


class GapRegister:
    """Adds rows to the shared gaps table."""

    def __init__(self, layout: workspace_layout.WorkspaceLayout):
        """Creates the register, writing it from its template when it does not exist yet.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where the register lives and where the template comes from.
        """
        self._layout = layout
        self._lock = threading.Lock()
        if not layout.gaps_file.exists():
            layout.gaps_file.parent.mkdir(parents=True, exist_ok=True)
            layout.gaps_file.write_text(
                layout.template_text('tradingmachine_gaps.md'),
                encoding='utf-8',
            )

    def add(
        self,
        research_analyst_name: str,
        gap: str,
        workaround: str,
        possible_fix: str,
    ) -> int:
        """Appends one gap as the next numbered row.

        Args:
            research_analyst_name (str): The Research Analyst that found it.
            gap (str): What was missing.
            workaround (str): How the study got around it.
            possible_fix (str): What a change to tradingmachine might look like.

        Returns:
            int: The new gap's number.
        """
        with self._lock:
            text = self._layout.gaps_file.read_text(encoding='utf-8')
            number = self._last_number(text) + 1
            today = datetime.datetime.now(_INDIA).date().isoformat()
            cells = [
                str(number),
                self._cell(gap),
                f'{research_analyst_name}, {today}',
                self._cell(workaround),
                self._cell(possible_fix),
            ]
            row = '| ' + ' | '.join(cells) + ' |\n'
            if not text.endswith('\n'):
                text = text + '\n'
            self._layout.gaps_file.write_text(text + row, encoding='utf-8')
            return number

    def _last_number(self, text: str) -> int:
        """The highest gap number in the table.

        Args:
            text (str): The register.

        Returns:
            int: The number, or 0 when there are no rows.
        """
        highest = 0
        for line in text.splitlines():
            if not line.startswith('| '):
                continue
            first_cell = line[2:].split(' |', 1)[0].strip()
            if first_cell.isdigit():
                highest = max(highest, int(first_cell))
        return highest

    def _cell(self, text: str) -> str:
        """Makes text safe for one table cell.

        Args:
            text (str): The text.

        Returns:
            str: The text on one line, with any vertical bar replaced, so the table keeps its shape.
        """
        return ' '.join(text.split()).replace('|', '/')
