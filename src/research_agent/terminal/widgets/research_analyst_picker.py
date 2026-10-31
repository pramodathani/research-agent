"""A dialog listing the Research Analysts, for switching the chat to another one.

It returns the chosen Research Analyst's name, or None when the user presses Escape.

Typical usage example:

  app.push_screen(ResearchAnalystPicker(research_analysts, 'general'), on_chosen)
"""

from typing import Any, ClassVar

from textual import binding
from textual import containers
from textual import screen
from textual import widgets
from textual.content import Content
from textual.widgets import option_list


class ResearchAnalystPicker(screen.ModalScreen[str | None]):
    """The Research Analyst list."""

    BINDINGS: ClassVar[list[binding.BindingType]] = [
        binding.Binding('escape', 'cancel', 'Close'),
    ]

    def __init__(self, research_analysts: list[dict[str, Any]], current: str):
        """Creates the dialog.

        Args:
            research_analysts (list[dict[str, Any]]): The Research Analyst summaries from GET /api/research-analysts.
            current (str): The Research Analyst the chat shows now.
        """
        super().__init__(classes='picker-screen')
        self._research_analysts = research_analysts
        self._current = current

    def compose(self):
        """Builds the dialog.

        Yields:
            Widget: The title and the list.
        """
        with containers.Vertical(classes='picker'):
            yield widgets.Static(
                '[b]Switch Research Analyst[/b]', classes='picker-title'
            )
            options = []
            for research_analyst in self._research_analysts:
                options.append(
                    option_list.Option(self._label(research_analyst))
                )
            yield widgets.OptionList(*options, id='research-analyst-options')
            yield widgets.Static(
                '[dim]↑↓ to move · enter to choose · esc to close[/dim]',
                classes='picker-hint',
            )

    def on_mount(self) -> None:
        """Highlights the current Research Analyst."""
        options = self.query_one(
            '#research-analyst-options', widgets.OptionList
        )
        for index, research_analyst in enumerate(self._research_analysts):
            if research_analyst['name'] == self._current:
                options.highlighted = index
        options.focus()

    def on_option_list_option_selected(
        self, event: widgets.OptionList.OptionSelected
    ) -> None:
        """Returns the chosen Research Analyst.

        Args:
            event (widgets.OptionList.OptionSelected): The choice.
        """
        self.dismiss(self._research_analysts[event.option_index]['name'])

    def action_cancel(self) -> None:
        """Closes the dialog without a choice."""
        self.dismiss(None)

    def _label(self, research_analyst: dict[str, Any]) -> Content:
        """One Research Analyst's line.

        Args:
            research_analyst (dict[str, Any]): The Research Analyst summary.

        Returns:
            Content: The name, a tick for the current Research Analyst, its state and waiting triggers.
        """
        state = str(research_analyst.get('state', ''))
        if research_analyst.get('paused'):
            state += ', paused'
        if research_analyst.get('queued'):
            state += f', {research_analyst["queued"]} waiting'
        tick = ' '
        if research_analyst['name'] == self._current:
            tick = '✓'
        return Content.from_markup(
            '$tick [b]$name[/b]  [dim]$state[/dim]',
            tick=tick,
            name=research_analyst['name'],
            state=state,
        )
