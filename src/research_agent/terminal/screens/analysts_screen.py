"""The Analysts page: every analyst's state and models, with pause, resume and a way into its chat.

It copies the web page's AnalystsPage.tsx. Enter on an analyst opens its chat.

Typical usage example:

  app.push_screen(AnalystsScreen('general'))
"""

from typing import Any, ClassVar

from textual import binding
from textual import widgets
from textual import work

from research_agent.terminal import gateway_client
from research_agent.terminal.screens import page_screen


class AnalystsScreen(page_screen.PageScreen):
    """The Analysts page."""

    TITLE_TEXT = 'Analysts'
    REFRESH_SECONDS = 5.0

    BINDINGS: ClassVar[list[binding.BindingType]] = [
        binding.Binding('p', 'pause_or_resume', 'Pause or resume'),
    ]

    def __init__(self, analyst_name: str):
        """Creates the page.

        Args:
            analyst_name (str): The analyst the chat shows.
        """
        super().__init__(analyst_name)
        self._analysts: list[dict[str, Any]] = []

    def compose_page(self):
        """Builds the analysts table.

        Yields:
            Widget: The table.
        """
        yield widgets.DataTable(id='analysts', cursor_type='row')

    def on_mount(self) -> None:
        """Sets up the table's columns, then reads the data."""
        self.table('analysts').add_columns(
            'Analyst',
            'State',
            'Waiting',
            'Model order',
            'Session',
        )
        super().on_mount()

    @work(exclusive=True, group='page')
    async def refresh_page(self) -> None:
        """Reads the analysts."""
        try:
            document = await self.app.gateway.analysts()
        except gateway_client.GatewayError as error:
            self.problem(error.message)
            return
        self._analysts = document.get('analysts', [])
        table = self.table('analysts')
        cursor = table.cursor_row
        table.clear()
        for analyst in self._analysts:
            name = analyst.get('name', '')
            state = str(analyst.get('state', ''))
            if analyst.get('paused'):
                state += ', paused'
            first_models = []
            for line in (analyst.get('models') or [])[:2]:
                first_models.append(str(line))
            table.add_row(
                name,
                state,
                str(analyst.get('queued', 0)),
                '; '.join(first_models),
                f'{analyst.get("session_id") or "—"} ({analyst.get("exchanges", 0)})',
                key=name,
            )
        if cursor is not None and cursor < table.row_count:
            table.move_cursor(row=cursor)

    def on_data_table_row_selected(
        self, event: widgets.DataTable.RowSelected
    ) -> None:
        """Opens the chat with the analyst chosen with Enter.

        Args:
            event (widgets.DataTable.RowSelected): The choice.
        """
        event.stop()
        self._open_chat(event.row_key.value)

    def _open_chat(self, name: str | None) -> None:
        """Goes back to the chat, showing an analyst.

        Args:
            name (str | None): The analyst.
        """
        if name is None:
            return
        self.app.pop_screen()
        if self.app.chat is not None:
            self.app.chat.show_analyst(name)

    def action_pause_or_resume(self) -> None:
        """Pauses the highlighted analyst, or resumes it when paused."""
        name = self.selected_key('analysts')
        if name is not None:
            self._pause_or_resume(name)

    @work(group='action')
    async def _pause_or_resume(self, name: str) -> None:
        """Pauses or resumes an analyst.

        Args:
            name (str): The analyst.
        """
        paused = False
        for analyst in self._analysts:
            if analyst.get('name') == name:
                paused = bool(analyst.get('paused'))
        try:
            if paused:
                await self.app.gateway.resume(name)
            else:
                await self.app.gateway.pause(name)
        except gateway_client.GatewayError as error:
            self.problem(error.message)
            return
        self.notify(f'{name} {"resumed" if paused else "paused"}.', timeout=3)
        self.refresh_page()
