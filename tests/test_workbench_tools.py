"""Tests for the workbench tools: find_files, search_text, view_image on SVG, and screenshot_page."""

import asyncio
import shutil
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from research_agent.tools import find_files_tool
from research_agent.tools import local_file_server
from research_agent.tools import path_policy
from research_agent.tools import screenshot_page_tool
from research_agent.tools import search_text_tool
from research_agent.tools import view_image_tool

_SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="#ff8a65"/></svg>'


class _Project:
    """A Research Analyst folder and a project folder holding code, noise and a binary file.

    Attributes:
        research_analyst: The Research Analyst folder.
        project: The project folder.
        policy: The file rules over both.
    """

    def __init__(self, tmp_path: Path):
        """Creates the folders and files.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        self.research_analyst = tmp_path / 'research_analysts' / 'momentum'
        (self.research_analyst / 'scratch').mkdir(parents=True)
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
        self.policy = path_policy.PathPolicy(
            self.research_analyst, [], self.project
        )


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
            conversion_directory=project.research_analyst
            / 'scratch'
            / 'screenshots',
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
            project.research_analyst / 'scratch' / 'screenshots',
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
        assert shown.picture_research_analyst_path.startswith(
            'scratch/screenshots/'
        )
        assert refused.is_error
        assert 'not on this machine' in refused.text


class TestSecretsStayHidden:
    """The search tools and the page server keep to the read rules for every file, not only the folder asked for."""

    def _project_with_secret(self, tmp_path: Path) -> tuple[_Project, Path]:
        """Builds a project whose folder holds a hidden .env and a link to it.

        Args:
            tmp_path (Path): A temporary folder from pytest.

        Returns:
            tuple[_Project, Path]: The project, with a policy that hides the .env, and the .env.
        """
        project = _Project(tmp_path)
        secret = project.project / '.env'
        secret.write_text('SECRET=hunter2\n', encoding='utf-8')
        (project.project / 'link.txt').symlink_to(secret)
        project.policy = path_policy.PathPolicy(
            project.research_analyst,
            [
                secret,
            ],
            project.project,
        )
        return project, secret

    def test_search_tools_skip_hidden_files_and_links_to_them(
        self, tmp_path: Path
    ) -> None:
        """Neither the hidden .env nor a link to it is listed or searched.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        project, _ = self._project_with_secret(tmp_path)
        search = search_text_tool.SearchTextTool(project.policy)
        find = find_files_tool.FindFilesTool(project.policy)

        searched = asyncio.run(
            search.run(search_text_tool.SearchTextArguments(pattern='SECRET'))
        )
        listed = asyncio.run(
            find.run(find_files_tool.FindFilesArguments(pattern='**/*'))
        )

        assert 'hunter2' not in searched.text
        assert '.env' not in listed.text
        assert 'link.txt' not in listed.text
        assert 'src/study.py' in listed.text

    def test_page_server_refuses_hidden_files(self, tmp_path: Path) -> None:
        """The server that shows local pages to Chrome serves the page and refuses the hidden .env.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        project, secret = self._project_with_secret(tmp_path)

        with local_file_server.LocalFileServer(project.policy) as server:
            page = urllib.request.urlopen(
                server.address_of(project.project / 'page.html')
            )
            with pytest.raises(urllib.error.HTTPError) as refused:
                urllib.request.urlopen(server.address_of(secret))

        assert b'Momentum' in page.read()
        assert refused.value.code == 404
