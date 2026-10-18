"""The Telegram commands answered by code, with no model.

These work even when every model is unavailable or an analyst is paused, which is exactly when the user most needs them: what is happening, which analyst to talk to, create, retire or restore an analyst, pause or resume one, and answer a held request.

/create creates the analyst without the registry's own introduction and remembers which chat asked. The channel takes those with take_introductions() and sends each introduction as that chat's own message, because the channel sends an answer only to the chat whose message started the turn. Any other message, including the analysts' own slash commands such as /usage or /stop, goes to the chat's analyst.

Typical usage example:

  commands = TelegramCommands(analysts, pairing)
  if commands.handles('/status'):
      reply = await commands.answer(chat, '/status')
"""

from collections.abc import Mapping

from research_agent.analysts import analyst_registry as analyst_registry_module
from research_agent.analysts import analyst_store
from research_agent.channels import pairing_store as pairing_store_module
from research_agent.requests import user_request as user_request_module
from research_agent.requests import user_request_responder
from research_agent.requests import user_request_store
from research_agent.runtime import analyst_runtime

_ALL_ANALYSTS = 'all'
_COMMANDS = (
    '/start',
    '/help',
    '/analyst',
    '/analysts',
    '/create',
    '/retire',
    '/restore',
    '/status',
    '/pause',
    '/resume',
    '/approve',
    '/deny',
)
_ALWAYS = 'always'
_MENU = (
    (
        'status',
        'Every analyst and what it is doing',
    ),
    (
        'analyst',
        'Talk to another analyst: /analyst <name>',
    ),
    (
        'analysts',
        'Every analyst with its project, retired ones too',
    ),
    (
        'create',
        'Create an analyst: /create <name> <project>',
    ),
    (
        'retire',
        'Retire an analyst; its files stay: /retire <name>',
    ),
    (
        'restore',
        'Bring a retired analyst back: /restore <name>',
    ),
    (
        'stop',
        "Stop the analyst's running turn",
    ),
    (
        'usage',
        "Today's model calls, tokens and costs",
    ),
    (
        'btw',
        "Ask a side question, not kept in the analyst's conversation",
    ),
    (
        'context',
        "How full the analyst's context window is",
    ),
    (
        'tools',
        'The tools the analyst can call',
    ),
    (
        'skills',
        'The skills the analyst can follow',
    ),
    (
        'subagents',
        "The analyst's subagents and today's runs",
    ),
    (
        'model',
        'Show or change the model order',
    ),
    (
        'think',
        'Show or set how hard the models think: /think [level]',
    ),
    (
        'compact',
        "Compress the analyst's conversation",
    ),
    (
        'new',
        'Start a fresh conversation with the analyst',
    ),
    (
        'pause',
        'Stop an analyst asking its models: /pause [analyst|all]',
    ),
    (
        'resume',
        'Start it again: /resume [analyst|all]',
    ),
    (
        'approve',
        'Allow a held action: /approve [id] [always]',
    ),
    (
        'deny',
        'Refuse a held action: /deny [id] [reason]',
    ),
    (
        'help',
        'Every command',
    ),
)


class TelegramCommands:
    """Answers the code-only commands of one gateway."""

    def __init__(
        self,
        analysts: Mapping[str, analyst_runtime.AnalystRuntime],
        pairing: pairing_store_module.PairingStore,
        request_store: user_request_store.UserRequestStore | None = None,
        responder: user_request_responder.UserRequestResponder | None = None,
        registry: analyst_registry_module.AnalystRegistry | None = None,
    ):
        """Creates the commands.

        Args:
            analysts (Mapping[str, analyst_runtime.AnalystRuntime]): The running analysts.
            pairing (pairing_store_module.PairingStore): Where each chat's analyst is kept.
            request_store (user_request_store.UserRequestStore | None): The analysts' requests, searched by /approve and /deny, or None.
            responder (user_request_responder.UserRequestResponder | None): Decides permission requests for /approve and /deny, or None.
            registry (analyst_registry_module.AnalystRegistry | None): Creates, retires and restores analysts for /create, /retire and /restore, and lists them for /analysts, or None when those are not offered.
        """
        self._analysts = analysts
        self._pairing = pairing
        self._request_store = request_store
        self._responder = responder
        self._registry = registry
        self._introductions: list[tuple[int, str]] = []

    def handles(self, text: str) -> bool:
        """Says whether a message is one of these commands.

        Args:
            text (str): The message.

        Returns:
            bool: True for /start, /help, /analyst, /analysts, /create, /retire, /restore, /status, /pause, /resume, /approve and /deny.
        """
        return self._command_name(text) in _COMMANDS

    def menu(self) -> tuple[tuple[str, str], ...]:
        """The command menu Telegram shows when the user types a slash.

        Returns:
            tuple[tuple[str, str], ...]: Each command as (name without the slash, description).
        """
        return _MENU

    async def answer(
        self, chat: pairing_store_module.PairedChat, text: str
    ) -> str:
        """Answers a command.

        Args:
            chat (pairing_store_module.PairedChat): The paired chat that sent it.
            text (str): The command and its argument.

        Returns:
            str: The reply.
        """
        name = self._command_name(text)
        argument = text.strip()[len(text.strip().split()[0]) :].strip()
        if name == '/analyst':
            return self._analyst(chat, argument)
        if name == '/analysts':
            return self._list_analysts()
        if name == '/create':
            return await self._create(chat, argument)
        if name == '/retire':
            return await self._retire(argument)
        if name == '/restore':
            return await self._restore(chat, argument)
        if name == '/status':
            return self._status(chat)
        if name == '/pause':
            return self._set_paused(chat, argument, True)
        if name == '/resume':
            return self._set_paused(chat, argument, False)
        if name == '/approve':
            return await self._decide(argument, True)
        if name == '/deny':
            return await self._decide(argument, False)
        return self._help(chat)

    def take_introductions(self) -> list[tuple[int, str]]:
        """Hands over the analysts /create made that still need their introduction sent.

        Returns:
            list[tuple[int, str]]: Each as (the chat that asked, the analyst's name), oldest first; the list is emptied.
        """
        introductions = self._introductions
        self._introductions = []
        return introductions

    def _list_analysts(self) -> str:
        """Lists every analyst with its state and project.

        Returns:
            str: The reply.
        """
        if self._registry is None:
            return 'Analysts cannot be listed here.'
        lines = []
        for record in self._registry.records():
            state = 'retired'
            analyst = self._analysts.get(record.name)
            if analyst is not None:
                state = str(analyst.state)
            lines.append(f'{record.name} ({state}): {record.project}')
        return '\n'.join(lines)

    async def _create(
        self, chat: pairing_store_module.PairedChat, argument: str
    ) -> str:
        """Creates an analyst, switches the chat to it, and queues its introduction for the chat.

        Args:
            chat (pairing_store_module.PairedChat): The chat.
            argument (str): The name, then the project.

        Returns:
            str: The reply.
        """
        if self._registry is None:
            return 'Analysts cannot be created here.'
        words = argument.split(maxsplit=1)
        if len(words) < 2:
            return 'Send /create <name> <project>, for example: /create momentum Recreate Jegadeesh and Titman (1993) momentum for NSE shares.'
        name, project = words
        try:
            await self._registry.create(
                analyst_store.NewAnalyst(name=name, project=project),
                introduce=False,
            )
        except analyst_store.AnalystStoreError as error:
            return f'Not created: {error}.'
        self._pairing.choose_analyst(chat.chat_id, name)
        self._introductions.append(
            (
                chat.chat_id,
                name,
            )
        )
        return f'Created {name}. You are now talking to it; it will introduce itself and wait for you to say go.'

    async def _retire(self, argument: str) -> str:
        """Retires an analyst.

        Args:
            argument (str): The analyst's name.

        Returns:
            str: The reply.
        """
        if self._registry is None:
            return 'Analysts cannot be retired here.'
        if not argument:
            return 'Send /retire <name>.'
        try:
            await self._registry.retire(argument)
        except analyst_store.AnalystStoreError as error:
            return f'Not retired: {error}.'
        return f'Retired {argument}. Its files stay; bring it back with /restore {argument}.'

    async def _restore(
        self, chat: pairing_store_module.PairedChat, argument: str
    ) -> str:
        """Brings a retired analyst back and switches the chat to it.

        Args:
            chat (pairing_store_module.PairedChat): The chat.
            argument (str): The analyst's name.

        Returns:
            str: The reply.
        """
        if self._registry is None:
            return 'Analysts cannot be restored here.'
        if not argument:
            return 'Send /restore <name>.'
        try:
            await self._registry.restore(argument)
        except analyst_store.AnalystStoreError as error:
            return f'Not restored: {error}.'
        self._pairing.choose_analyst(chat.chat_id, argument)
        return f'{argument} is running again, with its memory, and you are talking to it.'

    async def _decide(self, argument: str, allow: bool) -> str:
        """Allows or refuses an action an analyst is holding for permission.

        The request id may be left out when only one permission request is waiting, and may be shortened to its last six characters.

        Args:
            argument (str): An optional request id, then "always" for /approve or a reason for /deny.
            allow (bool): True for /approve, False for /deny.

        Returns:
            str: What was decided, or why nothing was.
        """
        if self._request_store is None or self._responder is None:
            return 'Permission requests are not handled on this gateway.'
        waiting = []
        for request in self._request_store.pending():
            if request.kind == user_request_module.PERMISSION:
                waiting.append(request)
        if not waiting:
            return 'No action is waiting for your permission.'
        words = argument.split(maxsplit=1)
        request = None
        rest = argument
        if words:
            request = self._matching_request(words[0], waiting)
        if request is not None:
            rest = argument[len(words[0]) :].strip()
        elif len(waiting) == 1:
            request = waiting[0]
        else:
            return self._waiting_list(waiting)
        decision = 'deny'
        reason = rest
        if allow:
            decision = 'allow_once'
            reason = ''
            if rest.lower() == _ALWAYS:
                decision = 'always_allow'
        try:
            await self._responder.decide_permission(
                request.request_id, decision, reason, 'telegram'
            )
        except ValueError as error:
            return f'Could not decide request {request.request_id}: {error}'
        tool_name = request.content.get('tool_name')
        if decision == 'deny':
            return f'Denied {tool_name} for the {request.analyst} analyst. The analyst is told.'
        if decision == 'always_allow':
            return f'Allowed {tool_name} for the {request.analyst} analyst, now and from now on until you revoke it on Settings. The analyst is told the result.'
        return f'Allowed {tool_name} for the {request.analyst} analyst, this once. The analyst is told the result.'

    def _matching_request(
        self,
        word: str,
        waiting: list[user_request_module.UserRequest],
    ) -> user_request_module.UserRequest | None:
        """Finds the waiting request a word names, by its whole id or its last six characters.

        Args:
            word (str): The word, such as "a1b2c3".
            waiting (list[user_request_module.UserRequest]): The waiting permission requests.

        Returns:
            user_request_module.UserRequest | None: The request, or None when the word names none.
        """
        for request in waiting:
            if word == request.request_id:
                return request
            if request.request_id.endswith(f'-{word}'):
                return request
        return None

    def _waiting_list(
        self, waiting: list[user_request_module.UserRequest]
    ) -> str:
        """Lists the waiting permission requests, for when the user must say which one.

        Args:
            waiting (list[user_request_module.UserRequest]): The waiting permission requests.

        Returns:
            str: One line per request, with the short id to use.
        """
        lines = [
            'Several actions are waiting. Name one, such as /approve a1b2c3:',
        ]
        for request in waiting:
            short_id = request.request_id.rsplit('-', 1)[-1]
            lines.append(
                f'{short_id} - {request.analyst}: {request.content.get("tool_name")}'
            )
        return '\n'.join(lines)

    def _command_name(self, text: str) -> str:
        """The command word, without a @botname suffix Telegram adds in groups.

        Args:
            text (str): The message.

        Returns:
            str: Such as "/status", or an empty string when the message is not a command.
        """
        stripped = text.strip()
        if not stripped.startswith('/'):
            return ''
        return stripped.split()[0].split('@')[0].lower()

    def _help(self, chat: pairing_store_module.PairedChat) -> str:
        """Lists the commands.

        Args:
            chat (pairing_store_module.PairedChat): The chat.

        Returns:
            str: The list.
        """
        return '\n'.join(
            [
                f'You are talking to the {chat.analyst} analyst. Anything that is not one of these commands goes to it.',
                '',
                '/status - every analyst and what it is doing',
                '/analyst <name> - talk to another analyst',
                '/analysts - every analyst with its project, retired ones too',
                '/create <name> <project> - create an analyst and talk to it',
                '/retire <name> - retire an analyst; its files stay',
                '/restore <name> - bring a retired analyst back',
                '/pause [analyst|all] - stop an analyst asking its models',
                '/resume [analyst|all] - start it again',
                '/approve [id] [always] - allow an action an analyst is holding for your permission',
                '/deny [id] [reason] - refuse it',
                '',
                'These go to your analyst:',
                "/stop - stop the analyst's running turn",
                "/btw <question> - a side question, answered beside the analyst's work and not kept",
                "/usage - today's model calls, tokens and costs",
                "/context - how full the analyst's context window is",
                '/tools, /skills, /subagents - what the analyst can use',
                '/model [name|auto] - show or change the model order',
                '/think [off|low|medium|high|xhigh|max|default] - how hard the models think',
                "/compact - compress the analyst's conversation",
                '/new - start a fresh conversation',
                '/rollover - summarise the day and start a fresh session',
                '/<skill-name> - ask the analyst to follow one of its skills',
            ]
        )

    def _analyst(
        self, chat: pairing_store_module.PairedChat, argument: str
    ) -> str:
        """Shows or changes the chat's analyst.

        Args:
            chat (pairing_store_module.PairedChat): The chat.
            argument (str): The analyst to talk to, or empty to show the current one.

        Returns:
            str: The reply.
        """
        names = ', '.join(self._analysts)
        if not argument:
            return (
                f'You are talking to {chat.analyst}. The analysts are {names}.'
            )
        if argument not in self._analysts:
            return (
                f'There is no analyst {argument!r}. The analysts are {names}.'
            )
        self._pairing.choose_analyst(chat.chat_id, argument)
        return f'You are now talking to {argument}.'

    def _status(self, chat: pairing_store_module.PairedChat) -> str:
        """Describes every analyst.

        Args:
            chat (pairing_store_module.PairedChat): The chat.

        Returns:
            str: The reply.
        """
        lines = []
        for name, analyst in self._analysts.items():
            marker = ' (yours)' if name == chat.analyst else ''
            state = str(analyst.state)
            if analyst.paused:
                state = f'{state}, paused'
            if analyst.queued_count:
                state = f'{state}, {analyst.queued_count} waiting'
            lines.append(f'{name}{marker}: {state}')
        return '\n'.join(lines)

    def _set_paused(
        self, chat: pairing_store_module.PairedChat, argument: str, paused: bool
    ) -> str:
        """Pauses or resumes an analyst, or every analyst.

        Args:
            chat (pairing_store_module.PairedChat): The chat.
            argument (str): An analyst, "all", or empty for the chat's analyst.
            paused (bool): True to pause, False to resume.

        Returns:
            str: The reply.
        """
        names = [
            argument or chat.analyst,
        ]
        if argument == _ALL_ANALYSTS:
            names = list(self._analysts)
        for name in names:
            if name not in self._analysts:
                return f'There is no analyst {name!r}.'
        for name in names:
            self._analysts[name].paused = paused
        word = 'Paused' if paused else 'Resumed'
        return f'{word} {", ".join(names)}.'
