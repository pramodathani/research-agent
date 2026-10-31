"""Routes for research projects and their stages.

  GET  /api/projects                     the ten stages, and every project analyst's stage, history and waiting gate card
  POST /api/projects/{analyst}/stage     put a project in any stage, as the user may at any time

Typical usage example:

  application.include_router(ProjectRoutes(guard, registry, keeper, store).router())
"""

from typing import Any

import fastapi
import pydantic

from research_agent.analysts import analyst_registry as analyst_registry_module
from research_agent.analysts import project_stage_keeper as keeper_module
from research_agent.analysts import project_stages
from research_agent.configuration import agent_configuration
from research_agent.gateway import access_guard
from research_agent.gateway.routes import route_group
from research_agent.publishing import site_previews as site_previews_module
from research_agent.requests import (
    user_request_store as user_request_store_module,
)
from research_agent.tools import complete_stage_tool


class StageRequest(pydantic.BaseModel):
    """The body of a stage change.

    Attributes:
        stage: The stage's short name, such as "data".
        reason: Why, which the history keeps, or an empty string.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    stage: str = pydantic.Field(min_length=1, max_length=40)
    reason: str = pydantic.Field(default='', max_length=2000)


class ProjectRoutes(route_group.RouteGroup):
    """The project routes."""

    def __init__(
        self,
        guard: access_guard.AccessGuard,
        registry: analyst_registry_module.AnalystRegistry,
        keeper: keeper_module.ProjectStageKeeper,
        requests: user_request_store_module.UserRequestStore,
        previews: site_previews_module.SitePreviews | None = None,
    ):
        """Creates the routes.

        Args:
            guard (access_guard.AccessGuard): Checks the access token.
            registry (analyst_registry_module.AnalystRegistry): The analysts and their records.
            keeper (keeper_module.ProjectStageKeeper): Keeps each project's stage.
            requests (user_request_store_module.UserRequestStore): The requests, to find waiting gate cards.
            previews (site_previews_module.SitePreviews | None): The site previews, whose addresses the projects show, or None.
        """
        super().__init__(guard)
        self._registry = registry
        self._keeper = keeper
        self._requests = requests
        self._previews = previews
        self._stages = project_stages.ProjectStages()

    def _add_routes(self, router: fastapi.APIRouter) -> None:
        """Adds the project routes.

        Args:
            router (fastapi.APIRouter): The router.
        """
        router.add_api_route(
            '/api/projects', self.list_projects, methods=['GET']
        )
        router.add_api_route(
            '/api/projects/{analyst_name}/stage',
            self.set_stage,
            methods=['POST'],
        )

    def list_projects(self) -> dict[str, Any]:
        """The stages and every project.

        Returns:
            dict[str, Any]: stages, each with name, title, summary, gate and work_kind; and projects, oldest first, for every analyst with a stage, retired ones included.
        """
        stages = []
        for stage in self._stages.all():
            stages.append(
                {
                    'name': stage.name,
                    'title': stage.title,
                    'summary': stage.summary,
                    'gate': stage.gate,
                    'work_kind': stage.work_kind,
                }
            )
        waiting = self._waiting_gate_cards()
        running = set(self._registry.names())
        projects = []
        for record in self._registry.records():
            if record.stage is None:
                continue
            projects.append(self._project_document(record, running, waiting))
        return {
            'stages': stages,
            'projects': projects,
        }

    def set_stage(
        self, analyst_name: str, request: StageRequest
    ) -> dict[str, Any]:
        """Puts a project in a stage.

        Args:
            analyst_name (str): The analyst.
            request (StageRequest): The stage and the reason.

        Returns:
            dict[str, Any]: The project afterwards.

        Raises:
            fastapi.HTTPException: No such analyst (status 404), or no such stage (status 400).
        """
        if self._registry.record(analyst_name) is None:
            raise fastapi.HTTPException(
                status_code=404, detail=f'No analyst named {analyst_name!r}'
            )
        try:
            self._keeper.set_stage(analyst_name, request.stage, request.reason)
        except keeper_module.StageError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._project_document(
            self._registry.record(analyst_name),
            set(self._registry.names()),
            self._waiting_gate_cards(),
        )

    def _project_document(
        self,
        record: agent_configuration.AnalystConfiguration,
        running: set[str],
        waiting: dict[str, str],
    ) -> dict[str, Any]:
        """Describes one project.

        Args:
            record (agent_configuration.AnalystConfiguration): The analyst's record.
            running (set[str]): The names of the running analysts.
            waiting (dict[str, str]): Waiting gate cards' request ids, keyed by analyst.

        Returns:
            dict[str, Any]: analyst, project, source, retired, running, stage, stage_title, position, gate, stage_started_at, tradeable (True, False or None before the analyst decided), waiting_gate_request (a request id or None), history, and preview_path (the site preview's address or None).
        """
        stage = self._keeper.stage(record.name)
        return {
            'analyst': record.name,
            'project': record.project,
            'source': record.source,
            'retired': record.retired,
            'running': record.name in running,
            'stage': record.stage,
            'stage_title': None if stage is None else stage.title,
            'position': None
            if stage is None
            else self._stages.position(stage.name),
            'gate': False if stage is None else stage.gate,
            'stage_started_at': record.stage_started_at,
            'tradeable': record.tradeable,
            'waiting_gate_request': waiting.get(record.name),
            'history': self._keeper.history(record.name),
            'preview_path': self._preview_path(record.name),
        }

    def _preview_path(self, analyst_name: str) -> str | None:
        """The address of the project's site preview.

        Args:
            analyst_name (str): The analyst.

        Returns:
            str | None: The address on the gateway, or None when the analyst has not set up a preview.
        """
        if (
            self._previews is None
            or self._previews.folder(analyst_name) is None
        ):
            return None
        return self._previews.path(analyst_name)

    def _waiting_gate_cards(self) -> dict[str, str]:
        """Finds the gate cards still waiting for the user.

        Returns:
            dict[str, str]: Each waiting card's request id, keyed by analyst.
        """
        waiting = {}
        for request in self._requests.pending():
            if request.content.get(complete_stage_tool.GATE_KEY) is not None:
                waiting[request.analyst] = request.request_id
        return waiting
