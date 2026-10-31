"""The screenshot_page tool: renders one of the Research Analyst's own pages in headless Chrome and shows it the picture.

A Research Analyst builds charts and a companion site for each study and must check how they look, as Claude Code did for the Jegadeesh and Titman site with headless Chrome screenshots. The browser tools cannot do this, because their address guard refuses local addresses so that web pages cannot reach the machine's services. This tool opens only local things: an HTML or SVG file the Research Analyst may read, or a page on 127.0.0.1 or localhost, such as a preview server started with job_start. The page may still load scripts and fonts from the internet, as the companion sites do.

Each call starts a fresh headless Chrome and closes it afterwards, so no state is shared with the Research Analyst's own browser. A local file is not opened as a file:// address but served by local_file_server, which applies the Research Analyst's read rules to every file the page asks for, because Chrome runs outside the sandbox and a page the Research Analyst wrote could otherwise embed a hidden file.

Typical usage example:

  tool = ScreenshotPageTool(policy, screenshots_directory)
"""

import asyncio
import datetime
import urllib.parse
import zoneinfo
from pathlib import Path

import playwright.async_api
import pydantic

from research_agent.attachments import image_preparer as image_preparer_module
from research_agent.tools import local_file_server
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

_LOCAL_HOSTS = (
    '127.0.0.1',
    'localhost',
    '::1',
)
_PAGE_TIMEOUT_MILLISECONDS = 30000
_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')


class ScreenshotPageArguments(pydantic.BaseModel):
    """The arguments of screenshot_page.

    Attributes:
        target: A local HTML or SVG file, or an address on 127.0.0.1 or localhost.
        width: The window's width in pixels; about 400 shows a phone's view.
        height: The window's height in pixels.
        full_page: Whether to capture the whole page rather than the first screen.
        wait_seconds: How long to wait after loading, for charts that draw themselves.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    target: str = pydantic.Field(min_length=1)
    width: int = pydantic.Field(default=1280, ge=320, le=2560)
    height: int = pydantic.Field(default=900, ge=320, le=4000)
    full_page: bool = False
    wait_seconds: float = pydantic.Field(default=1.0, ge=0, le=20)


class ScreenshotPageTool(tool.Tool):
    """Takes a picture of a local page."""

    name = 'screenshot_page'
    description = 'Opens one of your own pages in a fresh headless Chrome and shows you a picture of it, so you can check a chart, a report or a companion site as a reader would see it. The target is an HTML or SVG file you may read (an absolute path, or one relative to your Research Analyst folder) or an address on 127.0.0.1 or localhost, such as a preview server you started with job_start. Internet addresses are refused; use the browser tools for those. Set width to about 400 to see the phone layout, and full_page to capture everything below the first screen.'
    arguments_model = ScreenshotPageArguments

    def __init__(
        self,
        policy: path_policy_module.PathPolicy,
        screenshots_directory: Path,
        image_preparer: image_preparer_module.ImagePreparer | None = None,
    ):
        """Creates the tool.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's file rules.
            screenshots_directory (Path): Where the pictures are saved, inside the Research Analyst's scratch folder.
            image_preparer (image_preparer_module.ImagePreparer | None): Resizes pictures for the model; None for a new one.
        """
        self._policy = policy
        self._screenshots_directory = screenshots_directory
        self._image_preparer = (
            image_preparer or image_preparer_module.ImagePreparer()
        )

    async def run(self, arguments: ScreenshotPageArguments) -> tool.ToolResult:
        """Renders the page and returns the picture.

        Args:
            arguments (ScreenshotPageArguments): The target and the window.

        Returns:
            tool.ToolResult: A line naming the picture, with the picture attached, or why it could not be taken.
        """
        try:
            local_file = self._local_file(arguments.target)
        except (ValueError, path_policy_module.PathRefusedError) as error:
            return tool.ToolResult.error(str(error))
        self._screenshots_directory.mkdir(parents=True, exist_ok=True)
        moment = datetime.datetime.now(_INDIA).strftime('%Y%m%d-%H%M%S-%f')
        picture = self._screenshots_directory / f'page-{moment}.png'
        try:
            if local_file is None:
                await self._capture(arguments.target, picture, arguments)
            else:
                with local_file_server.LocalFileServer(self._policy) as server:
                    await self._capture(
                        server.address_of(local_file), picture, arguments
                    )
        except playwright.async_api.Error as error:
            return tool.ToolResult.error(
                f'Chrome could not show {arguments.target}: {error.message}'
            )
        image = await asyncio.to_thread(self._image_preparer.prepare, picture)
        if image is None:
            return tool.ToolResult.error('The picture could not be read.')
        relative = None
        if picture.is_relative_to(self._policy.research_analyst_directory):
            relative = picture.relative_to(
                self._policy.research_analyst_directory
            ).as_posix()
        return tool.ToolResult(
            text=f'This is {arguments.target} at {arguments.width} pixels wide, saved as {picture}.',
            image=image,
            picture_research_analyst_path=relative,
        )

    def _local_file(self, target: str) -> Path | None:
        """Checks the target: a local address, or a file the Research Analyst may read.

        Args:
            target (str): A local file or a local address.

        Returns:
            Path | None: The resolved file, or None when the target is a local address.

        Raises:
            ValueError: The address is not local, or the file does not exist.
            PathRefusedError: The file may not be read.
        """
        if target.startswith(('http://', 'https://')):
            host = urllib.parse.urlsplit(target).hostname
            if host not in _LOCAL_HOSTS:
                raise ValueError(
                    f'{target} is not on this machine; screenshot_page opens only local files and 127.0.0.1 or localhost addresses.'
                )
            return None
        path = self._policy.readable(target)
        if not path.is_file():
            raise ValueError(f'{target} is not a file.')
        return path

    async def _capture(
        self,
        address: str,
        picture: Path,
        arguments: ScreenshotPageArguments,
    ) -> None:
        """Opens the page in a fresh headless Chrome and saves its picture.

        Args:
            address (str): The address to open.
            picture (Path): Where to save the PNG.
            arguments (ScreenshotPageArguments): The window and how long to wait.
        """
        async with playwright.async_api.async_playwright() as driver:
            browser = await driver.chromium.launch(
                channel='chrome',
                headless=True,
            )
            try:
                page = await browser.new_page(
                    viewport={
                        'width': arguments.width,
                        'height': arguments.height,
                    },
                )
                await page.goto(
                    address,
                    wait_until='networkidle',
                    timeout=_PAGE_TIMEOUT_MILLISECONDS,
                )
                await asyncio.sleep(arguments.wait_seconds)
                await page.screenshot(
                    path=str(picture),
                    full_page=arguments.full_page,
                )
            finally:
                await browser.close()
