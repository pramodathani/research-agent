"""Tests for the user's own website: installing studies, the publish_site tool and the visitor report's address."""

import asyncio
import json
from pathlib import Path

import fastapi
import fastapi.testclient
import pydantic
import pytest

from research_agent.configuration import agent_configuration
from research_agent.gateway.routes import visitor_report_routes
from research_agent.publishing import github_client
from research_agent.publishing import published_website
from research_agent.publishing import secret_scanner
from research_agent.publishing import stage_requirement
from research_agent.publishing import visitor_report
from research_agent.research_analysts import project_stage_keeper
from research_agent.research_analysts import research_analyst_store
from research_agent.runtime import event_bus as event_bus_module
from research_agent.tools import publish_site_tool
from research_agent.tools import tool
from research_agent.workspace import workspace_layout

_REPOSITORY = 'Research-Paper-Momentum-India'
_FAKE_TOKEN = 'ghp_' + 'a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8'


class _StandInGitHubClient(github_client.GitHubClient):
    """A GitHub client that answers from fixed values instead of running gh.

    Attributes:
        repository: The repository's name, or None for a study with no repository.
        repository_visibility: What visibility reports.
        homepages: Each homepage set, as (repository, address).
    """

    def __init__(self):
        """Creates the client for a public repository."""
        super().__init__('pramodathani')
        self.repository = _REPOSITORY
        self.repository_visibility = 'public'
        self.homepages = []

    async def origin_repository(self, project_directory: Path) -> str | None:
        """Names the stand-in repository.

        Args:
            project_directory (Path): The study's folder.

        Returns:
            str | None: The repository's name, or None.
        """
        del project_directory
        return self.repository

    async def visibility(self, name: str) -> str:
        """Reports the stand-in visibility.

        Args:
            name (str): The repository's name.

        Returns:
            str: The visibility set on the client.
        """
        del name
        return self.repository_visibility

    async def set_homepage(self, name: str, address: str) -> None:
        """Records the homepage instead of setting it.

        Args:
            name (str): The repository's name.
            address (str): The homepage.
        """
        self.homepages.append((name, address))


class _Setup:
    """A workspace with one Research Analyst, its project's site, the website and the tool.

    Attributes:
        keeper: The stage keeper.
        site: The study's site folder.
        website: The website.
        client: The stand-in GitHub client.
        tool: The publish_site tool.
        arguments: The tool's arguments for the site folder.
    """

    def __init__(self, root: Path):
        """Creates everything in a temporary folder.

        Args:
            root (Path): A temporary folder.
        """
        layout = workspace_layout.WorkspaceLayout(root / 'workspace')
        defaults = agent_configuration.ResearchAnalystsConfiguration()
        store = research_analyst_store.ResearchAnalystStore(layout, defaults)
        store.create(
            research_analyst_store.NewResearchAnalyst(
                name='momentum',
                project='A study',
            )
        )
        self.keeper = project_stage_keeper.ProjectStageKeeper(
            store,
            layout,
            event_bus_module.EventBus(),
            defaults,
            {},
        )
        project = layout.project_directory('momentum')
        self.site = project / 'src' / 'momentum' / 'site'
        (self.site / 'data').mkdir(parents=True)
        (self.site / 'index.html').write_text(
            '<html><head><title>Momentum in India</title><meta name="description" content="Winners keep winning."></head><body>First</body></html>',
            encoding='utf-8',
        )
        (self.site / 'data' / 'snapshot.json').write_text(
            '{"months": 120}', encoding='utf-8'
        )
        self.website = published_website.PublishedWebsite(
            layout.website_directory,
            agent_configuration.WebsiteConfiguration(),
        )
        self.client = _StandInGitHubClient()
        self.tool = publish_site_tool.PublishSiteTool(
            self.website,
            self.client,
            secret_scanner.SecretScanner(),
            stage_requirement.StageRequirement(self.keeper),
            project,
            'momentum',
        )
        self.arguments = publish_site_tool.PublishSiteArguments(
            site_folder=str(self.site)
        )

    def details(self) -> str:
        """Asks the tool for its approval card's details.

        Returns:
            str: The details.
        """
        return asyncio.run(self.tool.approval_details(self.arguments))

    def publish(self) -> tool.ToolResult:
        """Runs the tool.

        Returns:
            tool.ToolResult: Its result.
        """
        return asyncio.run(self.tool.run(self.arguments))


class TestPublishedWebsite:
    """Studies are installed whole, listed on the home page and replaced in place."""

    def test_study_names_come_from_repository_names(
        self, tmp_path: Path
    ) -> None:
        """The prefix is dropped and the rest lower-cased; odd names are refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        website = published_website.PublishedWebsite(
            tmp_path, agent_configuration.WebsiteConfiguration()
        )

        name = website.study_name('Research-Paper-Betting-Against-Beta-India')

        assert name == 'betting-against-beta-india'
        assert (
            website.paper_address(name)
            == 'https://tradingmachine.co.in/papers/betting-against-beta-india/'
        )
        with pytest.raises(published_website.WebsiteError):
            website.study_name('Research-Paper-Two..Dots')

    def test_install_lists_the_study_and_replaces_it_in_place(
        self, tmp_path: Path
    ) -> None:
        """A second install replaces the files, keeps the first date and leaves no staging behind.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        website = setup.website

        staged = website.stage('momentum-india', setup.site)
        website.install(
            'momentum-india', staged, 'https://github.com/x/y', 'momentum'
        )
        first_entry = website.paper_entry('momentum-india')
        (setup.site / 'index.html').write_text(
            '<title>Momentum in India, second edition</title>Second',
            encoding='utf-8',
        )
        (setup.site / 'data' / 'snapshot.json').unlink()
        staged = website.stage('momentum-india', setup.site)
        website.install(
            'momentum-india', staged, 'https://github.com/x/y', 'momentum'
        )
        home = (website.public_directory / 'index.html').read_text(
            encoding='utf-8'
        )
        paper = website.papers_directory / 'momentum-india'

        assert first_entry['title'] == 'Momentum in India'
        assert first_entry['description'] == 'Winners keep winning.'
        assert 'Second' in (paper / 'index.html').read_text(encoding='utf-8')
        assert not (paper / 'data' / 'snapshot.json').exists()
        assert 'Momentum in India, second edition' in home
        assert 'href="papers/momentum-india/"' in home
        assert (website.public_directory / 'style.css').is_file()
        assert (
            website.paper_entry('momentum-india')['first_published']
            == (first_entry['first_published'])
        )
        assert website.published_address('momentum') == (
            'https://tradingmachine.co.in/papers/momentum-india/'
        )
        assert website.paper_count() == 1
        assert (
            list((tmp_path / 'workspace' / 'website' / 'staging').iterdir())
            == []
        )

    def test_titles_are_escaped_on_the_home_page(self, tmp_path: Path) -> None:
        """Markup in a page's title is shown as text, not run.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        (setup.site / 'index.html').write_text(
            '<title>A &lt;script&gt;alert(1)&lt;/script&gt; study</title>',
            encoding='utf-8',
        )

        staged = setup.website.stage('momentum-india', setup.site)
        setup.website.install(
            'momentum-india', staged, 'https://github.com/x/y', 'momentum'
        )
        home = (setup.website.public_directory / 'index.html').read_text(
            encoding='utf-8'
        )

        assert '<script>' not in home
        assert '&lt;script&gt;' in home

    def test_profile_links_are_listed_in_order_and_escaped(
        self, tmp_path: Path
    ) -> None:
        """Each profile becomes a chip in the configured order, and markup in a name is shown as text.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        configuration = agent_configuration.WebsiteConfiguration(
            profile_links=[
                agent_configuration.WebsiteLink(
                    name='GitHub',
                    address='https://github.com/pramodathani',
                ),
                agent_configuration.WebsiteLink(
                    name='<b>ORCID</b>',
                    address='https://orcid.org/0009-0002-0270-7045',
                ),
            ]
        )
        website = published_website.PublishedWebsite(tmp_path, configuration)

        website.write_home_page()
        home = (website.public_directory / 'index.html').read_text(
            encoding='utf-8'
        )

        assert home.index('github.com/pramodathani') < home.index('orcid.org')
        assert 'rel="me noopener"' in home
        assert '&lt;b&gt;ORCID&lt;/b&gt;' in home
        assert '<b>ORCID</b>' not in home

    def test_profile_link_addresses_must_be_https(self) -> None:
        """A profile address that is not https is refused when the settings are read."""
        with pytest.raises(pydantic.ValidationError):
            agent_configuration.WebsiteLink(
                name='GitHub', address='javascript:alert(1)'
            )


class TestPublishSiteTool:
    """publish_site waits for the gate and a public repository, refuses unsafe files, and publishes on approval."""

    def test_waits_for_the_publish_gate(self, tmp_path: Path) -> None:
        """Before the Publish gate is passed the card is refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'publish', '')

        with pytest.raises(tool.ApprovalRefusedError, match='Publish gate'):
            setup.details()

    def test_needs_a_public_repository(self, tmp_path: Path) -> None:
        """A private repository or none at all is refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'handoff', '')
        setup.client.repository_visibility = 'private'

        with pytest.raises(
            tool.ApprovalRefusedError, match='github_make_public'
        ):
            setup.details()
        setup.client.repository = None
        with pytest.raises(
            tool.ApprovalRefusedError, match='no GitHub repository'
        ):
            setup.details()

    def test_refuses_links_secrets_and_credential_files(
        self, tmp_path: Path
    ) -> None:
        """A link, a token in a script and a .env file are each named, and nothing is published.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'handoff', '')
        (setup.site / 'outside').symlink_to(tmp_path)
        (setup.site / 'app.js').write_text(
            f'const token = "{_FAKE_TOKEN}";', encoding='utf-8'
        )
        (setup.site / '.env').write_text('A=1', encoding='utf-8')

        with pytest.raises(tool.ApprovalRefusedError) as refusal:
            setup.details()
        result = setup.publish()

        assert 'outside is a link' in str(refusal.value)
        assert 'a GitHub token, in app.js' in str(refusal.value)
        assert '.env, a file that usually holds credentials' in str(
            refusal.value
        )
        assert _FAKE_TOKEN not in str(refusal.value)
        assert result.is_error
        assert not setup.website.papers_directory.exists()

    def test_publishes_after_the_gate_and_sets_the_homepage(
        self, tmp_path: Path
    ) -> None:
        """After the gate the card describes the publish, and the run puts the site live and links the repository to it.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'handoff', '')
        address = 'https://tradingmachine.co.in/papers/momentum-india/'

        details = setup.details()
        result = setup.publish()
        register = json.loads(
            (tmp_path / 'workspace' / 'website' / 'papers.json').read_text(
                encoding='utf-8'
            )
        )

        assert '2 files' in details
        assert address in details
        assert 'first version' in details
        assert not result.is_error, result.text
        assert address in result.text
        assert (
            setup.website.papers_directory
            / 'momentum-india'
            / 'data'
            / 'snapshot.json'
        ).is_file()
        assert setup.client.homepages == [
            (_REPOSITORY, address),
        ]
        assert register[0]['research_analyst'] == 'momentum'
        assert 'replaces the version' in setup.details()


class TestVisitorReport:
    """The visitor report is served only at its keyed address."""

    def test_route_serves_with_the_key_only(self, tmp_path: Path) -> None:
        """The right key serves the report; a wrong key gets 404, and so does a missing report.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        report_file = tmp_path / 'report' / 'index.html'
        report = visitor_report.VisitorReport(report_file, 'the-access-token')
        application = fastapi.FastAPI()
        application.include_router(
            visitor_report_routes.VisitorReportRoutes(report).router()
        )
        client = fastapi.testclient.TestClient(application)

        before = client.get(report.path())
        report_file.parent.mkdir()
        report_file.write_text('<h1>Visitors</h1>', encoding='utf-8')
        page = client.get(report.path())
        wrong = client.get('/visitors/' + '0' * 32 + '/')

        assert report.updated_at() is not None
        assert before.status_code == 404
        assert page.status_code == 200
        assert 'Visitors' in page.text
        assert page.headers['cache-control'] == 'no-store'
        assert wrong.status_code == 404
        assert (
            report.key()
            != visitor_report.VisitorReport(report_file, 'another-token').key()
        )

    def test_page_route_serves_plain_page_names_with_the_key_only(
        self,
        tmp_path: Path,
    ) -> None:
        """A page's report is served under the report's key; a wrong key, an odd name and a missing page get 404.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        report_file = tmp_path / 'report' / 'index.html'
        report = visitor_report.VisitorReport(report_file, 'the-access-token')
        pages_folder = tmp_path / 'report' / 'pages'
        pages_folder.mkdir(parents=True)
        page_name = 'jegadeesh-titman-momentum-india'
        (pages_folder / f'{page_name}.html').write_text(
            '<h1>Visitors to one paper</h1>',
            encoding='utf-8',
        )
        application = fastapi.FastAPI()
        application.include_router(
            visitor_report_routes.VisitorReportRoutes(report).router()
        )
        client = fastapi.testclient.TestClient(application)

        page = client.get(f'{report.path()}{page_name}/')
        wrong_key = client.get('/visitors/' + '0' * 32 + f'/{page_name}/')
        missing = client.get(f'{report.path()}home/')
        odd_name = client.get(f'{report.path()}..%2Findex/')
        upper_case = client.get(f'{report.path()}Home/')

        assert page.status_code == 200
        assert 'one paper' in page.text
        assert page.headers['cache-control'] == 'no-store'
        assert wrong_key.status_code == 404
        assert missing.status_code == 404
        assert odd_name.status_code == 404
        assert upper_case.status_code == 404

    def test_page_file_accepts_only_plain_names(self, tmp_path: Path) -> None:
        """Page names are lower-case letters, digits and single hyphens, so they cannot leave the pages folder.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        report_file = tmp_path / 'report' / 'index.html'
        report = visitor_report.VisitorReport(report_file, 'the-access-token')

        home = report.page_file('home')

        assert home == tmp_path / 'report' / 'pages' / 'home.html'
        assert report.page_file('../index') is None
        assert report.page_file('a--b') is None
        assert report.page_file('-home') is None
        assert report.page_file('') is None
        assert report.page_file('a' * 201) is None
