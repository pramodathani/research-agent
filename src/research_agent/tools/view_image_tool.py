"""The view_image tool: shows the model a picture file, such as a chart it made or one the user sent earlier.

An SVG file, which many charts are, is first drawn as a PNG with rsvg-convert into the Research Analyst's screenshots folder, because models are sent pixels, not drawings.

Typical usage example:

  tool = ViewImageTool(policy)
"""

import asyncio
import shutil
from pathlib import Path

import pydantic

from research_agent.attachments import image_preparer as image_preparer_module
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool


class ViewImageArguments(pydantic.BaseModel):
    """The arguments of view_image.

    Attributes:
        path: The picture; a relative path starts at your Research Analyst folder.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    path: str = pydantic.Field(min_length=1)


class ViewImageTool(tool.Tool):
    """Shows the model a PNG, JPEG, WebP, GIF or SVG file."""

    name = 'view_image'
    description = 'Looks at a picture file (PNG, JPEG, WebP, GIF or SVG) and shows it to you, for example a chart you drew in scratch/, a screenshot you took earlier, or a picture the user sent in an earlier message. A relative path starts at your Research Analyst folder. Models that cannot see pictures get nothing useful from it.'
    arguments_model = ViewImageArguments

    def __init__(
        self,
        policy: path_policy_module.PathPolicy,
        image_preparer: image_preparer_module.ImagePreparer | None = None,
        conversion_directory: Path | None = None,
    ):
        """Creates the tool.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules.
            image_preparer (image_preparer_module.ImagePreparer | None): Checks and resizes pictures; None for a new one.
            conversion_directory (Path | None): Where SVG files are drawn as PNG, or None to refuse SVG files.
        """
        self._policy = policy
        self._conversion_directory = conversion_directory
        self._image_preparer = (
            image_preparer or image_preparer_module.ImagePreparer()
        )

    async def run(self, arguments: ViewImageArguments) -> tool.ToolResult:
        """Loads the picture.

        Args:
            arguments (ViewImageArguments): The picture's path.

        Returns:
            tool.ToolResult: A line naming the picture, with the picture attached, or an error.
        """
        try:
            path = self._policy.readable(arguments.path)
        except path_policy_module.PathRefusedError as error:
            return tool.ToolResult.error(str(error))
        if not path.is_file():
            return tool.ToolResult.error(f'{arguments.path} is not a file.')
        if path.suffix.lower() == '.svg':
            try:
                path = await self._drawn(path)
            except ValueError as error:
                return tool.ToolResult.error(f'{arguments.path}: {error}')
        try:
            await asyncio.to_thread(self._image_preparer.check, path)
        except image_preparer_module.ImageError as error:
            return tool.ToolResult.error(f'{arguments.path}: {error}.')
        image = await asyncio.to_thread(self._image_preparer.prepare, path)
        if image is None:
            return tool.ToolResult.error(f'{arguments.path} could not be read.')
        return tool.ToolResult(
            text=f'This is the picture {arguments.path}.',
            image=image,
            picture_research_analyst_path=self._research_analyst_path(path),
        )

    async def _drawn(self, path: Path) -> Path:
        """Draws an SVG file as a PNG with rsvg-convert.

        Args:
            path (Path): The SVG file.

        Returns:
            Path: The PNG, in the conversion folder.

        Raises:
            ValueError: SVG files cannot be drawn here, or rsvg-convert failed.
        """
        converter = shutil.which('rsvg-convert')
        if self._conversion_directory is None or converter is None:
            raise ValueError(
                'SVG files cannot be drawn here; use screenshot_page instead.'
            )
        self._conversion_directory.mkdir(parents=True, exist_ok=True)
        target = self._conversion_directory / f'{path.stem}.png'
        process = await asyncio.create_subprocess_exec(
            converter,
            '--zoom',
            '2',
            str(path),
            '--output',
            str(target),
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        _, errors = await process.communicate()
        if process.returncode != 0:
            raise ValueError(
                f'rsvg-convert could not draw it: {errors.decode(errors="replace").strip()}'
            )
        return target

    def _research_analyst_path(self, path: Path) -> str | None:
        """The picture's path relative to the Research Analyst folder, for the web page.

        Args:
            path (Path): The resolved picture path.

        Returns:
            str | None: The relative path, or None when the picture is outside the Research Analyst folder.
        """
        if not path.is_relative_to(self._policy.research_analyst_directory):
            return None
        return path.relative_to(
            self._policy.research_analyst_directory
        ).as_posix()
