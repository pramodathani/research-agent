"""Serves the website's visitor report at a private address.

  GET /visitors/{key}/    the visitor report GoAccess wrote

The route does not ask for the access token, because a browser following a link cannot send it; the key in the address stands in for it, as VisitorReport explains. A wrong key and a missing report both answer 404, so the address cannot be probed.

Typical usage example:

  application.include_router(VisitorReportRoutes(report).router())
"""

import fastapi

from research_agent.publishing import visitor_report as visitor_report_module


class VisitorReportRoutes:
    """The visitor report route."""

    def __init__(self, report: visitor_report_module.VisitorReport):
        """Creates the route.

        Args:
            report (visitor_report_module.VisitorReport): The report and its key.
        """
        self._report = report

    def router(self) -> fastapi.APIRouter:
        """Builds the router, without the access token check.

        Returns:
            fastapi.APIRouter: The router.
        """
        router = fastapi.APIRouter()
        router.add_api_route(
            '/visitors/{key}/',
            self.serve,
            methods=[
                'GET',
            ],
            include_in_schema=False,
        )
        return router

    def serve(self, key: str) -> fastapi.responses.FileResponse:
        """Serves the report.

        Args:
            key (str): The key from the address.

        Returns:
            fastapi.responses.FileResponse: The report, never cached, so the latest numbers show on reload.

        Raises:
            fastapi.HTTPException: The key is wrong, or there is no report yet (status 404).
        """
        if not self._report.key_matches(key):
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        if not self._report.report_file.is_file():
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        return fastapi.responses.FileResponse(
            self._report.report_file,
            media_type='text/html',
            headers={
                'Cache-Control': 'no-store',
                'Referrer-Policy': 'no-referrer',
            },
        )
