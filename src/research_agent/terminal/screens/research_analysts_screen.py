"""The Research Analysts page: every Research Analyst's state and models, with pause, resume and a way into its chat.

It copies the web page's ResearchAnalystsPage.tsx. Enter on a Research Analyst opens its chat.

Typical usage example:

  app.push_screen(ResearchAnalystsScreen('general'))
"""

from typing import Any, ClassVar

from textual import binding
from textual import widgets
from textual import work

from research_agent.terminal import gateway_client
from research_agent.terminal.screens import page_screen


class ResearchAnalystsScreen(page_screen.PageScreen):
    """The Research Analysts page."""

    TITLE_TEXT = 'Research Analysts'
    REFRESH_SECONDS = 5.0

    BINDINGS: ClassVar[list[binding.BindingType]] = [
        binding.Binding('p', 'pause_or_resume', 'Pause or resume'),
    ]

    def __init__(self, research_analyst_name: str):
        """Creates the page.

        Args:
            research_analyst_name (str): The Research Analyst the chat shows.
        """
        super().__init__(research_analyst_name)
        self._research_analysts: list[dict[str, Any]] = []

    def compose_page(self):
        """Builds the Research Analysts table.

        Yields:
            Widget: The table.
        """
        yield widgets.DataTable(id='research_analysts', cursor_type='row')

    def on_mount(self) -> None:
        """Sets up the table's columns, then reads the data."""
        self.table('research_analysts').add_columns(
            'Research Analyst',
            'State',
            'Waiting',
            'Model order',
            'Session',
        )
        super().on_mount()

    @work(exclusive=True, group='page')
    async def refresh_page(self) -> None:
        """Reads the Research Analysts."""
        try:
            document = await self.app.gateway.research_analysts()
        except gateway_client.GatewayError as error:
            self.problem(error.message)
            return
        self._research_analysts = document.get('research_analysts', [])
        table = self.table('research_analysts')
        cursor = table.cursor_row
        table.clear()
        for research_analyst in self._research_analysts:
            name = research_analyst.get('name', '')
            state = str(research_analyst.get('state', ''))
            if research_analyst.get('paused'):
                state += ', paused'
            first_models = []
            for line in (research_analyst.get('models') or [])[:2]:
                first_models.append(str(line))
            table.add_row(
                name,
                state,
                str(research_analyst.get('queued', 0)),
                '; '.join(first_models),
                f'{research_analyst.get("session_id") or "—"} ({research_analyst.get("exchanges", 0)})',
                key=name,
            )
        if cursor is not None and cursor < table.row_count:
            table.move_cursor(row=cursor)

    def on_data_table_row_selected(
        self, event: widgets.DataTable.RowSelected
    ) -> None:
        """Opens the chat with the Research Analyst chosen with Enter.

        Args:
            event (widgets.DataTable.RowSelected): The choice.
        """
        event.stop()
        self._open_chat(event.row_key.value)

    def _open_chat(self, name: str | None) -> None:
        """Goes back to the chat, showing a Research Analyst.

        Args:
            name (str | None): The Research Analyst.
        """
        if name is None:
            return
        self.app.pop_screen()
        if self.app.chat is not None:
            self.app.chat.show_research_analyst(name)

    def action_pause_or_resume(self) -> None:
        """Pauses the highlighted Research Analyst, or resumes it when paused."""
        name = self.selected_key('research_analysts')
        if name is not None:
            self._pause_or_resume(name)

    @work(group='action')
    async def _pause_or_resume(self, name: str) -> None:
        """Pauses or resumes a Research Analyst.

        Args:
            name (str): The Research Analyst.
        """
        paused = False
        for research_analyst in self._research_analysts:
            if research_analyst.get('name') == name:
                paused = bool(research_analyst.get('paused'))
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
