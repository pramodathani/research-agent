"""The right-hand panel of the chat: five cards about the Research Analyst, as on the web page.

The panel reads the gateway on the web page's timings: the context window every 20 seconds and after a turn, a compression, a new session or a model switch; the MCP servers every minute. The outputs come from the Research Analyst's events of today, which the chat screen passes on. Which cards are folded is remembered between runs.

Typical usage example:

  panel = SidePanel(gateway, settings, opener)
  panel.set_research_analyst('general')
  panel.take_events(events)
"""

from typing import Any

from textual import containers
from textual import widgets
from textual import work

from research_agent.terminal import attachment_opener
from research_agent.terminal import gateway_client
from research_agent.terminal import terminal_settings
from research_agent.terminal.widgets import context_card
from research_agent.terminal.widgets import model_card
from research_agent.terminal.widgets import outputs_card
from research_agent.terminal.widgets import research_analyst_card
from research_agent.terminal.widgets import side_card
from research_agent.terminal.widgets import tools_card

_CONTEXT_REFRESH_SECONDS = 20.0
_SERVERS_REFRESH_SECONDS = 60.0
_CONTEXT_CHANGING_KINDS = (
    'turn_finished',
    'context_compressed',
    'session_started',
    'backend_switch',
)


class SidePanel(containers.VerticalScroll):
    """The side panel."""

    def __init__(
        self,
        gateway: gateway_client.GatewayClient,
        settings: terminal_settings.TerminalSettings,
        opener: attachment_opener.AttachmentOpener,
    ):
        """Creates the panel and its cards.

        Args:
            gateway (gateway_client.GatewayClient): The gateway's routes.
            settings (terminal_settings.TerminalSettings): The remembered choices, holding the folded cards.
            opener (attachment_opener.AttachmentOpener): Downloads and opens the Research Analyst's files.
        """
        super().__init__(id='side-panel')
        self._gateway = gateway
        self._settings = settings
        folded = set(settings.collapsed_cards)
        self._research_analyst_card = research_analyst_card.ResearchAnalystCard(
            'research_analyst' in folded
        )
        self._model_card = model_card.ModelCard('model' in folded)
        self._context_card = context_card.ContextCard('context' in folded)
        self._tools_card = tools_card.ToolsCard('tools' in folded)
        self._outputs_card = outputs_card.OutputsCard(
            opener, 'outputs' in folded
        )
        self._research_analyst_name = ''
        self._research_analyst: dict[str, Any] | None = None
        self._events: list[dict[str, Any]] = []
        self._context_document: dict[str, Any] | None = None
        self._servers: list[dict[str, Any]] | None = None

    def compose(self):
        """Builds the panel.

        Yields:
            Widget: The five cards.
        """
        yield self._research_analyst_card
        yield self._model_card
        yield self._context_card
        yield self._tools_card
        yield self._outputs_card

    def on_mount(self) -> None:
        """Starts the timers that read the gateway."""
        self.set_interval(_CONTEXT_REFRESH_SECONDS, self.refresh_context)
        self.set_interval(_SERVERS_REFRESH_SECONDS, self.refresh_servers)
        self.refresh_servers()

    def set_research_analyst(self, research_analyst_name: str) -> None:
        """Shows another Research Analyst, forgetting the previous Research Analyst's events.

        Args:
            research_analyst_name (str): The Research Analyst.
        """
        self._research_analyst_name = research_analyst_name
        self._events = []
        self._context_document = None
        self._show_all()
        self.refresh_context()

    def take_events(self, events: list[dict[str, Any]]) -> None:
        """Takes the Research Analyst's new events and reads the gateway again when they change something.

        Args:
            events (list[dict[str, Any]]): The events, oldest first.
        """
        context_changed = False
        for event in events:
            kind = event.get('kind')
            if kind == 'text_delta':
                continue
            self._events.append(event)
            if kind in _CONTEXT_CHANGING_KINDS:
                context_changed = True
        if context_changed:
            self.refresh_context()
        self._show_events()

    def take_research_analyst(
        self, research_analyst: dict[str, Any] | None
    ) -> None:
        """Shows the Research Analyst's state and models.

        Args:
            research_analyst (dict[str, Any] | None): The Research Analyst summary, or None while loading.
        """
        self._research_analyst = research_analyst
        self._research_analyst_card.show(research_analyst)
        self._show_model()

    def on_collapsible_collapsed(
        self, event: widgets.Collapsible.Collapsed
    ) -> None:
        """Remembers that a card was folded.

        Args:
            event (widgets.Collapsible.Collapsed): The fold.
        """
        self._remember(event.collapsible, True)

    def on_collapsible_expanded(
        self, event: widgets.Collapsible.Expanded
    ) -> None:
        """Remembers that a card was opened.

        Args:
            event (widgets.Collapsible.Expanded): The opening.
        """
        self._remember(event.collapsible, False)

    @work(exclusive=True, group='side-context')
    async def refresh_context(self) -> None:
        """Reads the Research Analyst's context window and tools."""
        if not self._research_analyst_name:
            return
        research_analyst_name = self._research_analyst_name
        try:
            document = await self._gateway.research_analyst_context(
                research_analyst_name
            )
        except gateway_client.GatewayError as error:
            self._context_card.show(None, error.message)
            return
        if research_analyst_name != self._research_analyst_name:
            return
        self._context_document = document
        self._context_card.show(document.get('usage'), None)
        self._show_model()
        self._show_tools()

    @work(exclusive=True, group='side-servers')
    async def refresh_servers(self) -> None:
        """Reads the MCP servers."""
        try:
            answer = await self._gateway.mcp_servers()
        except gateway_client.GatewayError:
            return
        self._servers = answer.get('servers') or []
        self._show_tools()

    def _show_all(self) -> None:
        """Redraws every card from what is known."""
        self._research_analyst_card.show(self._research_analyst)
        self._show_model()
        self._context_card.show(None, None)
        self._show_tools()
        self._show_events()

    def _show_model(self) -> None:
        """Redraws the Model card."""
        usage = None
        if self._context_document is not None:
            usage = self._context_document.get('usage')
        self._model_card.show(self._research_analyst, usage)

    def _show_tools(self) -> None:
        """Redraws the Tools card."""
        tools = []
        if self._context_document is not None:
            tools = list(self._context_document.get('tools') or [])
        self._tools_card.show(tools, self._servers)

    def _show_events(self) -> None:
        """Redraws the card that lists today's outputs."""
        self._outputs_card.show(self._research_analyst_name, self._events)

    def _remember(self, collapsible: widgets.Collapsible, folded: bool) -> None:
        """Saves whether a card is folded.

        Args:
            collapsible (widgets.Collapsible): The card or a fold inside it.
            folded (bool): Whether it is folded now.
        """
        if not isinstance(collapsible, side_card.SideCard):
            return
        cards = set(self._settings.collapsed_cards)
        if folded:
            cards.add(collapsible.card_id)
        else:
            cards.discard(collapsible.card_id)
        self._settings.collapsed_cards = sorted(cards)
        self._settings.save()
