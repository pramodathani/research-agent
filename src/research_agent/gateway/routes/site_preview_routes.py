"""Serves each Research Analyst's study site at a private address, so the user can look at it from the phone before it is published.

  GET /preview/{research_analyst}/{key}/{path}    a file of the Research Analyst's site folder; index.html for a folder

These routes do not ask for the access token, because a browser following a link cannot send it; the key in the address stands in for it, as SitePreviews explains. A wrong key and a missing file both answer 404, so an address cannot be probed.

Typical usage example:

  application.include_router(SitePreviewRoutes(previews).router())
"""

import fastapi

from research_agent.publishing import site_previews as site_previews_module


class SitePreviewRoutes:
    """The site preview route."""

    def __init__(self, previews: site_previews_module.SitePreviews):
        """Creates the route.

        Args:
            previews (site_previews_module.SitePreviews): The previews and their keys.
        """
        self._previews = previews

    def router(self) -> fastapi.APIRouter:
        """Builds the router, without the access token check.

        Returns:
            fastapi.APIRouter: The router.
        """
        router = fastapi.APIRouter()
        router.add_api_route(
            '/preview/{research_analyst_name}/{key}/{path:path}',
            self.serve,
            methods=[
                'GET',
            ],
            include_in_schema=False,
        )
        return router

    def serve(
        self, research_analyst_name: str, key: str, path: str
    ) -> fastapi.responses.FileResponse:
        """Serves one file of a site.

        Args:
            research_analyst_name (str): The Research Analyst.
            key (str): The key from the address.
            path (str): The file's path inside the site folder, or an empty string for index.html.

        Returns:
            fastapi.responses.FileResponse: The file, never cached, so a rebuilt site shows at once.

        Raises:
            fastapi.HTTPException: The key is wrong, the Research Analyst has no site folder, or there is no such file inside it (status 404).
        """
        if not self._previews.key_matches(research_analyst_name, key):
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        folder = self._previews.folder(research_analyst_name)
        if folder is None:
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        root = folder.resolve()
        candidate = (root / path).resolve()
        if candidate.is_dir():
            candidate = candidate / 'index.html'
        if not candidate.is_relative_to(root) or not candidate.is_file():
            raise fastapi.HTTPException(status_code=404, detail='Not found')
        return fastapi.responses.FileResponse(
            candidate,
            headers={
                'Cache-Control': 'no-store',
            },
        )
