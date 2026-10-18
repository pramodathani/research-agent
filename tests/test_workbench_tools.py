"""Tests for the workbench tools: find_files, search_text, view_image on SVG, and screenshot_page."""

import asyncio
import shutil
from pathlib import Path

import pytest

from research_agent.tools import find_files_tool
from research_agent.tools import path_policy
from research_agent.tools import screenshot_page_tool
from research_agent.tools import search_text_tool
from research_agent.tools import view_image_tool

_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="#ff8a65"/></svg>'


class _Project:
    """An analyst folder and a project folder holding code, noise and a binary file.

    Attributes:
        analyst: The analyst folder.
        project: The project folder.
        policy: The file rules over both.
    """

    def __init__(self, tmp_path: Path):
        """Creates the folders and files.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        self.analyst = tmp_path / 'analysts' / 'momentum'
        (self.analyst / 'scratch').mkdir(parents=True)
        self.project = tmp_path / 'projects' / 'momentum'
        (self.project / 'src').mkdir(parents=True)
        (self.project / 'src' / 'study.py').write_text(
            'def run_study():\n    return 1\n', encoding='utf-8'
        )
        (self.project / '.venv' / 'lib').mkdir(parents=True)
        (self.project / '.venv' / 'lib' / 'noise.py').write_text(
            'def run_study():\n    pass\n', encoding='utf-8'
        )
        (self.project / 'data.bin').write_bytes(b'\0\0run_study\0')
        (self.project / 'chart.svg').write_text(_SVG, encoding='utf-8')
        (self.project / 'page.html').write_text(
            '<html><body style="background:#1e2129"><h1 style="color:white">Momentum</h1></body></html>',
            encoding='utf-8',
        )
        self.policy = path_policy.PathPolicy(self.analyst, [], self.project)


class TestCodeSearch:
    """find_files and search_text look in the project folder and skip noise."""

    def test_find_files_skips_noise_folders(self, tmp_path: Path) -> None:
        """A Python file in src is found; one in .venv is not.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        project = _Project(tmp_path)
        tool = find_files_tool.FindFilesTool(project.policy)

        result = asyncio.run(
            tool.run(find_files_tool.FindFilesArguments(pattern='**/*.py'))
        )

        assert 'src/study.py' in result.text
        assert '.venv' not in result.text

    def test_search_text_reports_lines_and_skips_binary(
        self, tmp_path: Path
    ) -> None:
        """A match is reported as path:line; .venv and binary files are skipped; a bad pattern is explained.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        project = _Project(tmp_path)
        tool = search_text_tool.SearchTextTool(project.policy)

        found = asyncio.run(
            tool.run(search_text_tool.SearchTextArguments(pattern='run_study'))
        )
        bad = asyncio.run(
            tool.run(search_text_tool.SearchTextArguments(pattern='(unclosed'))
        )

        assert 'src/study.py:1: def run_study():' in found.text
        assert '.venv' not in found.text
        assert 'data.bin' not in found.text
        assert bad.is_error
        assert 'regular expression' in bad.text


class TestPictures:
    """view_image draws SVG files, and screenshot_page shows local pages only."""

    @pytest.mark.skipif(
        shutil.which('rsvg-convert') is None,
        reason='rsvg-convert is not installed',
    )
    def test_svg_is_drawn_and_shown(self, tmp_path: Path) -> None:
        """An SVG chart in the project folder comes back as a picture.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        project = _Project(tmp_path)
        tool = view_image_tool.ViewImageTool(
            project.policy,
            conversion_directory=project.analyst / 'scratch' / 'screenshots',
        )

        result = asyncio.run(
            tool.run(
                view_image_tool.ViewImageArguments(
                    path=str(project.project / 'chart.svg')
                )
            )
        )

        assert not result.is_error
        assert result.image is not None

    @pytest.mark.skipif(
        shutil.which('google-chrome') is None,
        reason='Google Chrome is not installed',
    )
    def test_local_page_is_shown_and_internet_is_refused(
        self, tmp_path: Path
    ) -> None:
        """A local HTML file is photographed at a phone's width; an internet address is refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        project = _Project(tmp_path)
        tool = screenshot_page_tool.ScreenshotPageTool(
            project.policy,
            project.analyst / 'scratch' / 'screenshots',
        )

        shown = asyncio.run(
            tool.run(
                screenshot_page_tool.ScreenshotPageArguments(
                    target=str(project.project / 'page.html'),
                    width=400,
                    wait_seconds=0,
                )
            )
        )
        refused = asyncio.run(
            tool.run(
                screenshot_page_tool.ScreenshotPageArguments(
                    target='https://example.com/'
                )
            )
        )

        assert not shown.is_error
        assert shown.image is not None
        assert shown.picture_analyst_path.startswith('scratch/screenshots/')
        assert refused.is_error
        assert 'not on this machine' in refused.text
