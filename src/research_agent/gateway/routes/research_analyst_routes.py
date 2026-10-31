"""Routes for the Research Analysts: their state, messages, and pause and resume.

  GET  /api/research-analysts                     every Research Analyst's state, models and session
  GET  /api/research-analysts/{research_analyst}              one Research Analyst, with its persona
  GET  /api/research-analysts/{research_analyst}/context      how full the model's context window is, and the Research Analyst's tools
  GET  /api/research-analysts/{research_analyst}/commands     the Research Analyst's slash commands and usable skills, for a command menu
  POST /api/research-analysts/{research_analyst}/messages     queue a message or /command, with uploads named by id; the reply arrives on /ws/events
  POST /api/research-analysts/{research_analyst}/model        try one backend first, optionally with another of its provider's models, or return to the configured order
  POST /api/research-analysts/{research_analyst}/pause        stop asking models until resumed (commands still work)
  POST /api/research-analysts/{research_analyst}/resume       start answering again

Typical usage example:

  application.include_router(ResearchAnalystRoutes(research_analysts, guard, parts, layout).router())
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
from research_agent.runtime import research_analyst_runtime
from research_agent.runtime import trigger as trigger_module
from research_agent.workspace import workspace_layout

_MOST_ATTACHMENTS = 10


class MessageRequest(pydantic.BaseModel):
    """The body of a message sent to a Research Analyst.

    Attributes:
        text: What to tell or ask the Research Analyst; may be empty when files are attached.
        attachment_ids: The uploads to send with it, from POST /api/research-analysts/{research_analyst}/attachments.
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


class ResearchAnalystRoutes(route_group.RouteGroup):
    """The /api/research-analysts routes."""

    def __init__(
        self,
        research_analysts: Mapping[
            str, research_analyst_runtime.ResearchAnalystRuntime
        ],
        guard: access_guard.AccessGuard,
        parts: Mapping[str, gateway_parts.ResearchAnalystParts] | None = None,
        layout: workspace_layout.WorkspaceLayout | None = None,
        attachment_store: attachment_store_module.AttachmentStore | None = None,
        backend_configurations: Mapping[
            str, agent_configuration.BackendConfiguration
        ]
        | None = None,
    ):
        """Creates the routes.

        Args:
            research_analysts (Mapping[str, research_analyst_runtime.ResearchAnalystRuntime]): The running Research Analysts, keyed by name.
            guard (access_guard.AccessGuard): Checks the access token.
            parts (Mapping[str, gateway_parts.ResearchAnalystParts] | None): Each Research Analyst's tools, for the context route, or None.
            layout (workspace_layout.WorkspaceLayout | None): Where the personas are, or None to leave them out.
            attachment_store (attachment_store_module.AttachmentStore | None): Where uploads are kept, or None when messages cannot carry files.
            backend_configurations (Mapping[str, agent_configuration.BackendConfiguration] | None): Each backend's settings, keyed by name, for the model menu, or None to leave them out.
        """
        super().__init__(guard)
        self._research_analysts = research_analysts
        self._parts = parts or {}
        self._layout = layout
        self._attachment_store = attachment_store
        self._backend_configurations = backend_configurations or {}

    def _add_routes(self, router: fastapi.APIRouter) -> None:
        """Adds the Research Analyst routes.

        Args:
            router (fastapi.APIRouter): The router.
        """
        router.add_api_route(
            '/api/research-analysts',
            self.list_research_analysts,
            methods=['GET'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}',
            self.research_analyst,
            methods=['GET'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/context',
            self.context,
            methods=['GET'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/commands',
            self.commands,
            methods=['GET'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/messages',
            self.send_message,
            methods=['POST'],
            status_code=202,
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/model',
            self.choose_model,
            methods=['POST'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/pause',
            self.pause,
            methods=['POST'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/resume',
            self.resume,
            methods=['POST'],
        )

    def list_research_analysts(self) -> dict[str, Any]:
        """Every Research Analyst's state.

        Returns:
            dict[str, Any]: The Research Analysts, in configuration order.
        """
        research_analysts = []
        for research_analyst in self._research_analysts.values():
            research_analysts.append(self._summary(research_analyst))
        return {
            'research_analysts': research_analysts,
        }

    def research_analyst(self, research_analyst_name: str) -> dict[str, Any]:
        """One Research Analyst's state and persona.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: The Research Analyst's state, models, session and Persona.md text.
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        summary = self._summary(research_analyst)
        summary['persona'] = None
        if self._layout is not None:
            persona = self._layout.persona_file(research_analyst_name)
            if persona.is_file():
                summary['persona'] = persona.read_text(encoding='utf-8')
        return summary

    def context(self, research_analyst_name: str) -> dict[str, Any]:
        """How full the Research Analyst's context window is, and which tools it has.

        The snapshot belongs to the backend that answered last. Claude's is measured by Claude Code at the end of each turn; the other backends' are estimated from their conversation when asked.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: The Research Analyst's name, the snapshot or None when there is none yet, and its tool names.
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        usage = research_analyst.turn_runner.context_usage()
        tools = []
        research_analyst_parts = self._parts.get(research_analyst_name)
        if research_analyst_parts is not None:
            tools = research_analyst_parts.tools.tool_names
        return {
            'research_analyst': research_analyst_name,
            'usage': None if usage is None else usage.to_payload(),
            'tools': tools,
        }

    def commands(self, research_analyst_name: str) -> dict[str, Any]:
        """The Research Analyst's slash commands and usable skills.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: The Research Analyst's name and its entries, each with name, usage, description, kind and runs.
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        return {
            'research_analyst': research_analyst_name,
            'commands': research_analyst.command_catalogue(),
        }

    def send_message(
        self,
        research_analyst_name: str,
        message: MessageRequest,
    ) -> dict[str, Any]:
        """Queues a message for a Research Analyst and returns at once.

        Args:
            research_analyst_name (str): The Research Analyst.
            message (MessageRequest): The message.

        Returns:
            dict[str, Any]: The new trigger's identifier, to match it with later events.

        Raises:
            fastapi.HTTPException: There is no such Research Analyst (404), or an attachment is not one of the Research Analyst's uploads (422).
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        trigger = trigger_module.Trigger.now(
            trigger_module.TriggerSource.USER_MESSAGE,
            research_analyst_name,
            message.text.strip(),
            self._attachments(research_analyst_name, message.attachment_ids),
        )
        research_analyst.submit(trigger)
        return {
            'trigger_id': trigger.trigger_id,
        }

    def _attachments(
        self,
        research_analyst_name: str,
        attachment_ids: list[str],
    ) -> tuple[attachment_module.Attachment, ...]:
        """Looks up the uploads a message names.

        Args:
            research_analyst_name (str): The Research Analyst the uploads must belong to.
            attachment_ids (list[str]): Their identifiers.

        Returns:
            tuple[attachment_module.Attachment, ...]: The attachments, in the order named.

        Raises:
            fastapi.HTTPException: Files are named but none can be attached here, or one is not the Research Analyst's upload (422).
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
                    self._attachment_store.find(
                        research_analyst_name, attachment_id
                    )
                )
            except attachment_store_module.AttachmentNotFoundError as error:
                raise fastapi.HTTPException(
                    status_code=422, detail=str(error)
                ) from error
        return tuple(found)

    def choose_model(
        self,
        research_analyst_name: str,
        request: ModelRequest,
    ) -> dict[str, Any]:
        """Tries one backend first from now on, optionally with another of its provider's models, or returns to the configured order, as /model does.

        Args:
            research_analyst_name (str): The Research Analyst.
            request (ModelRequest): The backend to try first and its model, or None for both.

        Returns:
            dict[str, Any]: The Research Analyst's state afterwards.

        Raises:
            fastapi.HTTPException: The Research Analyst has no models (status 409), or no backend of that name, or the backend does not offer that model (status 400).
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        router = research_analyst.turn_runner
        if not isinstance(router, model_router.ModelRouter):
            raise fastapi.HTTPException(
                status_code=409,
                detail='This Research Analyst has no models connected',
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
        return self._summary(research_analyst)

    def pause(self, research_analyst_name: str) -> dict[str, Any]:
        """Pauses a Research Analyst.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: The Research Analyst's state.
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        research_analyst.paused = True
        return self._summary(research_analyst)

    def resume(self, research_analyst_name: str) -> dict[str, Any]:
        """Resumes a Research Analyst.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: The Research Analyst's state.
        """
        research_analyst = self._find(
            self._research_analysts, research_analyst_name, 'research_analyst'
        )
        research_analyst.paused = False
        return self._summary(research_analyst)

    def _summary(
        self, research_analyst: research_analyst_runtime.ResearchAnalystRuntime
    ) -> dict[str, Any]:
        """Describes a Research Analyst's state.

        Args:
            research_analyst (research_analyst_runtime.ResearchAnalystRuntime): The Research Analyst.

        Returns:
            dict[str, Any]: Its name, state, queue, pause, models and session.
        """
        summary = {
            'name': research_analyst.name,
            'state': str(research_analyst.state),
            'paused': research_analyst.paused,
            'queued': research_analyst.queued_count,
            'models': [],
            'preferred_model': None,
            'last_model': None,
            'session_id': None,
            'exchanges': 0,
            'backends': [],
        }
        router = research_analyst.turn_runner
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
