"""The Telegram commands answered by code, with no model.

These work even when every model is unavailable or a desk is paused, which is exactly when the user most needs them: what is happening, which desk to talk to, pause or resume a desk, and answer a held request. Any other message, including the desks' own slash commands such as /usage or /stop, goes to the chat's desk.

Typical usage example:

  commands = TelegramCommands(desks, pairing)
  if commands.handles('/status'):
      reply = await commands.answer(chat, '/status')
"""

from collections.abc import Mapping

from research_agent.channels import pairing_store as pairing_store_module
from research_agent.requests import user_request as user_request_module
from research_agent.requests import user_request_responder
from research_agent.requests import user_request_store
from research_agent.runtime import desk_runtime

_ALL_DESKS = 'all'
_COMMANDS = (
    '/start',
    '/help',
    '/desk',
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
        'Every desk and what it is doing',
    ),
    (
        'desk',
        'Talk to another desk: /desk <name>',
    ),
    (
        'stop',
        "Stop the desk's running turn",
    ),
    (
        'usage',
        "Today's model calls, tokens and costs",
    ),
    (
        'btw',
        "Ask a side question, not kept in the desk's conversation",
    ),
    (
        'context',
        "How full the desk's context window is",
    ),
    (
        'tools',
        'The tools the desk can call',
    ),
    (
        'skills',
        'The skills the desk can follow',
    ),
    (
        'subagents',
        "The desk's subagents and today's runs",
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
        "Compress the desk's conversation",
    ),
    (
        'new',
        'Start a fresh conversation with the desk',
    ),
    (
        'pause',
        'Stop a desk asking its models: /pause [desk|all]',
    ),
    (
        'resume',
        'Start it again: /resume [desk|all]',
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
        desks: Mapping[str, desk_runtime.DeskRuntime],
        pairing: pairing_store_module.PairingStore,
        request_store: user_request_store.UserRequestStore | None = None,
        responder: user_request_responder.UserRequestResponder | None = None,
    ):
        """Creates the commands.

        Args:
            desks (Mapping[str, desk_runtime.DeskRuntime]): The running desks.
            pairing (pairing_store_module.PairingStore): Where each chat's desk is kept.
            request_store (user_request_store.UserRequestStore | None): The desks' requests, searched by /approve and /deny, or None.
            responder (user_request_responder.UserRequestResponder | None): Decides permission requests for /approve and /deny, or None.
        """
        self._desks = desks
        self._pairing = pairing
        self._request_store = request_store
        self._responder = responder

    def handles(self, text: str) -> bool:
        """Says whether a message is one of these commands.

        Args:
            text (str): The message.

        Returns:
            bool: True for /start, /help, /desk, /status, /pause, /resume, /approve and /deny.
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
        if name == '/desk':
            return self._desk(chat, argument)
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

    async def _decide(self, argument: str, allow: bool) -> str:
        """Allows or refuses an action a desk is holding for permission.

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
            return f'Denied {tool_name} for the {request.desk} desk. The desk is told.'
        if decision == 'always_allow':
            return f'Allowed {tool_name} for the {request.desk} desk, now and from now on until you revoke it on Settings. The desk is told the result.'
        return f'Allowed {tool_name} for the {request.desk} desk, this once. The desk is told the result.'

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
                f'{short_id} - {request.desk}: {request.content.get("tool_name")}'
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
                f'You are talking to the {chat.desk} desk. Anything that is not one of these commands goes to it.',
                '',
                '/status - every desk and what it is doing',
                '/desk <name> - talk to another desk',
                '/pause [desk|all] - stop a desk asking its models',
                '/resume [desk|all] - start it again',
                '/approve [id] [always] - allow an action a desk is holding for your permission',
                '/deny [id] [reason] - refuse it',
                '',
                'These go to your desk:',
                "/stop - stop the desk's running turn",
                "/btw <question> - a side question, answered beside the desk's work and not kept",
                "/usage - today's model calls, tokens and costs",
                "/context - how full the desk's context window is",
                '/tools, /skills, /subagents - what the desk can use',
                '/model [name|auto] - show or change the model order',
                '/think [off|low|medium|high|xhigh|max|default] - how hard the models think',
                "/compact - compress the desk's conversation",
                '/new - start a fresh conversation',
                '/rollover - summarise the day and start a fresh session',
                '/<skill-name> - ask the desk to follow one of its skills',
            ]
        )

    def _desk(
        self, chat: pairing_store_module.PairedChat, argument: str
    ) -> str:
        """Shows or changes the chat's desk.

        Args:
            chat (pairing_store_module.PairedChat): The chat.
            argument (str): The desk to talk to, or empty to show the current one.

        Returns:
            str: The reply.
        """
        names = ', '.join(self._desks)
        if not argument:
            return f'You are talking to {chat.desk}. The desks are {names}.'
        if argument not in self._desks:
            return f'There is no desk {argument!r}. The desks are {names}.'
        self._pairing.choose_desk(chat.chat_id, argument)
        return f'You are now talking to {argument}.'

    def _status(self, chat: pairing_store_module.PairedChat) -> str:
        """Describes every desk.

        Args:
            chat (pairing_store_module.PairedChat): The chat.

        Returns:
            str: The reply.
        """
        lines = []
        for name, desk in self._desks.items():
            marker = ' (yours)' if name == chat.desk else ''
            state = str(desk.state)
            if desk.paused:
                state = f'{state}, paused'
            if desk.queued_count:
                state = f'{state}, {desk.queued_count} waiting'
            lines.append(f'{name}{marker}: {state}')
        return '\n'.join(lines)

    def _set_paused(
        self, chat: pairing_store_module.PairedChat, argument: str, paused: bool
    ) -> str:
        """Pauses or resumes a desk, or every desk.

        Args:
            chat (pairing_store_module.PairedChat): The chat.
            argument (str): A desk, "all", or empty for the chat's desk.
            paused (bool): True to pause, False to resume.

        Returns:
            str: The reply.
        """
        names = [
            argument or chat.desk,
        ]
        if argument == _ALL_DESKS:
            names = list(self._desks)
        for name in names:
            if name not in self._desks:
                return f'There is no desk {name!r}.'
        for name in names:
            self._desks[name].paused = paused
        word = 'Paused' if paused else 'Resumed'
        return f'{word} {", ".join(names)}.'
