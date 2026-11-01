"""Serves the website's visitor reports at private addresses.

  GET /visitors/{key}/           the visitor report for the whole website
  GET /visitors/{key}/{page}/    the visitor report for one page, such as home or one study

The routes do not ask for the access token, because a browser following a link cannot send it; the key in the address stands in for it, as VisitorReport explains. A wrong key, a page name that is not plain, and a missing report all answer 404, so the addresses cannot be probed.

Typical usage example:

  application.include_router(VisitorReportRoutes(report).router())
"""

from pathlib import Path

import fastapi

from research_agent.publishing import visitor_report as visitor_report_module


class VisitorReportRoutes:
    """The visitor report routes."""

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
        router.add_api_route(
            '/visitors/{key}/{page}/',
            self.serve_page,
            methods=[
                'GET',
            ],
            include_in_schema=False,
        )
        return router

    def serve(self, key: str) -> fastapi.responses.FileResponse:
        """Serves the report for the whole website.

        Args:
            key (str): The key from the address.

        Returns:
            fastapi.responses.FileResponse: The report, never cached, so the latest numbers show on reload.

        Raises:
            fastapi.HTTPException: The key is wrong, or there is no report yet (status 404).
        """
        if not self._report.key_matches(key):
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        return self._respond(self._report.report_file)

    def serve_page(self, key: str, page: str) -> fastapi.responses.FileResponse:
        """Serves the report for one page of the website.

        Args:
            key (str): The key from the address.
            page (str): The page's name from the address, such as home or a study's folder name.

        Returns:
            fastapi.responses.FileResponse: The page's report, never cached.

        Raises:
            fastapi.HTTPException: The key is wrong, the page name is not plain, or the page has no report (status 404).
        """
        if not self._report.key_matches(key):
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        page_file = self._report.page_file(page)
        if page_file is None:
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        return self._respond(page_file)

    def _respond(self, report_file: Path) -> fastapi.responses.FileResponse:
        """Answers with a report file.

        Args:
            report_file (Path): The report to send.

        Returns:
            fastapi.responses.FileResponse: The report, never cached, and without a referrer if it links out.

        Raises:
            fastapi.HTTPException: The report does not exist yet (status 404).
        """
        if not report_file.is_file():
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        return fastapi.responses.FileResponse(
            report_file,
            media_type='text/html',
            headers={
                'Cache-Control': 'no-store',
                'Referrer-Policy': 'no-referrer',
            },
        )
