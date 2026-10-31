"""A reason to wake a Research Analyst and run one turn.

Typical usage example:

  trigger = Trigger.now(TriggerSource.USER_MESSAGE, research_analyst='main', text='How far has the download got?')
"""

import dataclasses
import datetime
import enum
import uuid
from typing import Any, Self

from research_agent.attachments import attachment as attachment_module


class TriggerSource(enum.StrEnum):
    """Where a trigger came from."""

    USER_MESSAGE = 'user_message'
    CRON = 'cron'
    HEARTBEAT = 'heartbeat'
    WEBHOOK = 'webhook'
    ROLLOVER = 'rollover'
    COMPRESSION = 'compression'
    SUBAGENT = 'subagent'
    JOB = 'job'


@dataclasses.dataclass(frozen=True)
class Trigger:
    """One reason to run a turn.

    Attributes:
        trigger_id: A unique identifier, used to match events to the trigger that caused them.
        source: Where the trigger came from.
        research_analyst: The Research Analyst that should handle it.
        text: What the Research Analyst is asked or told.
        created_at: When the trigger was created, in UTC.
        attachments: The pictures and documents the user sent with a message.
        request_id: The Research Analyst's question, plan or permission request this message answers, or None.
    """

    trigger_id: str
    source: TriggerSource
    research_analyst: str
    text: str
    created_at: datetime.datetime
    attachments: tuple[attachment_module.Attachment, ...] = ()
    request_id: str | None = None

    @classmethod
    def now(
        cls,
        source: TriggerSource,
        research_analyst: str,
        text: str,
        attachments: tuple[attachment_module.Attachment, ...] = (),
        request_id: str | None = None,
    ) -> Self:
        """Creates a trigger with a new identifier and the current time.

        Args:
            source (TriggerSource): Where the trigger came from.
            research_analyst (str): The Research Analyst that should handle it.
            text (str): What the Research Analyst is asked or told.
            attachments (tuple[attachment_module.Attachment, ...]): The pictures and documents sent with it.
            request_id (str | None): The request this message answers, or None.

        Returns:
            Trigger: The new trigger.
        """
        return cls(
            trigger_id=uuid.uuid4().hex,
            source=source,
            research_analyst=research_analyst,
            text=text,
            created_at=datetime.datetime.now(datetime.UTC),
            attachments=attachments,
            request_id=request_id,
        )

    def to_json_dictionary(self) -> dict[str, Any]:
        """Converts the trigger to a dictionary that json.dumps can write.

        Returns:
            dict[str, Any]: The trigger's fields, with the time as an ISO 8601 string; attachments only when there are some.
        """
        dictionary = {
            'trigger_id': self.trigger_id,
            'source': str(self.source),
            'research_analyst': self.research_analyst,
            'text': self.text,
            'created_at': self.created_at.isoformat(),
        }
        if self.attachments:
            described = []
            for attachment in self.attachments:
                described.append(attachment.to_json_dictionary())
            dictionary['attachments'] = described
        if self.request_id is not None:
            dictionary['request_id'] = self.request_id
        return dictionary

    @property
    def images(self) -> tuple[attachment_module.Attachment, ...]:
        """The attachments that are pictures."""
        pictures = []
        for attachment in self.attachments:
            if attachment.is_image:
                pictures.append(attachment)
        return tuple(pictures)
