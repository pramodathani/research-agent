"""Routes for creating, retiring and restoring analysts, and for their records.

  GET  /api/analyst-records              every analyst's record, retired ones included, oldest first
  POST /api/analysts                     create an analyst and start it
  POST /api/analysts/{analyst}/retire    stop an analyst and mark it retired; its files stay
  POST /api/analysts/{analyst}/restore   bring a retired analyst back

The records have their own address because /api/analysts/records would be read as an analyst named "records".

Typical usage example:

  application.include_router(RosterRoutes(guard, registry).router())
"""

from typing import Any

import fastapi
import pydantic

from research_agent.analysts import analyst_registry as analyst_registry_module
from research_agent.analysts import analyst_store
from research_agent.configuration import agent_configuration
from research_agent.gateway import access_guard
from research_agent.gateway.routes import route_group


class NewAnalystRequest(pydantic.BaseModel):
    """The body of a new analyst.

    Attributes:
        name: The analyst's name.
        project: What it will work on.
        source: The paper, link or title the project starts from.
        instructions: Anything else it should know or do.
        backend_order: The backends to use, most preferred first, or an empty list for the defaults.
        introduce: Whether to ask it at once to restate the project and propose its first steps.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    name: str = pydantic.Field(min_length=1, max_length=40)
    project: str = pydantic.Field(min_length=1, max_length=4000)
    source: str = pydantic.Field(default='', max_length=2000)
    instructions: str = pydantic.Field(default='', max_length=4000)
    backend_order: list[str] = []
    introduce: bool = True


class RosterRoutes(route_group.RouteGroup):
    """The routes that change which analysts exist."""

    def __init__(
        self,
        guard: access_guard.AccessGuard,
        registry: analyst_registry_module.AnalystRegistry,
    ):
        """Creates the routes.

        Args:
            guard (access_guard.AccessGuard): Checks the access token.
            registry (analyst_registry_module.AnalystRegistry): Creates, retires and restores the analysts.
        """
        super().__init__(guard)
        self._registry = registry

    def _add_routes(self, router: fastapi.APIRouter) -> None:
        """Adds the roster routes.

        Args:
            router (fastapi.APIRouter): The router.
        """
        router.add_api_route(
            '/api/analyst-records', self.list_records, methods=['GET']
        )
        router.add_api_route(
            '/api/analysts',
            self.create,
            methods=['POST'],
            status_code=201,
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/retire',
            self.retire,
            methods=['POST'],
        )
        router.add_api_route(
            '/api/analysts/{analyst_name}/restore',
            self.restore,
            methods=['POST'],
        )

    def list_records(self) -> dict[str, Any]:
        """Every analyst's record.

        Returns:
            dict[str, Any]: The records, oldest first, each with whether the analyst is running now.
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

    async def create(self, request: NewAnalystRequest) -> dict[str, Any]:
        """Creates an analyst and starts it.

        Args:
            request (NewAnalystRequest): The new analyst.

        Returns:
            dict[str, Any]: Its record.

        Raises:
            fastapi.HTTPException: The name is invalid or taken, or a backend is unknown (status 400).
        """
        try:
            analyst = await self._registry.create(
                analyst_store.NewAnalyst(
                    name=request.name,
                    project=request.project,
                    source=request.source,
                    instructions=request.instructions,
                    backend_order=tuple(request.backend_order),
                ),
                introduce=request.introduce,
            )
        except analyst_store.AnalystStoreError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._record_document(self._registry.record(analyst.name))

    async def retire(self, analyst_name: str) -> dict[str, Any]:
        """Retires an analyst.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: Its record, now retired.

        Raises:
            fastapi.HTTPException: There is no such running analyst, or it is the last one (status 400).
        """
        try:
            record = await self._registry.retire(analyst_name)
        except analyst_store.AnalystStoreError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._record_document(record)

    async def restore(self, analyst_name: str) -> dict[str, Any]:
        """Brings a retired analyst back.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: Its record.

        Raises:
            fastapi.HTTPException: There is no such retired analyst (status 400).
        """
        try:
            await self._registry.restore(analyst_name)
        except analyst_store.AnalystStoreError as error:
            raise fastapi.HTTPException(
                status_code=400, detail=str(error)
            ) from error
        return self._record_document(self._registry.record(analyst_name))

    def _record_document(
        self, record: agent_configuration.AnalystConfiguration
    ) -> dict[str, Any]:
        """Turns a record into the JSON the routes answer with.

        Args:
            record (agent_configuration.AnalystConfiguration): The record.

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
