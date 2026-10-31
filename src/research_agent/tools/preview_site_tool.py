"""The preview_site tool: has the gateway serve the study's site at a private address the user can open on the phone.

Typical usage example:

  tool = PreviewSiteTool(previews, project_directory, 'momentum', 'http://127.0.0.1:8140')
"""

from pathlib import Path

import pydantic

from research_agent.publishing import site_previews as site_previews_module
from research_agent.tools import tool


class PreviewSiteArguments(pydantic.BaseModel):
    """The arguments of preview_site.

    Attributes:
        site_folder: The absolute path of the folder holding the site's index.html, inside your project, such as <project>/src/<package>/site.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    site_folder: str = pydantic.Field(min_length=1)


class PreviewSiteTool(tool.Tool):
    """Serves the study's site for the user to look at."""

    name = 'preview_site'
    description = "Has the gateway serve your study's static site at a private address, so the user can open it from the Projects page on their phone or computer before it is published. Give the folder holding index.html. The preview always shows the folder as it is now, so rebuild and the user just reloads. Nothing leaves the machine. Check the site yourself with screenshot_page."
    arguments_model = PreviewSiteArguments

    def __init__(
        self,
        previews: site_previews_module.SitePreviews,
        project_directory: Path,
        research_analyst_name: str,
        gateway_address: str,
    ):
        """Creates the tool.

        Args:
            previews (site_previews_module.SitePreviews): The previews and their keys.
            project_directory (Path): The Research Analyst's project folder.
            research_analyst_name (str): The Research Analyst.
            gateway_address (str): The gateway's own address, such as http://127.0.0.1:8140.
        """
        self._previews = previews
        self._project_directory = project_directory.resolve()
        self._research_analyst_name = research_analyst_name
        self._gateway_address = gateway_address.rstrip('/')

    async def run(self, arguments: PreviewSiteArguments) -> tool.ToolResult:
        """Sets the preview's folder.

        Args:
            arguments (PreviewSiteArguments): The site folder.

        Returns:
            tool.ToolResult: Where the preview is, or why the folder cannot be served.
        """
        folder = Path(arguments.site_folder).expanduser().resolve()
        if not folder.is_relative_to(self._project_directory):
            return tool.ToolResult.error(
                f'{arguments.site_folder} is not inside your project folder {self._project_directory}'
            )
        if not (folder / 'index.html').is_file():
            return tool.ToolResult.error(f'{folder} has no index.html')
        self._previews.set_folder(self._research_analyst_name, folder)
        address = self._gateway_address + self._previews.path(
            self._research_analyst_name
        )
        return tool.ToolResult.success(
            f'The site in {folder} is served at {address} on this computer. The user opens it from the Projects page, which links to it from their phone too. Only people with the link can open it, and nothing leaves the machine.'
        )
