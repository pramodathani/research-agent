"""A dialog listing the analysts, for switching the chat to another one.

It returns the chosen analyst's name, or None when the user presses Escape.

Typical usage example:

  app.push_screen(AnalystPicker(analysts, 'general'), on_chosen)
"""

from typing import Any, ClassVar

from textual import binding
from textual import containers
from textual import screen
from textual import widgets
from textual.content import Content
from textual.widgets import option_list


class AnalystPicker(screen.ModalScreen[str | None]):
    """The analyst list."""

    BINDINGS: ClassVar[list[binding.BindingType]] = [
        binding.Binding('escape', 'cancel', 'Close'),
    ]

    def __init__(self, analysts: list[dict[str, Any]], current: str):
        """Creates the dialog.

        Args:
            analysts (list[dict[str, Any]]): The analyst summaries from GET /api/analysts.
            current (str): The analyst the chat shows now.
        """
        super().__init__(classes='picker-screen')
        self._analysts = analysts
        self._current = current

    def compose(self):
        """Builds the dialog.

        Yields:
            Widget: The title and the list.
        """
        with containers.Vertical(classes='picker'):
            yield widgets.Static(
                '[b]Switch analyst[/b]', classes='picker-title'
            )
            options = []
            for analyst in self._analysts:
                options.append(option_list.Option(self._label(analyst)))
            yield widgets.OptionList(*options, id='analyst-options')
            yield widgets.Static(
                '[dim]↑↓ to move · enter to choose · esc to close[/dim]',
                classes='picker-hint',
            )

    def on_mount(self) -> None:
        """Highlights the current analyst."""
        options = self.query_one('#analyst-options', widgets.OptionList)
        for index, analyst in enumerate(self._analysts):
            if analyst['name'] == self._current:
                options.highlighted = index
        options.focus()

    def on_option_list_option_selected(
        self, event: widgets.OptionList.OptionSelected
    ) -> None:
        """Returns the chosen analyst.

        Args:
            event (widgets.OptionList.OptionSelected): The choice.
        """
        self.dismiss(self._analysts[event.option_index]['name'])

    def action_cancel(self) -> None:
        """Closes the dialog without a choice."""
        self.dismiss(None)

    def _label(self, analyst: dict[str, Any]) -> Content:
        """One analyst's line.

        Args:
            analyst (dict[str, Any]): The analyst summary.

        Returns:
            Content: The name, a tick for the current analyst, its state and waiting triggers.
        """
        state = str(analyst.get('state', ''))
        if analyst.get('paused'):
            state += ', paused'
        if analyst.get('queued'):
            state += f', {analyst["queued"]} waiting'
        tick = ' '
        if analyst['name'] == self._current:
            tick = '✓'
        return Content.from_markup(
            '$tick [b]$name[/b]  [dim]$state[/dim]',
            tick=tick,
            name=analyst['name'],
            state=state,
        )
