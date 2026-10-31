"""The record of every real test order the Research Analysts placed, which keeps the daily limit.

Each real order is one line of workspace/shared/test_orders.jsonl, written after UBI answered. The limit counts every Research Analyst's orders together, because they share one account.

Typical usage example:

  ledger = TestOrderLedger(layout)
  spent_today = ledger.value_today()
"""

import datetime
import json
import threading
import zoneinfo
from pathlib import Path
from typing import Any

from research_agent.workspace import workspace_layout

_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')
LEDGER_FILE_NAME = 'test_orders.jsonl'


class TestOrderLedger:
    """The real test orders placed so far."""

    def __init__(self, layout: workspace_layout.WorkspaceLayout):
        """Describes the ledger without touching the disk.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where the shared folder is.
        """
        self.path: Path = layout.shared_directory / LEDGER_FILE_NAME
        self._lock = threading.Lock()

    def value_today(self, now: datetime.datetime | None = None) -> float:
        """Adds up the value of today's real test orders, India time.

        Args:
            now (datetime.datetime | None): The current time, or None for now.

        Returns:
            float: The total in rupees.
        """
        if now is None:
            now = datetime.datetime.now(_INDIA)
        today = now.astimezone(_INDIA).date().isoformat()
        total = 0.0
        for entry in self.entries():
            if str(entry.get('at', ''))[:10] == today:
                total += float(entry.get('value', 0.0))
        return total

    def entries(self) -> list[dict[str, Any]]:
        """Every recorded order, oldest first.

        Returns:
            list[dict[str, Any]]: The entries.
        """
        if not self.path.is_file():
            return []
        entries = []
        for line in self.path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                entries.append(json.loads(line))
        return entries

    def record(self, entry: dict[str, Any]) -> None:
        """Appends one order, stamped with the India time.

        Args:
            entry (dict[str, Any]): The order and UBI's answer.
        """
        stamped = {
            'at': datetime.datetime.now(_INDIA).isoformat(timespec='seconds'),
            **entry,
        }
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open('a', encoding='utf-8') as file:
                file.write(json.dumps(stamped, default=str) + '\n')
