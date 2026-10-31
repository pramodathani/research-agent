"""The side panel's Research Analyst card: the Research Analyst's name, state, waiting triggers, exchanges and session.

Typical usage example:

  card = ResearchAnalystCard()
  card.show(research_analyst_summary)
"""

from typing import Any

from textual.content import Content

from research_agent.terminal.widgets import side_card


class ResearchAnalystCard(side_card.SideCard):
    """The Research Analyst card."""

    def __init__(self, collapsed: bool = False):
        """Creates the card.

        Args:
            collapsed (bool): Whether it starts folded.
        """
        super().__init__(
            'research_analyst', 'Research Analyst', collapsed=collapsed
        )

    def show(self, research_analyst: dict[str, Any] | None) -> None:
        """Shows the Research Analyst's state.

        Args:
            research_analyst (dict[str, Any] | None): The Research Analyst summary, or None while loading.
        """
        if research_analyst is None:
            self.show_body(self.note('Loading…'))
            return
        state = str(research_analyst.get('state', ''))
        if research_analyst.get('paused'):
            state += ', paused'
        state_value = Content(state)
        if research_analyst.get('state') != 'idle':
            state_value = Content.from_markup(
                '[$warning]$state[/]', state=state
            )
        self.show_body(
            self.rows(
                [
                    (
                        'Name',
                        research_analyst.get('name', ''),
                    ),
                    (
                        'State',
                        state_value,
                    ),
                    (
                        'Waiting triggers',
                        str(research_analyst.get('queued', 0)),
                    ),
                    (
                        'Exchanges',
                        str(research_analyst.get('exchanges', 0)),
                    ),
                    (
                        'Session',
                        str(research_analyst.get('session_id') or '—'),
                    ),
                ]
            )
        )
