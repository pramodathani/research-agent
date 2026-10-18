"""The Desks page: every desk's state and models, with pause, resume and a way into its chat.

It copies the web page's DesksPage.tsx. Enter on a desk opens its chat.

Typical usage example:

  app.push_screen(DesksScreen('general'))
"""

from typing import Any, ClassVar

from textual import binding
from textual import widgets
from textual import work

from research_agent.terminal import gateway_client
from research_agent.terminal.screens import page_screen


class DesksScreen(page_screen.PageScreen):
    """The Desks page."""

    TITLE_TEXT = 'Desks'
    REFRESH_SECONDS = 5.0

    BINDINGS: ClassVar[list[binding.BindingType]] = [
        binding.Binding('p', 'pause_or_resume', 'Pause or resume'),
    ]

    def __init__(self, desk_name: str):
        """Creates the page.

        Args:
            desk_name (str): The desk the chat shows.
        """
        super().__init__(desk_name)
        self._desks: list[dict[str, Any]] = []

    def compose_page(self):
        """Builds the desks table.

        Yields:
            Widget: The table.
        """
        yield widgets.DataTable(id='desks', cursor_type='row')

    def on_mount(self) -> None:
        """Sets up the table's columns, then reads the data."""
        self.table('desks').add_columns(
            'Desk',
            'State',
            'Waiting',
            'Model order',
            'Session',
        )
        super().on_mount()

    @work(exclusive=True, group='page')
    async def refresh_page(self) -> None:
        """Reads the desks."""
        try:
            document = await self.app.gateway.desks()
        except gateway_client.GatewayError as error:
            self.problem(error.message)
            return
        self._desks = document.get('desks', [])
        table = self.table('desks')
        cursor = table.cursor_row
        table.clear()
        for desk in self._desks:
            name = desk.get('name', '')
            state = str(desk.get('state', ''))
            if desk.get('paused'):
                state += ', paused'
            first_models = []
            for line in (desk.get('models') or [])[:2]:
                first_models.append(str(line))
            table.add_row(
                name,
                state,
                str(desk.get('queued', 0)),
                '; '.join(first_models),
                f'{desk.get("session_id") or "—"} ({desk.get("exchanges", 0)})',
                key=name,
            )
        if cursor is not None and cursor < table.row_count:
            table.move_cursor(row=cursor)

    def on_data_table_row_selected(
        self, event: widgets.DataTable.RowSelected
    ) -> None:
        """Opens the chat with the desk chosen with Enter.

        Args:
            event (widgets.DataTable.RowSelected): The choice.
        """
        event.stop()
        self._open_chat(event.row_key.value)

    def _open_chat(self, name: str | None) -> None:
        """Goes back to the chat, showing a desk.

        Args:
            name (str | None): The desk.
        """
        if name is None:
            return
        self.app.pop_screen()
        if self.app.chat is not None:
            self.app.chat.show_desk(name)

    def action_pause_or_resume(self) -> None:
        """Pauses the highlighted desk, or resumes it when paused."""
        name = self.selected_key('desks')
        if name is not None:
            self._pause_or_resume(name)

    @work(group='action')
    async def _pause_or_resume(self, name: str) -> None:
        """Pauses or resumes a desk.

        Args:
            name (str): The desk.
        """
        paused = False
        for desk in self._desks:
            if desk.get('name') == name:
                paused = bool(desk.get('paused'))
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
