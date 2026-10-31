"""Routes for creating, retiring and restoring Research Analysts, and for their records.

  GET  /api/research-analyst-records              every Research Analyst's record, retired ones included, oldest first
  POST /api/research-analysts                     create a Research Analyst and start it
  POST /api/research-analysts/{research_analyst}/retire    stop a Research Analyst and mark it retired; its files stay
  POST /api/research-analysts/{research_analyst}/restore   bring a retired Research Analyst back

The records have their own address because /api/research-analysts/records would be read as a Research Analyst named "records".

Typical usage example:

  application.include_router(RosterRoutes(guard, registry).router())
"""

from typing import Any

import fastapi
import pydantic

from research_agent.configuration import agent_configuration
from research_agent.gateway import access_guard
from research_agent.gateway.routes import route_group
from research_agent.research_analysts import (
    research_analyst_registry as research_analyst_registry_module,
)
from research_agent.research_analysts import research_analyst_store


class NewResearchAnalystRequest(pydantic.BaseModel):
    """The body of a new Research Analyst.

    Attributes:
        name: The Research Analyst's name.
        project: What it will work on.
        source: The paper, link or title the project starts from.
        instructions: Anything else it should know or do.
        backend_order: The backends to use, most preferred first, or an empty list for the defaults.
        introduce: Whether to ask it at once to restate the project and propose its first steps.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    name: str = pydantic.Field(min_length=1, max_length=200)
    project: str = pydantic.Field(min_length=1, max_length=4000)
    source: str = pydantic.Field(default='', max_length=2000)
    instructions: str = pydantic.Field(default='', max_length=4000)
    backend_order: list[str] = []
    introduce: bool = True


class RosterRoutes(route_group.RouteGroup):
    """The routes that change which Research Analysts exist."""

    def __init__(
        self,
        guard: access_guard.AccessGuard,
        registry: research_analyst_registry_module.ResearchAnalystRegistry,
    ):
        """Creates the routes.

        Args:
            guard (access_guard.AccessGuard): Checks the access token.
            registry (research_analyst_registry_module.ResearchAnalystRegistry): Creates, retires and restores the Research Analysts.
        """
        super().__init__(guard)
        self._registry = registry

    def _add_routes(self, router: fastapi.APIRouter) -> None:
        """Adds the roster routes.

        Args:
            router (fastapi.APIRouter): The router.
        """
        router.add_api_route(
            '/api/research-analyst-records', self.list_records, methods=['GET']
        )
        router.add_api_route(
            '/api/research-analysts',
            self.create,
            methods=['POST'],
            status_code=201,
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/retire',
            self.retire,
            methods=['POST'],
        )
        router.add_api_route(
            '/api/research-analysts/{research_analyst_name}/restore',
            self.restore,
            methods=['POST'],
        )

    def list_records(self) -> dict[str, Any]:
        """Every Research Analyst's record.

        Returns:
            dict[str, Any]: The records, oldest first, each with whether the Research Analyst is running now.
        """
        running = set(self._registry.names())
        records = []
        for record in self._registry.records():
            entry = self._record_document(record)
            entry['running'] = record.name in running
            records.append(entry)
        return {
            'records': records,
        }

    async def create(
        self, request: NewResearchAnalystRequest
    ) -> dict[str, Any]:
        """Creates a Research Analyst and starts it.

        Args:
            request (NewResearchAnalystRequest): The new Research Analyst.

        Returns:
            dict[str, Any]: Its record.

        Raises:
            fastapi.HTTPException: The name is invalid or taken, or a backend is unknown (status 400).
        """
        try:
            research_analyst = await self._registry.create(
                research_analyst_store.NewResearchAnalyst(
                    name=request.name,
                    project=request.project,
                    source=request.source,
                    instructions=request.instructions,
                    backend_order=tuple(request.backend_order),
                ),
                introduce=request.introduce,
            )
        except research_analyst_store.ResearchAnalystStoreError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._record_document(
            self._registry.record(research_analyst.name)
        )

    async def retire(self, research_analyst_name: str) -> dict[str, Any]:
        """Retires a Research Analyst.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: Its record, now retired.

        Raises:
            fastapi.HTTPException: There is no such running Research Analyst, or it is the last one (status 400).
        """
        try:
            record = await self._registry.retire(research_analyst_name)
        except research_analyst_store.ResearchAnalystStoreError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._record_document(record)

    async def restore(self, research_analyst_name: str) -> dict[str, Any]:
        """Brings a retired Research Analyst back.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            dict[str, Any]: Its record.

        Raises:
            fastapi.HTTPException: There is no such retired Research Analyst (status 400).
        """
        try:
            await self._registry.restore(research_analyst_name)
        except research_analyst_store.ResearchAnalystStoreError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._record_document(
            self._registry.record(research_analyst_name)
        )

    def _record_document(
        self, record: agent_configuration.ResearchAnalystConfiguration
    ) -> dict[str, Any]:
        """Turns a record into the JSON the routes answer with.

        Args:
            record (agent_configuration.ResearchAnalystConfiguration): The record.

        Returns:
            dict[str, Any]: Its name, project, source, creation time, retirement and models.
        """
        return {
            'name': record.name,
            'project': record.project,
            'source': record.source,
            'created_at': record.created_at,
            'retired': record.retired,
            'backend_order': list(record.backend_order),
            'stage': record.stage,
        }
