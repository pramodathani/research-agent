"""The view_paper_page tool: shows one page of a PDF as a picture.

A paper's results are in its tables and figures, and text extraction can scramble a table's columns or lose a chart entirely. Looking at the page itself lets the Research Analyst copy numbers exactly as printed, as the Jegadeesh and Titman study did when it typed in the paper's Table I. The page is drawn with pdftoppm into the Research Analyst's screenshots folder. The tool runs in the gateway, so the PDF must pass the Research Analyst's read rules first.

Typical usage example:

  tool = ViewPaperPageTool(policy, screenshots_directory)
"""

import asyncio
import shutil
from pathlib import Path

import pydantic

from research_agent.attachments import image_preparer as image_preparer_module
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool


class ViewPaperPageArguments(pydantic.BaseModel):
    """The arguments of view_paper_page.

    Attributes:
        path: The PDF; a relative path starts at your Research Analyst folder.
        page: The page to show.
        resolution: Dots per inch; raise it for small print.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    path: str = pydantic.Field(min_length=1)
    page: int = pydantic.Field(ge=1)
    resolution: int = pydantic.Field(default=130, ge=60, le=300)


class ViewPaperPageTool(tool.Tool):
    """Shows a PDF page."""

    name = 'view_paper_page'
    description = "Shows one page of a PDF as a picture, so you can read a table or figure exactly as printed when read_paper's text scrambles it. Raise resolution for small print."
    arguments_model = ViewPaperPageArguments

    def __init__(
        self,
        policy: path_policy_module.PathPolicy,
        screenshots_directory: Path,
        image_preparer: image_preparer_module.ImagePreparer | None = None,
    ):
        """Creates the tool.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules.
            screenshots_directory (Path): Where the pages are drawn, inside the Research Analyst's scratch folder.
            image_preparer (image_preparer_module.ImagePreparer | None): Resizes pictures for the model; None for a new one.
        """
        self._policy = policy
        self._screenshots_directory = screenshots_directory
        self._image_preparer = (
            image_preparer or image_preparer_module.ImagePreparer()
        )

    async def run(self, arguments: ViewPaperPageArguments) -> tool.ToolResult:
        """Draws the page and returns the picture.

        Args:
            arguments (ViewPaperPageArguments): The PDF, page and resolution.

        Returns:
            tool.ToolResult: A line naming the page, with the picture attached, or why it could not be drawn.
        """
        if shutil.which('pdftoppm') is None:
            return tool.ToolResult.error(
                'pdftoppm is not installed; the user can install poppler-utils.'
            )
        try:
            path = self._policy.readable(arguments.path)
        except path_policy_module.PathRefusedError as error:
            return tool.ToolResult.error(str(error))
        if not path.is_file():
            return tool.ToolResult.error(f'{arguments.path} is not a file.')
        self._screenshots_directory.mkdir(parents=True, exist_ok=True)
        stem = (
            self._screenshots_directory / f'{path.stem}-page-{arguments.page}'
        )
        process = await asyncio.create_subprocess_exec(
            'pdftoppm',
            '-png',
            '-r',
            str(arguments.resolution),
            '-f',
            str(arguments.page),
            '-l',
            str(arguments.page),
            '-singlefile',
            str(path),
            str(stem),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, errors = await process.communicate()
        picture = stem.with_suffix('.png')
        if process.returncode != 0 or not picture.is_file():
            return tool.ToolResult.error(
                f'Page {arguments.page} of {arguments.path} could not be drawn: {errors.decode(errors="replace").strip() or "no such page"}'
            )
        image = await asyncio.to_thread(self._image_preparer.prepare, picture)
        if image is None:
            return tool.ToolResult.error('The page picture could not be read.')
        relative = None
        if picture.is_relative_to(self._policy.research_analyst_directory):
            relative = picture.relative_to(
                self._policy.research_analyst_directory
            ).as_posix()
        return tool.ToolResult(
            text=f'This is page {arguments.page} of {arguments.path}.',
            image=image,
            picture_research_analyst_path=relative,
        )
