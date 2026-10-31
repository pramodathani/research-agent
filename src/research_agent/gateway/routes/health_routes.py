"""The open health check route, which needs no access token.

It reveals only that the gateway is running and the state of each Research Analyst, so `research-agent doctor` and systemd checks can call it without the token.

Typical usage example:

  application.include_router(HealthRoutes(research_analysts).router())
"""

from collections.abc import Mapping
from typing import Any

import fastapi

from research_agent.runtime import research_analyst_runtime


class HealthRoutes:
    """Builds the /api/health route."""

    def __init__(
        self,
        research_analysts: Mapping[
            str, research_analyst_runtime.ResearchAnalystRuntime
        ],
    ):
        """Creates the routes for a set of Research Analysts.

        Args:
            research_analysts (Mapping[str, research_analyst_runtime.ResearchAnalystRuntime]): The running Research Analysts, keyed by name.
        """
        self._research_analysts = research_analysts

    def router(self) -> fastapi.APIRouter:
        """Builds the router holding the health route.

        Returns:
            fastapi.APIRouter: The router.
        """
        router = fastapi.APIRouter()
        router.add_api_route('/api/health', self.health, methods=['GET'])
        return router

    def health(self) -> dict[str, Any]:
        """Reports that the gateway is running, with each Research Analyst's state.

        Returns:
            dict[str, Any]: The status and a list of Research Analysts with their state and queue length.
        """
        research_analyst_summaries = []
        for research_analyst in self._research_analysts.values():
            research_analyst_summaries.append(
                {
                    'name': research_analyst.name,
                    'state': str(research_analyst.state),
                    'queued': research_analyst.queued_count,
                }
            )
        return {
            'status': 'ok',
            'research_analysts': research_analyst_summaries,
        }
