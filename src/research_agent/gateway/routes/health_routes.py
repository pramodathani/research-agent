"""The open health check route, which needs no access token.

It reveals only that the gateway is running and the state of each analyst, so `research-agent doctor` and systemd checks can call it without the token.

Typical usage example:

  application.include_router(HealthRoutes(analysts).router())
"""

from collections.abc import Mapping
from typing import Any

import fastapi

from research_agent.runtime import analyst_runtime


class HealthRoutes:
    """Builds the /api/health route."""

    def __init__(self, analysts: Mapping[str, analyst_runtime.AnalystRuntime]):
        """Creates the routes for a set of analysts.

        Args:
            analysts (Mapping[str, analyst_runtime.AnalystRuntime]): The running analysts, keyed by name.
        """
        self._analysts = analysts

    def router(self) -> fastapi.APIRouter:
        """Builds the router holding the health route.

        Returns:
            fastapi.APIRouter: The router.
        """
        router = fastapi.APIRouter()
        router.add_api_route('/api/health', self.health, methods=['GET'])
        return router

    def health(self) -> dict[str, Any]:
        """Reports that the gateway is running, with each analyst's state.

        Returns:
            dict[str, Any]: The status and a list of analysts with their state and queue length.
        """
        analyst_summaries = []
        for analyst in self._analysts.values():
            analyst_summaries.append(
                {
                    'name': analyst.name,
                    'state': str(analyst.state),
                    'queued': analyst.queued_count,
                }
            )
        return {
            'status': 'ok',
            'analysts': analyst_summaries,
        }
