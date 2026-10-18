"""Routes for the analysts: their state, messages, and pause and resume.

  GET  /api/analysts                     every analyst's state, models and session
  GET  /api/analysts/{analyst}              one analyst, with its persona
  GET  /api/analysts/{analyst}/context      how full the model's context window is, and the analyst's tools
  GET  /api/analysts/{analyst}/commands     the analyst's slash commands and usable skills, for a command menu
  POST /api/analysts/{analyst}/messages     queue a message or /command, with uploads named by id; the reply arrives on /ws/events
  POST /api/analysts/{analyst}/model        try one backend first, optionally with another of its provider's models, or return to the configured order
  POST /api/analysts/{analyst}/pause        stop asking models until resumed (commands still work)
  POST /api/analysts/{analyst}/resume       start answering again

Typical usage example:

  application.include_router(AnalystRoutes(analysts, guard, parts, layout).router())
"""

from collections.abc import Mapping
from typing import Any, Self

import fastapi
import pydantic

from research_agent.attachments import attachment as attachment_module
from research_agent.attachments import (
    attachment_store as attachment_store_module,
)
from research_agent.backends import model_router
from research_agent.configuration import agent_configuration
from research_agent.gateway import access_guard
from research_agent.gateway import gateway_parts
from research_agent.gateway.routes import route_group
from research_agent.runtime import analyst_runtime
from research_agent.runtime import trigger as trigger_module
from research_agent.workspace import workspace_layout

_MOST_ATTACHMENTS = 10


class MessageRequest(pydantic.BaseModel):
    """The body of a message sent to an analyst.

    Attributes:
        text: What to tell or ask the analyst; may be empty when files are attached.
        attachment_ids: The uploads to send with it, from POST /api/analysts/{analyst}/attachments.
    """

    text: str = ''
    attachment_ids: list[str] = pydantic.Field(
        default=[], max_length=_MOST_ATTACHMENTS
    )

    @pydantic.model_validator(mode='after')
    def _require_something(self) -> Self:
        """Checks that the message has text or at least one attachment.

        Returns:
            MessageRequest: The message.

        Raises:
            ValueError: The message is empty.
        """
        if not self.text.strip() and not self.attachment_ids:
            raise ValueError('A message needs text or an attached file')
        return self


class ModelRequest(pydantic.BaseModel):
    """The body of a model choice.

    Attributes:
        backend: The backend to try first, or None for the configured order.
        model: Another model of that backend's provider, from its other_models, or None for its configured model.
    """

    backend: str | None = None
    model: str | None = None


class AnalystRoutes(route_group.RouteGroup):
    """The /api/analysts routes."""

    def __init__(
        self,
        analysts: Mapping[str, analyst_runtime.AnalystRuntime],
        guard: access_guard.AccessGuard,
        parts: Mapping[str, gateway_parts.AnalystParts] | None = None,
        layout: workspace_layout.WorkspaceLayout | None = None,
        attachment_store: attachment_store_module.AttachmentStore | None = None,
        backend_configurations: Mapping[
            str, agent_configuration.BackendConfiguration
        ]
        | None = None,
    ):
        """Creates the routes.

        Args:
            analysts (Mapping[str, analyst_runtime.AnalystRuntime]): The running analysts, keyed by name.
            guard (access_guard.AccessGuard): Checks the access token.
            parts (Mapping[str, gateway_parts.AnalystParts] | None): Each analyst's tools, for the context route, or None.
            layout (workspace_layout.WorkspaceLayout | None): Where the personas are, or None to leave them out.
            attachment_store (attachment_store_module.AttachmentStore | None): Where uploads are kept, or None when messages cannot carry files.
            backend_configurations (Mapping[str, agent_configuration.BackendConfiguration] | None): Each backend's settings, keyed by name, for the model menu, or None to leave them out.
        """
        super().__init__(guard)
        self._analysts = analysts
        self._parts = parts or {}
        self._layout = layout
        self._attachment_store = attachment_store
        self._backend_configurations = backend_configurations or {}

    def _add_routes(self, router: fastapi.APIRouter) -> None:
        """Adds the analyst routes.

        Args:
            router (fastapi.APIRouter): The router.
        """
        router.add_api_route(
            '/api/analysts', self.list_analysts, methods=['GET']
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}', self.analyst, methods=['GET']
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/context',
            self.context,
            methods=['GET'],
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/commands',
            self.commands,
            methods=['GET'],
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/messages',
            self.send_message,
            methods=['POST'],
            status_code=202,
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/model',
            self.choose_model,
            methods=['POST'],
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/pause', self.pause, methods=['POST']
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/resume', self.resume, methods=['POST']
        )

    def list_analysts(self) -> dict[str, Any]:
        """Every analyst's state.

        Returns:
            dict[str, Any]: The analysts, in configuration order.
        """
        analysts = []
        for analyst in self._analysts.values():
            analysts.append(self._summary(analyst))
        return {
            'analysts': analysts,
        }

    def analyst(self, analyst_name: str) -> dict[str, Any]:
        """One analyst's state and persona.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's state, models, session and Persona.md text.
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        summary = self._summary(analyst)
        summary['persona'] = None
        if self._layout is not None:
            persona = self._layout.persona_file(analyst_name)
            if persona.is_file():
                summary['persona'] = persona.read_text(encoding='utf-8')
        return summary

    def context(self, analyst_name: str) -> dict[str, Any]:
        """How full the analyst's context window is, and which tools it has.

        The snapshot belongs to the backend that answered last. Claude's is measured by Claude Code at the end of each turn; the other backends' are estimated from their conversation when asked.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's name, the snapshot or None when there is none yet, and its tool names.
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        usage = analyst.turn_runner.context_usage()
        tools = []
        analyst_parts = self._parts.get(analyst_name)
        if analyst_parts is not None:
            tools = analyst_parts.tools.tool_names
        return {
            'analyst': analyst_name,
            'usage': None if usage is None else usage.to_payload(),
            'tools': tools,
        }

    def commands(self, analyst_name: str) -> dict[str, Any]:
        """The analyst's slash commands and usable skills.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's name and its entries, each with name, usage, description, kind and runs.
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        return {
            'analyst': analyst_name,
            'commands': analyst.command_catalogue(),
        }

    def send_message(
        self,
        analyst_name: str,
        message: MessageRequest,
    ) -> dict[str, Any]:
        """Queues a message for an analyst and returns at once.

        Args:
            analyst_name (str): The analyst.
            message (MessageRequest): The message.

        Returns:
            dict[str, Any]: The new trigger's identifier, to match it with later events.

        Raises:
            fastapi.HTTPException: There is no such analyst (404), or an attachment is not one of the analyst's uploads (422).
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        trigger = trigger_module.Trigger.now(
            trigger_module.TriggerSource.USER_MESSAGE,
            analyst_name,
            message.text.strip(),
            self._attachments(analyst_name, message.attachment_ids),
        )
        analyst.submit(trigger)
        return {
            'trigger_id': trigger.trigger_id,
        }

    def _attachments(
        self,
        analyst_name: str,
        attachment_ids: list[str],
    ) -> tuple[attachment_module.Attachment, ...]:
        """Looks up the uploads a message names.

        Args:
            analyst_name (str): The analyst the uploads must belong to.
            attachment_ids (list[str]): Their identifiers.

        Returns:
            tuple[attachment_module.Attachment, ...]: The attachments, in the order named.

        Raises:
            fastapi.HTTPException: Files are named but none can be attached here, or one is not the analyst's upload (422).
        """
        if not attachment_ids:
            return ()
        if self._attachment_store is None:
            raise fastapi.HTTPException(
                status_code=422,
                detail='This gateway takes no attached files',
            )
        found = []
        for attachment_id in attachment_ids:
            try:
                found.append(
                    self._attachment_store.find(analyst_name, attachment_id)
                )
            except attachment_store_module.AttachmentNotFoundError as error:
                raise fastapi.HTTPException(
                    status_code=422, detail=str(error)
                ) from error
        return tuple(found)

    def choose_model(
        self,
        analyst_name: str,
        request: ModelRequest,
    ) -> dict[str, Any]:
        """Tries one backend first from now on, optionally with another of its provider's models, or returns to the configured order, as /model does.

        Args:
            analyst_name (str): The analyst.
            request (ModelRequest): The backend to try first and its model, or None for both.

        Returns:
            dict[str, Any]: The analyst's state afterwards.

        Raises:
            fastapi.HTTPException: The analyst has no models (status 409), or no backend of that name, or the backend does not offer that model (status 400).
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        router = analyst.turn_runner
        if not isinstance(router, model_router.ModelRouter):
            raise fastapi.HTTPException(
                status_code=409, detail='This analyst has no models connected'
            )
        if request.model is not None and request.backend is not None:
            configuration = self._backend_configurations.get(request.backend)
            offered = []
            if configuration is not None:
                offered = [
                    configuration.model,
                    *configuration.other_models,
                ]
            if request.model not in offered:
                raise fastapi.HTTPException(
                    status_code=400,
                    detail=f'Backend {request.backend!r} does not offer the model {request.model!r}; add it to other_models in research_agent.toml',
                )
        try:
            router.choose(request.backend, request.model)
        except ValueError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._summary(analyst)

    def pause(self, analyst_name: str) -> dict[str, Any]:
        """Pauses an analyst.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's state.
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        analyst.paused = True
        return self._summary(analyst)

    def resume(self, analyst_name: str) -> dict[str, Any]:
        """Resumes an analyst.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's state.
        """
        analyst = self._find(self._analysts, analyst_name, 'analyst')
        analyst.paused = False
        return self._summary(analyst)

    def _summary(
        self, analyst: analyst_runtime.AnalystRuntime
    ) -> dict[str, Any]:
        """Describes an analyst's state.

        Args:
            analyst (analyst_runtime.AnalystRuntime): The analyst.

        Returns:
            dict[str, Any]: Its name, state, queue, pause, models and session.
        """
        summary = {
            'name': analyst.name,
            'state': str(analyst.state),
            'paused': analyst.paused,
            'queued': analyst.queued_count,
            'models': [],
            'preferred_model': None,
            'last_model': None,
            'session_id': None,
            'exchanges': 0,
            'backends': [],
        }
        router = analyst.turn_runner
        if isinstance(router, model_router.ModelRouter):
            summary['models'] = router.status_lines()
            summary['preferred_model'] = router.preferred_backend_name
            summary['last_model'] = router.last_backend_name
            summary['session_id'] = router.session_id
            summary['exchanges'] = len(router.exchanges)
            active = router.active_models()
            backends = []
            for backend_name in router.backend_names:
                configuration = self._backend_configurations.get(backend_name)
                entry = {
                    'name': backend_name,
                    'kind': '',
                    'model': '',
                    'active_model': active.get(backend_name),
                    'other_models': [],
                }
                if configuration is not None:
                    entry['kind'] = configuration.kind
                    entry['model'] = configuration.model
                    entry['other_models'] = list(configuration.other_models)
                backends.append(entry)
            summary['backends'] = backends
        return summary
