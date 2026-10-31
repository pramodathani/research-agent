"""Turns gateway events into short sentences for the activity feed and the chat.

It is a port of the web page's eventDescriber.ts, so the terminal and the browser describe events in the same words.

Typical usage example:

  description = EventDescriber().describe(event)
  description.title  # 'Scheduled job: Morning check'
"""

import dataclasses
import json
from typing import Any

from research_agent.terminal import formatter as formatter_module

_SOURCE_WORDS = {
    'user_message': 'Message from you',
    'cron': 'Woken by a scheduled job',
    'heartbeat': 'Heartbeat',
    'webhook': 'Woken by a webhook',
    'rollover': 'Daily rollover',
    'compression': 'Context compression',
    'subagent': 'Woken by a subagent',
}
_QUIET_KINDS = (
    'turn_started',
    'turn_finished',
    'model_usage',
    'rate_limit',
    'research_analyst_started',
)


@dataclasses.dataclass(frozen=True)
class EventDescription:
    """One event in words.

    Attributes:
        title: A short title.
        detail: A longer detail, or an empty string.
        tone: How much attention it deserves: "normal", "quiet", "good", "warning" or "bad".
    """

    title: str
    detail: str
    tone: str


class EventDescriber:
    """Describes events by their kind and payload."""

    def __init__(self):
        """Creates the describer."""
        self._formatter = formatter_module.Formatter()

    def describe(self, event: dict[str, Any]) -> EventDescription:
        """Describes one event.

        Args:
            event (dict[str, Any]): The event, with kind, research_analyst, payload and created_at.

        Returns:
            EventDescription: Its title, detail and tone.
        """
        kind = event.get('kind', '')
        payload = event.get('payload') or {}
        if kind == 'trigger_received':
            return self._make(
                self.source_words(payload.get('source')),
                self._text(payload.get('text')),
                'normal',
            )
        if kind == 'turn_started':
            return self._make('Turn started', '', 'quiet')
        if kind == 'turn_finished':
            return self._make('Turn finished', '', 'quiet')
        if kind == 'text':
            if payload.get('silent') is True:
                return self._make(
                    'Nothing to do', self._text(payload.get('text')), 'quiet'
                )
            return self._make(
                'Answered', self._text(payload.get('text')), 'normal'
            )
        if kind == 'tool_call':
            return self._make(
                f'Calls {self._text(payload.get("name"))}',
                self._json(payload.get('arguments')),
                'normal',
            )
        if kind == 'tool_result':
            name = self._text(payload.get('name'))
            if payload.get('is_error') is True:
                return self._make(
                    f'{name} failed', self._text(payload.get('text')), 'warning'
                )
            return self._make(
                f'{name} answered', self._text(payload.get('text')), 'quiet'
            )
        if kind == 'model_usage':
            prompt = self._formatter.number(payload.get('prompt_tokens'))
            answer = self._formatter.number(payload.get('completion_tokens'))
            return self._make(
                f'{self._text(payload.get("backend"))} used {prompt} prompt and {answer} answer tokens',
                '',
                'quiet',
            )
        if kind == 'rate_limit':
            return self._make(
                f'{self._text(payload.get("backend"))} {self._text(payload.get("limit"))} limit: {self._text(payload.get("status"))}',
                '',
                'quiet',
            )
        if kind == 'backend_unavailable':
            waiting = self._formatter.number(payload.get('waiting_seconds'))
            return self._make(
                f'{self._text(payload.get("backend"))} is unavailable; retrying in {waiting} s',
                self._text(payload.get('reason')),
                'warning',
            )
        if kind == 'backend_switch':
            if payload.get('from') is None:
                return self._make(
                    f'Model chosen: {self._text(payload.get("to"))}',
                    '',
                    'quiet',
                )
            return self._make(
                f'Model switched: {self._text(payload.get("from"))} → {self._text(payload.get("to"))}',
                '',
                'warning',
            )
        if kind == 'session_started':
            session = self._text(payload.get('session_id'))
            if payload.get('reason') == 'resumed':
                return self._make(
                    f'Session {session} resumed after a restart', '', 'quiet'
                )
            return self._make(
                f'Session {session} started',
                self._text(payload.get('reason')).replace('_', ' '),
                'normal',
            )
        if kind == 'context_compressed':
            before = self._formatter.number(payload.get('tokens_before'))
            summarised = self._formatter.number(
                payload.get('messages_summarised')
            )
            return self._make(
                f'Conversation compressed from {before} tokens',
                f'{summarised} messages summarised',
                'normal',
            )
        if kind == 'subagent_started':
            return self._make(
                f'Subagent {self._text(payload.get("subagent"))} started',
                self._text(payload.get('task')),
                'normal',
            )
        if kind == 'subagent_finished':
            seconds = self._formatter.number(payload.get('seconds'))
            return self._make(
                f'Subagent {self._text(payload.get("subagent"))} {self._text(payload.get("outcome"))} in {seconds} s',
                '',
                'normal',
            )
        if kind == 'cron_fired':
            detail = ''
            if payload.get('catching_up') is True:
                detail = 'catching up a missed run'
            return self._make(
                f'Scheduled job: {self._text(payload.get("name"))}',
                detail,
                'normal',
            )
        if kind == 'cron_result':
            return self._make(
                f'Job {self._text(payload.get("name"))}: {self._text(payload.get("outcome"))}',
                self._text(payload.get('text')),
                'normal',
            )
        if kind == 'message':
            if payload.get('urgent') is True:
                return self._make(
                    'Urgent message', self._text(payload.get('text')), 'warning'
                )
            return self._make(
                'Message', self._text(payload.get('text')), 'normal'
            )
        if kind == 'error':
            return self._make(
                'The turn failed', self._text(payload.get('error')), 'bad'
            )
        if kind == 'steering':
            if payload.get('delivered') is True:
                return self._make(
                    'Your message was handed to the running turn', '', 'good'
                )
            return self._make(
                'The turn ended before your message reached it, so it is the next turn',
                '',
                'normal',
            )
        if kind == 'channel':
            return self._channel(payload)
        if kind == 'user_request':
            return self._user_request(payload)
        if kind == 'user_response':
            title = f'You answered a {self._text(payload.get("kind"))}'
            if payload.get('status') == 'dismissed':
                title = f'You dismissed a {self._text(payload.get("kind"))}'
            return self._make(title, self._text(payload.get('title')), 'good')
        if kind == 'stopped':
            return self._make('Turn stopped by you', '', 'warning')
        if kind == 'research_analyst_started':
            return self._make('Research Analyst started', '', 'quiet')
        if kind == 'research_analyst_stopped':
            return self._make('Research Analyst stopped', '', 'warning')
        tone = 'normal'
        if kind in _QUIET_KINDS:
            tone = 'quiet'
        return self._make(kind.replace('_', ' '), self._json(payload), tone)

    def source_words(self, source: object) -> str:
        """Names what woke a Research Analyst.

        Args:
            source (object): The trigger's source, such as "user_message".

        Returns:
            str: Plain words, such as "Message from you".
        """
        key = self._text(source)
        if key in _SOURCE_WORDS:
            return _SOURCE_WORDS[key]
        return f'Woken by {key.replace("_", " ")}'

    def _channel(self, payload: dict[str, Any]) -> EventDescription:
        """Describes a Telegram channel event.

        Args:
            payload (dict[str, Any]): The event's payload.

        Returns:
            EventDescription: The description.
        """
        name = self._text(payload.get('name'))
        if payload.get('action') == 'stranger':
            return self._make(
                f'Telegram: a chat that is not paired wrote ({name}, chat {self._text(payload.get("chat_id"))})',
                self._text(payload.get('text')),
                'warning',
            )
        if payload.get('action') == 'paired':
            return self._make(f'Telegram: paired {name}', '', 'good')
        return self._make(f'Telegram: connected as @{name}', '', 'quiet')

    def _user_request(self, payload: dict[str, Any]) -> EventDescription:
        """Describes a question, plan or permission request from a Research Analyst.

        Args:
            payload (dict[str, Any]): The event's payload, which is the whole request.

        Returns:
            EventDescription: The description.
        """
        content = payload.get('content')
        if not isinstance(content, dict):
            content = {}
        if payload.get('kind') == 'plan':
            return self._make(
                'The Research Analyst presented a plan for your approval',
                self._text(content.get('title')),
                'warning',
            )
        if payload.get('kind') == 'permission':
            return self._make(
                'The Research Analyst needs your permission',
                self._text(content.get('tool_name')),
                'warning',
            )
        return self._make(
            'The Research Analyst asked you a question', '', 'warning'
        )

    def _make(self, title: str, detail: str, tone: str) -> EventDescription:
        """Builds a description.

        Args:
            title (str): The title.
            detail (str): The detail.
            tone (str): The tone.

        Returns:
            EventDescription: The description.
        """
        return EventDescription(title=title, detail=detail, tone=tone)

    def _text(self, value: object) -> str:
        """Turns a payload value into text.

        Args:
            value (object): The value.

        Returns:
            str: The text, or an empty string for a missing value.
        """
        if value is None:
            return ''
        return str(value)

    def _json(self, value: object) -> str:
        """Turns a payload value into indented JSON.

        Args:
            value (object): The value.

        Returns:
            str: The JSON, or an empty string for a missing value or an empty mapping.
        """
        if value is None:
            return ''
        if isinstance(value, dict) and not value:
            return ''
        return json.dumps(value, indent=2, ensure_ascii=False)
