"""The terminal program: a full-screen chat with the Research Analysts of a running gateway, like Claude Code.

It is a client of the gateway, as the web page is. One event stream connection carries every live event; the Research Analysts' states are read every 5 seconds and again after events that change them.

Typical usage example:

  application = TerminalApplication(gateway, settings, history)
  application.run()
"""

from typing import Any, ClassVar

from textual import app
from textual import binding
from textual import work

from research_agent.terminal import attachment_opener
from research_agent.terminal import event_stream
from research_agent.terminal import gateway_client
from research_agent.terminal import page_commands
from research_agent.terminal import prompt_history as prompt_history_module
from research_agent.terminal import terminal_settings
from research_agent.terminal import terminal_themes
from research_agent.terminal.screens import chat_screen
from research_agent.terminal.screens import page_catalogue
from research_agent.terminal.widgets import page_picker

_RESEARCH_ANALYSTS_REFRESH_SECONDS = 5.0
_RESEARCH_ANALYST_CHANGING_KINDS = (
    'trigger_received',
    'turn_started',
    'turn_finished',
    'session_started',
    'backend_switch',
    'stopped',
)
_DEFAULT_RESEARCH_ANALYST = 'general'


class TerminalApplication(app.App[int]):
    """The terminal program."""

    CSS_PATH = 'styles/terminal.tcss'
    TITLE = 'research-agent'
    ENABLE_COMMAND_PALETTE = True
    COMMANDS = app.App.COMMANDS | {page_commands.PageCommands}
    BINDINGS: ClassVar[list[binding.BindingType]] = [
        binding.Binding('ctrl+q', 'quit', 'Quit', show=False),
        binding.Binding('f2', 'pick_page', 'Go to', show=False),
    ]

    def __init__(
        self,
        gateway: gateway_client.GatewayClient,
        settings: terminal_settings.TerminalSettings,
        history: prompt_history_module.PromptHistory,
        research_analyst_name: str | None = None,
    ):
        """Creates the program without connecting.

        Args:
            gateway (gateway_client.GatewayClient): The gateway's routes.
            settings (terminal_settings.TerminalSettings): The remembered choices.
            history (prompt_history_module.PromptHistory): The earlier prompts.
            research_analyst_name (str | None): The Research Analyst to open on, or None for the one used last.
        """
        super().__init__()
        self._gateway = gateway
        self.gateway = gateway
        self._settings = settings
        self._history = history
        self._theme_set = terminal_themes.TerminalThemes()
        self._first_research_analyst = (
            research_analyst_name
            or settings.research_analyst
            or _DEFAULT_RESEARCH_ANALYST
        )
        self.chat: chat_screen.ChatScreen | None = None
        self.opener = attachment_opener.AttachmentOpener(gateway)
        self.research_analysts_document: dict[str, Any] = {}
        self.problem: str | None = None

    def on_mount(self) -> None:
        """Applies the theme, opens the chat, and starts the event stream and the Research Analyst polling."""
        for theme in self._theme_set.all():
            self.register_theme(theme)
        self.theme = self._settings.theme
        self.chat = chat_screen.ChatScreen(
            self._gateway,
            self._history,
            self._first_research_analyst,
            self._settings,
            self.opener,
        )
        self.push_screen(self.chat)
        self._follow_events()
        self.refresh_research_analysts()
        self.set_interval(
            _RESEARCH_ANALYSTS_REFRESH_SECONDS, self.refresh_research_analysts
        )

    async def on_unmount(self) -> None:
        """Closes the gateway client's connections."""
        await self._gateway.close()

    @work(exclusive=True, group='research_analysts')
    async def refresh_research_analysts(self) -> None:
        """Reads the Research Analysts' states and passes them to the chat."""
        try:
            document = await self._gateway.research_analysts()
        except gateway_client.GatewayError as error:
            if error.status_code == 401:
                self._refuse()
            return
        self.research_analysts_document = document
        if self.chat is not None:
            self.chat.take_research_analysts(document)

    def remember_research_analyst(self, research_analyst_name: str) -> None:
        """Remembers the Research Analyst the chat shows, for the next run.

        Args:
            research_analyst_name (str): The Research Analyst.
        """
        self._settings.research_analyst = research_analyst_name
        self._settings.save()

    def open_page(self, command: str) -> bool:
        """Opens a page, such as Schedule, over the chat.

        Args:
            command (str): The page's slash command, such as "/schedule".

        Returns:
            bool: True when the command names a page.
        """
        page = page_catalogue.PageCatalogue().find(command)
        if page is None:
            return False
        while len(self.screen_stack) > 2:
            self.pop_screen()
        research_analyst_name = self._first_research_analyst
        if self.chat is not None:
            research_analyst_name = self.chat.research_analyst_name
        self.push_screen(page.screen_class(research_analyst_name))
        return True

    def action_pick_page(self) -> None:
        """Opens the list of pages."""

        def opened(command: str | None) -> None:
            """Opens the chosen page.

            Args:
                command (str | None): The page's command, or None.
            """
            if command is not None:
                self.open_page(command)

        self.push_screen(page_picker.PagePicker(), opened)

    def toggle_theme(self) -> None:
        """Switches between the dark and light theme and remembers the choice."""
        self.theme = self._theme_set.other(self.theme)
        self._settings.theme = self.theme
        self._settings.save()

    def action_toggle_theme(self) -> None:
        """Switches between the dark and light theme."""
        self.toggle_theme()

    @work(exclusive=True, group='events')
    async def _follow_events(self) -> None:
        """Passes every live event on until the program ends."""
        stream = event_stream.EventStream(self._gateway.events_address())
        try:
            await stream.follow(self._take_event, self._take_connection)
        except event_stream.AccessRefusedError:
            self._refuse()

    def _take_event(self, event: dict[str, Any]) -> None:
        """Passes one live event to the chat.

        Args:
            event (dict[str, Any]): The event.
        """
        if self.chat is not None:
            self.chat.take_event(event)
        if self.screen is not self.chat and hasattr(self.screen, 'take_event'):
            self.screen.take_event(event)
        if event.get('kind') in _RESEARCH_ANALYST_CHANGING_KINDS:
            self.refresh_research_analysts()

    def _take_connection(self, state: str) -> None:
        """Passes the event stream's state to the chat.

        Args:
            state (str): The state.
        """
        if self.chat is not None:
            self.chat.take_connection(state)
        if state == event_stream.LIVE:
            self.refresh_research_analysts()

    def _refuse(self) -> None:
        """Ends the program because the gateway refused the access token."""
        self.problem = 'The gateway refused the access token. Check RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN in .env.'
        self.exit(1)
