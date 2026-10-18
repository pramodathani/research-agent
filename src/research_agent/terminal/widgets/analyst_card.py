"""The side panel's Analyst card: the analyst's name, state, waiting triggers, exchanges and session.

Typical usage example:

  card = AnalystCard()
  card.show(analyst_summary)
"""

from typing import Any

from textual.content import Content

from research_agent.terminal.widgets import side_card


class AnalystCard(side_card.SideCard):
    """The Analyst card."""

    def __init__(self, collapsed: bool = False):
        """Creates the card.

        Args:
            collapsed (bool): Whether it starts folded.
        """
        super().__init__('analyst', 'Analyst', collapsed=collapsed)

    def show(self, analyst: dict[str, Any] | None) -> None:
        """Shows the analyst's state.

        Args:
            analyst (dict[str, Any] | None): The analyst summary, or None while loading.
        """
        if analyst is None:
            self.show_body(self.note('Loading…'))
            return
        state = str(analyst.get('state', ''))
        if analyst.get('paused'):
            state += ', paused'
        state_value = Content(state)
        if analyst.get('state') != 'idle':
            state_value = Content.from_markup(
                '[$warning]$state[/]', state=state
            )
        self.show_body(
            self.rows(
                [
                    (
                        'Name',
                        analyst.get('name', ''),
                    ),
                    (
                        'State',
                        state_value,
                    ),
                    (
                        'Waiting triggers',
                        str(analyst.get('queued', 0)),
                    ),
                    (
                        'Exchanges',
                        str(analyst.get('exchanges', 0)),
                    ),
                    (
                        'Session',
                        str(analyst.get('session_id') or '—'),
                    ),
                ]
            )
        )
