"""The incoming webhook: POST /hooks/wake/<analyst> wakes an analyst with a message.

It lets TradingView alerts, or the user's own scripts, wake an analyst. The body is the message: plain text, or JSON whose "text" or "message" field is used, and anything else as JSON text. The webhook token goes in a `token` query parameter, because TradingView cannot set headers, or in an X-Webhook-Token header. It is a separate token from the gateway's, so pasting it into another service never exposes the token that controls the gateway. Without a webhook token in .env, the route answers 404, as if it did not exist.

Typical usage example:

  application.include_router(WebhookRoutes(analysts, secrets.webhook_token).router())
"""

import hmac
import json
from collections.abc import Mapping
from typing import Any

import fastapi

from research_agent.runtime import analyst_runtime
from research_agent.runtime import trigger as trigger_module

_MAXIMUM_BODY_CHARACTERS = 10000


class WebhookRoutes:
    """Builds the /hooks/wake route."""

    def __init__(
        self,
        analysts: Mapping[str, analyst_runtime.AnalystRuntime],
        token: str,
    ):
        """Creates the routes.

        Args:
            analysts (Mapping[str, analyst_runtime.AnalystRuntime]): The running analysts, keyed by name.
            token (str): The webhook token, or an empty string to switch webhooks off.
        """
        self._analysts = analysts
        self._token = token

    def router(self) -> fastapi.APIRouter:
        """Builds the router.

        Returns:
            fastapi.APIRouter: The router holding the webhook route.
        """
        router = fastapi.APIRouter()
        router.add_api_route(
            '/hooks/wake/{analyst_name}',
            self.wake,
            methods=['POST'],
            status_code=202,
        )
        return router

    async def wake(
        self,
        analyst_name: str,
        request: fastapi.Request,
        token: str = '',
    ) -> dict[str, Any]:
        """Queues the webhook's message for an analyst.

        Args:
            analyst_name (str): The analyst to wake.
            request (fastapi.Request): The request, for its body and headers.
            token (str): The webhook token from the query string, if given there.

        Returns:
            dict[str, Any]: The new trigger's identifier.

        Raises:
            fastapi.HTTPException: Webhooks are off (404), the token is wrong (401), the analyst does not exist (404), or the body is empty (400).
        """
        if not self._token:
            raise fastapi.HTTPException(status_code=404, detail='Not Found')
        presented = token or request.headers.get('x-webhook-token', '')
        if not hmac.compare_digest(presented.encode(), self._token.encode()):
            raise fastapi.HTTPException(
                status_code=401, detail='Wrong webhook token'
            )
        analyst = self._analysts.get(analyst_name)
        if analyst is None:
            raise fastapi.HTTPException(
                status_code=404, detail=f'No analyst named {analyst_name!r}'
            )
        text = self._message((await request.body()).decode(errors='replace'))
        if not text:
            raise fastapi.HTTPException(
                status_code=400, detail='The message is empty'
            )
        trigger = trigger_module.Trigger.now(
            trigger_module.TriggerSource.WEBHOOK,
            analyst_name,
            '\n'.join(
                [
                    '[Webhook message. It came from outside research-agent, from whoever holds the webhook token, such as a TradingView alert; check it against your rules and strategies before acting on it.]',
                    text,
                ]
            ),
        )
        analyst.submit(trigger)
        return {
            'trigger_id': trigger.trigger_id,
        }

    def _message(self, body: str) -> str:
        """Takes the message out of the body.

        Args:
            body (str): The request body.

        Returns:
            str: The "text" or "message" field of a JSON object, otherwise the body itself, cut to 10,000 characters.
        """
        text = body.strip()
        try:
            data = json.loads(text)
        except ValueError:
            data = None
        if isinstance(data, dict):
            for key in ('text', 'message'):
                if isinstance(data.get(key), str):
                    text = data[key].strip()
                    break
        return text[:_MAXIMUM_BODY_CHARACTERS]
