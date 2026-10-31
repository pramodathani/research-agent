"""Tests for the paper tools: read_paper, view_paper_page and search_papers."""

import asyncio
import json
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest

from research_agent.tools import path_policy
from research_agent.tools import read_paper_tool
from research_agent.tools import search_papers_tool
from research_agent.tools import view_paper_page_tool

_PAGE = '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200"><rect width="400" height="200" fill="white"/><text x="20" y="60" font-size="20">{words}</text></svg>'

_needs_poppler = pytest.mark.skipif(
    shutil.which('pdftotext') is None
    or shutil.which('pdftoppm') is None
    or shutil.which('rsvg-convert') is None,
    reason='poppler-utils or rsvg-convert is not installed',
)


class _Paper:
    """A two-page PDF in a project folder, a hidden PDF beside it, and the read rules over them.

    Attributes:
        research_analyst: The Research Analyst folder.
        paper: The readable PDF.
        hidden: A PDF the rules hide.
        policy: The read rules.
    """

    def __init__(self, tmp_path: Path):
        """Draws the PDFs.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        self.research_analyst = tmp_path / 'research_analysts' / 'momentum'
        (self.research_analyst / 'scratch').mkdir(parents=True)
        project = tmp_path / 'projects' / 'momentum'
        (project / 'paper').mkdir(parents=True)
        pages = []
        for number, words in enumerate(
            (
                'Returns to Buying Winners',
                'Table I Winners minus losers',
            ),
            start=1,
        ):
            page = tmp_path / f'page{number}.svg'
            page.write_text(_PAGE.format(words=words), encoding='utf-8')
            pages.append(str(page))
        self.paper = project / 'paper' / 'jt93.pdf'
        subprocess.run(
            [
                'rsvg-convert',
                '--format',
                'pdf',
                *pages,
                '--output',
                str(self.paper),
            ],
            check=True,
        )
        self.hidden = project / 'paper' / 'private.pdf'
        shutil.copy(self.paper, self.hidden)
        self.policy = path_policy.PathPolicy(
            self.research_analyst,
            [
                self.hidden,
            ],
            project,
        )


@_needs_poppler
class TestReadingPapers:
    """read_paper gives page-numbered text, and view_paper_page draws a page."""

    def test_pages_are_read_with_their_numbers(self, tmp_path: Path) -> None:
        """Both pages come back under their markers, a range reads one page, and a hidden PDF is refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        paper = _Paper(tmp_path)
        tool = read_paper_tool.ReadPaperTool(paper.policy)

        whole = asyncio.run(
            tool.run(read_paper_tool.ReadPaperArguments(path=str(paper.paper)))
        )
        second = asyncio.run(
            tool.run(
                read_paper_tool.ReadPaperArguments(
                    path=str(paper.paper), first_page=2, last_page=2
                )
            )
        )
        hidden = asyncio.run(
            tool.run(read_paper_tool.ReadPaperArguments(path=str(paper.hidden)))
        )

        assert '2 pages; reading from page 1.' in whole.text
        assert '----- page 1 -----' in whole.text
        assert 'Returns to Buying Winners' in whole.text
        assert 'Table I' in whole.text
        assert '----- page 1 -----' not in second.text
        assert 'Table I' in second.text
        assert hidden.is_error

    def test_long_reading_says_where_to_continue(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """When the pages exceed the length limit, the answer stops after a whole page and names the next.

        Args:
            tmp_path (Path): A temporary folder from pytest.
            monkeypatch (pytest.MonkeyPatch): Shrinks the length limit for this test.
        """
        monkeypatch.setattr(read_paper_tool, '_MOST_CHARACTERS', 80)
        paper = _Paper(tmp_path)
        tool = read_paper_tool.ReadPaperTool(paper.policy)

        result = asyncio.run(
            tool.run(read_paper_tool.ReadPaperArguments(path=str(paper.paper)))
        )

        assert 'Returns to Buying Winners' in result.text
        assert 'continue with first_page=2' in result.text

    def test_page_is_drawn(self, tmp_path: Path) -> None:
        """Page 2 comes back as a picture saved in the screenshots folder; a page past the end is an error.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        paper = _Paper(tmp_path)
        tool = view_paper_page_tool.ViewPaperPageTool(
            paper.policy, paper.research_analyst / 'scratch' / 'screenshots'
        )

        drawn = asyncio.run(
            tool.run(
                view_paper_page_tool.ViewPaperPageArguments(
                    path=str(paper.paper), page=2
                )
            )
        )
        missing = asyncio.run(
            tool.run(
                view_paper_page_tool.ViewPaperPageArguments(
                    path=str(paper.paper), page=9
                )
            )
        )

        assert drawn.image is not None
        assert (
            drawn.picture_research_analyst_path
            == 'scratch/screenshots/jt93-page-2.png'
        )
        assert missing.is_error


class TestSearchingPapers:
    """search_papers asks SearXNG's science category and writes each paper in a few lines."""

    def test_papers_are_listed_with_authors_and_journal(self) -> None:
        """A result with authors, a journal and a DOI is written in full and labelled as outside data."""
        asked = []

        def handler(request: httpx.Request) -> httpx.Response:
            """Answers like SearXNG.

            Args:
                request (httpx.Request): The request.

            Returns:
                httpx.Response: One paper.
            """
            asked.append(request.url.params['categories'])
            return httpx.Response(
                200,
                text=json.dumps(
                    {
                        'results': [
                            {
                                'title': 'Returns to Buying Winners and Selling Losers',
                                'url': 'https://doi.org/10.1111/j.1540-6261.1993.tb04702.x',
                                'publishedDate': '1993-03-01T00:00:00',
                                'authors': [
                                    'Narasimhan Jegadeesh',
                                    'Sheridan Titman',
                                ],
                                'journal': 'The Journal of Finance',
                                'doi': '10.1111/j.1540-6261.1993.tb04702.x',
                                'engines': [
                                    'semantic scholar',
                                ],
                                'content': 'This paper documents that strategies which buy stocks that have performed well in the past generate significant positive returns.',
                            },
                        ],
                    }
                ),
            )

        tool = search_papers_tool.SearchPapersTool(
            'http://searxng.test', transport=httpx.MockTransport(handler)
        )

        result = asyncio.run(
            tool.run(
                search_papers_tool.SearchPapersArguments(
                    query='Jegadeesh Titman momentum'
                )
            )
        )

        assert asked == [
            'science',
        ]
        assert '1. Returns to Buying Winners and Selling Losers' in result.text
        assert (
            'Narasimhan Jegadeesh, Sheridan Titman · 1993 · The Journal of Finance'
            in result.text
        )
        assert 'from semantic scholar' in result.text
        assert 'a paper search for' in result.text
