"""Turns the events worth a phone notification into short messages.

The user chooses which kinds are pushed in research_agent.toml's [telegram] notifications list. Every message starts with the Research Analyst's name, because one chat hears from every Research Analyst.

Typical usage example:

  formatter = NotificationFormatter(['job_results', 'errors'])
  text = formatter.format(event, trigger_source)
"""

from collections.abc import Sequence

from research_agent.runtime import event as event_module
from research_agent.runtime import trigger as trigger_module

_REPORT_SOURCES = (
    trigger_module.TriggerSource.CRON,
    trigger_module.TriggerSource.HEARTBEAT,
    trigger_module.TriggerSource.WEBHOOK,
    trigger_module.TriggerSource.JOB,
)


class NotificationFormatter:
    """Decides which events are pushed and how they read."""

    def __init__(self, notifications: Sequence[str]):
        """Creates the formatter.

        Args:
            notifications (Sequence[str]): The kinds to push, from [telegram] notifications.
        """
        self._notifications = set(notifications)

    def format(
        self,
        published_event: event_module.Event,
        trigger_source: str | None,
        trigger_text: str | None,
    ) -> str | None:
        """Builds the notification for one event.

        Args:
            published_event (event_module.Event): The event.
            trigger_source (str | None): For a text event, what woke the Research Analyst for that turn, or None when unknown.
            trigger_text (str | None): For a text event, the trigger's text, or None when unknown.

        Returns:
            str | None: The message, or None when this event is not pushed.
        """
        kind = published_event.kind
        payload = published_event.payload
        research_analyst = published_event.research_analyst or 'gateway'
        if (
            kind == event_module.EventKind.BACKEND_SWITCH
            and payload.get('from')
            and self._wants('model_switches')
        ):
            return f'{research_analyst}: switched model from {payload.get("from")} to {payload.get("to")}.'
        if kind == event_module.EventKind.CRON_RESULT and self._wants(
            'job_results'
        ):
            return f'{research_analyst}: job {payload.get("name")} finished ({payload.get("outcome")}).\n{payload.get("text", "")}'.strip()
        if kind == event_module.EventKind.TEXT and self._wants(
            'research_analyst_reports'
        ):
            return self._report(
                research_analyst, payload, trigger_source, trigger_text
            )
        if kind == event_module.EventKind.MESSAGE and self._wants('messages'):
            prefix = 'Message from'
            if payload.get('attachments'):
                prefix = 'Picture from'
            if payload.get('urgent'):
                prefix = 'URGENT from'
            return f'{prefix} {research_analyst}:\n{payload.get("text", "")}'.strip()
        if kind == event_module.EventKind.ERROR and self._wants('errors'):
            return f'{research_analyst}: a turn failed: {payload.get("error")}'
        return None

    def wants_daily_summaries(self) -> bool:
        """Says whether the day's summaries are pushed at each rollover.

        Returns:
            bool: True when daily_summaries is in the notifications list.
        """
        return self._wants('daily_summaries')

    def _wants(self, name: str) -> bool:
        """Says whether a kind of notification is switched on.

        Args:
            name (str): The kind.

        Returns:
            bool: True when it is in the notifications list.
        """
        return name in self._notifications

    def _report(
        self,
        research_analyst: str,
        payload: dict,
        trigger_source: str | None,
        trigger_text: str | None,
    ) -> str | None:
        """Describes what a Research Analyst said when it woke on its own, such as at a scheduled check.

        Args:
            research_analyst (str): The Research Analyst.
            payload (dict): The text event's payload.
            trigger_source (str | None): What woke the Research Analyst.
            trigger_text (str | None): The trigger's text.

        Returns:
            str | None: The report, or None for answers to messages, silent heartbeats and commands such as /rollover.
        """
        if trigger_source not in _REPORT_SOURCES or payload.get('silent'):
            return None
        if trigger_text is not None and trigger_text.strip().startswith('/'):
            return None
        return f'{research_analyst} ({trigger_source.replace("_", " ")}):\n{payload.get("text", "")}'
