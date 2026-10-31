"""Tests for taking a study off the machine: the secret scanner, GitHub pushes, stage requirements, site previews and the trading-agent hand-off."""

import asyncio
import subprocess
from pathlib import Path

import fastapi
import fastapi.testclient
import pytest

from research_agent.configuration import agent_configuration
from research_agent.gateway.routes import site_preview_routes
from research_agent.journal import secret_redactor
from research_agent.publishing import github_client
from research_agent.publishing import handoff_package_checker
from research_agent.publishing import push_preview
from research_agent.publishing import secret_scanner
from research_agent.publishing import site_previews
from research_agent.publishing import stage_requirement
from research_agent.research_analysts import project_stage_keeper
from research_agent.research_analysts import research_analyst_store
from research_agent.runtime import event_bus as event_bus_module
from research_agent.scheduling import cron_job_store
from research_agent.tools import check_handoff_package_tool
from research_agent.tools import github_create_repository_tool
from research_agent.tools import github_push_tool
from research_agent.tools import install_into_trading_agent_tool
from research_agent.tools import path_policy
from research_agent.tools import tool
from research_agent.workspace import workspace_layout

_FAKE_TOKEN = 'ghp_' + 'a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8'


class _LocalGitHubClient(github_client.GitHubClient):
    """A GitHub client whose origin is a local bare repository standing in for GitHub."""

    async def origin_repository(self, project_directory: Path) -> str | None:
        """Names the stand-in repository whenever origin is set.

        Args:
            project_directory (Path): The study's folder.

        Returns:
            str | None: "study" when the folder has an origin remote, else None.
        """
        outcome = await self.run_git(
            project_directory, ['remote', 'get-url', 'origin']
        )
        if outcome.exit_status != 0:
            return None
        return 'study'

    async def visibility(self, name: str) -> str:
        """Says the stand-in repository is private.

        Args:
            name (str): The repository's name.

        Returns:
            str: "private".
        """
        del name
        return 'private'


class _Study:
    """A study repository with one commit and a local bare origin.

    Attributes:
        folder: The study's folder.
        origin: The bare repository standing in for GitHub.
    """

    def __init__(self, root: Path):
        """Creates the study and its origin.

        Args:
            root (Path): A temporary folder.
        """
        self.folder = root / 'study'
        self.origin = root / 'origin.git'
        self.folder.mkdir()
        self._git('init', '-q', '-b', 'main')
        self._git('config', 'user.email', 'test@example.com')
        self._git('config', 'user.name', 'Test')
        subprocess.run(
            ['git', 'init', '-q', '--bare', str(self.origin)], check=True
        )
        self._git('remote', 'add', 'origin', str(self.origin))
        self.commit('README.md', '# Study\n', 'Start the study')

    def commit(self, name: str, text: str, message: str) -> str:
        """Writes a file and commits it.

        Args:
            name (str): The file's path in the study.
            text (str): Its text.
            message (str): The commit message.

        Returns:
            str: The new commit's hash.
        """
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        self._git('add', name)
        self._git('commit', '-q', '-m', message)
        return self._git('rev-parse', 'HEAD').strip()

    def _git(self, *arguments: str) -> str:
        """Runs git in the study.

        Args:
            *arguments (str): git's arguments.

        Returns:
            str: Its output.
        """
        return subprocess.run(
            ['git', '-C', str(self.folder), *arguments],
            check=True,
            capture_output=True,
            text=True,
        ).stdout


class TestSecretScanner:
    """Secrets are named by kind, never shown."""

    def test_finds_shapes_known_values_and_credential_files(self) -> None:
        """A GitHub token, a known secret value and a .env file are found; the findings do not contain the secrets."""
        scanner = secret_scanner.SecretScanner(
            secret_redactor.SecretRedactor(['my-own-gateway-secret'])
        )

        findings = scanner.scan_text(
            f'token = {_FAKE_TOKEN}\nkey my-own-gateway-secret', 'test'
        )
        files = scanner.scan_file_names(
            [
                'src/app.py',
                '.env',
                '.env.example',
                'keys/id_rsa',
            ]
        )

        assert any('GitHub token' in finding for finding in findings)
        assert any('own secret values' in finding for finding in findings)
        assert _FAKE_TOKEN not in ' '.join(findings)
        assert files == [
            '.env, a file that usually holds credentials',
            'keys/id_rsa, a file that usually holds credentials',
        ]

    def test_ordinary_code_is_clean(self) -> None:
        """Code that passes a token variable around is not a finding."""
        scanner = secret_scanner.SecretScanner()

        findings = scanner.scan_text(
            'client = Client(token=self._token)\nsecret = read_secret()',
            'code',
        )

        assert findings == []


class TestStudyRepositoryNames:
    """Every study repository's name and description carry the Research Paper prefix."""

    def test_prefix_is_added_once(self) -> None:
        """A bare name gets the prefix, and a name that has it in another letter case gets it written the standard way."""
        client = github_client.GitHubClient('pramodathani')
        assert (
            client.study_repository_name('Betting-Against-Beta-India')
            == 'Research-Paper-Betting-Against-Beta-India'
        )
        assert (
            client.study_repository_name(
                'research-paper-Betting-Against-Beta-India'
            )
            == 'Research-Paper-Betting-Against-Beta-India'
        )
        assert (
            client.study_description('Betting against beta for India')
            == 'Research Paper - Betting against beta for India'
        )
        assert (
            client.study_description(
                'Research Paper - Betting against beta for India'
            )
            == 'Research Paper - Betting against beta for India'
        )

    def test_approval_card_shows_the_prefixed_name(
        self, tmp_path: Path
    ) -> None:
        """The approval card names the repository and description with their prefixes.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        study.commit('README.md', 'A study\n', 'Start the study')
        subprocess.run(
            [
                'git',
                'remote',
                'remove',
                'origin',
            ],
            cwd=study.folder,
            check=False,
            capture_output=True,
        )
        create = github_create_repository_tool.GitHubCreateRepositoryTool(
            _LocalGitHubClient('pramodathani'), study.folder
        )
        arguments = (
            github_create_repository_tool.GitHubCreateRepositoryArguments(
                name='Betting-Against-Beta-India',
                description='Betting against beta for Indian shares',
            )
        )
        details = asyncio.run(create.approval_details(arguments))
        assert (
            'https://github.com/pramodathani/Research-Paper-Betting-Against-Beta-India'
            in details
        )
        assert (
            '"Research Paper - Betting against beta for Indian shares"'
            in details
        )


class TestGitHubPush:
    """github_push shows what a push sends and pushes exactly the named commit."""

    def _tool(self, study: _Study) -> github_push_tool.GitHubPushTool:
        """Builds the tool for a study.

        Args:
            study (_Study): The study.

        Returns:
            github_push_tool.GitHubPushTool: The tool.
        """
        client = _LocalGitHubClient('pramodathani')
        preview = push_preview.PushPreview(
            client, secret_scanner.SecretScanner()
        )
        return github_push_tool.GitHubPushTool(client, preview, study.folder)

    def test_push_lists_commits_and_sends_the_named_commit(
        self, tmp_path: Path
    ) -> None:
        """The card lists both commits; running the call puts the named commit on origin's main.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        tip = study.commit('src/model.py', 'VALUE = 1\n', 'Add the model')
        push = self._tool(study)
        arguments = github_push_tool.GitHubPushArguments(
            branch='main', commit=tip[:12]
        )

        details = asyncio.run(push.approval_details(arguments))
        result = asyncio.run(push.run(arguments))
        on_origin = subprocess.run(
            ['git', '-C', str(study.origin), 'rev-parse', 'main'],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

        assert '2 new commits' in details
        assert 'Add the model' in details
        assert '`src/model.py`' in details
        assert not result.is_error, result.text
        assert on_origin == tip

    def test_push_with_a_secret_or_a_stale_commit_is_refused(
        self, tmp_path: Path
    ) -> None:
        """A token committed and then deleted is still found, and a commit that is not the tip is refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        study = _Study(tmp_path)
        first = study.commit('config.py', f'TOKEN = "{_FAKE_TOKEN}"\n', 'Oops')
        tip = study.commit('config.py', 'TOKEN = None\n', 'Remove the token')
        push = self._tool(study)

        with pytest.raises(tool.ApprovalRefusedError, match='GitHub token'):
            asyncio.run(
                push.approval_details(
                    github_push_tool.GitHubPushArguments(commit=tip)
                )
            )
        with pytest.raises(tool.ApprovalRefusedError, match='not the tip'):
            asyncio.run(
                push.approval_details(
                    github_push_tool.GitHubPushArguments(commit=first)
                )
            )


class _ProjectSetup:
    """A workspace with one project Research Analyst and its stage keeper.

    Attributes:
        layout: The workspace layout.
        keeper: The stage keeper.
        requirement: The stage requirement.
    """

    def __init__(self, root: Path):
        """Creates the workspace.

        Args:
            root (Path): A temporary folder.
        """
        self.layout = workspace_layout.WorkspaceLayout(root / 'workspace')
        defaults = agent_configuration.ResearchAnalystsConfiguration()
        store = research_analyst_store.ResearchAnalystStore(
            self.layout, defaults
        )
        store.create(
            research_analyst_store.NewResearchAnalyst(
                name='momentum', project='A study'
            )
        )
        self.keeper = project_stage_keeper.ProjectStageKeeper(
            store,
            self.layout,
            event_bus_module.EventBus(),
            defaults,
            {},
        )
        self.requirement = stage_requirement.StageRequirement(self.keeper)


class TestStageRequirementAndUpkeep:
    """Gated actions wait for their gate, and Upkeep schedules the monthly refresh."""

    def test_actions_wait_for_their_gate(self, tmp_path: Path) -> None:
        """Making a repository public is refused at Publish and allowed at Hand-off.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _ProjectSetup(tmp_path)
        setup.keeper.set_stage('momentum', 'publish', '')

        with pytest.raises(tool.ApprovalRefusedError, match='Publish gate'):
            setup.requirement.require_past('momentum', 'publish', 'publish')
        setup.keeper.set_stage('momentum', 'handoff', '')
        setup.requirement.require_past('momentum', 'publish', 'publish')

    def test_entering_upkeep_adds_one_monthly_job(self, tmp_path: Path) -> None:
        """Upkeep adds the monthly job once, however often it is entered.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _ProjectSetup(tmp_path)

        setup.keeper.set_stage('momentum', 'upkeep', '')
        setup.keeper.set_stage('momentum', 'results', '')
        setup.keeper.set_stage('momentum', 'upkeep', '')
        jobs = cron_job_store.CronJobStore(
            setup.layout.cron_directory('momentum')
        ).jobs()

        assert [job.name for job in jobs] == ['Monthly upkeep']
        assert jobs[0].schedule == '0 9 2 * *'
        assert jobs[0].text.startswith('[Monthly upkeep]')


class TestSitePreviews:
    """The preview route serves only the chosen folder, only with the right key."""

    def test_route_serves_with_the_key_only(self, tmp_path: Path) -> None:
        """The right key serves index.html and a data file; a wrong key and an escape attempt get 404.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path / 'workspace')
        layout.research_analyst_directory('momentum').mkdir(parents=True)
        site = tmp_path / 'project' / 'site'
        (site / 'data').mkdir(parents=True)
        (site / 'index.html').write_text('<h1>Study</h1>', encoding='utf-8')
        (site / 'data' / 'snapshot.json').write_text('{}', encoding='utf-8')
        (tmp_path / 'project' / 'secret.txt').write_text('no', encoding='utf-8')
        previews = site_previews.SitePreviews(layout, 'the-access-token')
        previews.set_folder('momentum', site)
        application = fastapi.FastAPI()
        application.include_router(
            site_preview_routes.SitePreviewRoutes(previews).router()
        )
        client = fastapi.testclient.TestClient(application)
        base = previews.path('momentum')

        page = client.get(base)
        data = client.get(base + 'data/snapshot.json')
        wrong = client.get('/preview/momentum/' + '0' * 32 + '/')
        escape = client.get(base + '..%2Fsecret.txt')

        assert page.status_code == 200
        assert 'Study' in page.text
        assert data.status_code == 200
        assert wrong.status_code == 404
        assert escape.status_code == 404


class _HandoffPackage:
    """A hand-off package written into a temporary folder.

    Attributes:
        folder: The package folder.
        skill: The strategy skill's folder.
    """

    def __init__(self, root: Path):
        """Writes a complete package.

        Args:
            root (Path): A temporary folder.
        """
        self.folder = root / 'handoff' / 'jt-momentum'
        self.skill = self.folder / 'skills' / 'jt-momentum-six-six'
        (self.skill / 'scripts').mkdir(parents=True)
        (self.folder / 'package.toml').write_text(
            '[package]\nname = "jt-momentum"\ndescription = "Six-month momentum on NSE shares"\nversion = "2026.10.18"\n',
            encoding='utf-8',
        )
        sections = []
        for title in handoff_package_checker.REQUIRED_SECTIONS:
            body = f'Details of the {title.lower()} for the six-month momentum strategy on the 500 most traded NSE shares.'
            if title == 'Monthly target command':
                body = 'Run python scripts/build_targets.py targets.csv on the first trading day of the month.'
            if title == 'Strategy':
                body = 'Buy the 50 shares with the best six-month return and hold them for six months; the full brief is in references/strategy_brief.md.'
            sections.append(f'## {title}\n\n{body}\n')
        (self.skill / 'SKILL.md').write_text(
            '---\nname: jt-momentum-six-six\ndescription: Six-month momentum on liquid NSE shares, rebalanced monthly.\n---\n\n'
            + '\n'.join(sections),
            encoding='utf-8',
        )
        (self.skill / 'scripts' / 'build_targets.py').write_text(
            'print("symbol,weight")\n', encoding='utf-8'
        )
        brief_sections = []
        for title in handoff_package_checker.BRIEF_SECTIONS:
            brief_sections.append(
                f'## {title}\n\nThe {title.lower()} of the six-month momentum strategy on the 500 most traded NSE shares.\n'
            )
        (self.skill / 'references').mkdir()
        (self.skill / 'references' / 'strategy_brief.md').write_text(
            '# Six-month momentum on NSE shares\n\n'
            + '\n'.join(brief_sections),
            encoding='utf-8',
        )
        (self.skill / 'references' / 'strategy_brief.html').write_text(
            '<!doctype html>\n<html><head><title>Six-month momentum</title></head><body><h1>Six-month momentum</h1></body></html>\n',
            encoding='utf-8',
        )


class TestHandoff:
    """The hand-off package is checked, and installed only after its gate."""

    def test_complete_package_passes_and_problems_are_named(
        self, tmp_path: Path
    ) -> None:
        """A complete package has no problems; removing a section and adding an order call gives two.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        package = _HandoffPackage(tmp_path)
        checker = handoff_package_checker.HandoffPackageChecker(
            secret_scanner.SecretScanner()
        )

        clean = checker.check(package.folder)
        text = (package.skill / 'SKILL.md').read_text(encoding='utf-8')
        (package.skill / 'SKILL.md').write_text(
            text.replace('## Capital minimum', '## Notes'), encoding='utf-8'
        )
        (package.skill / 'scripts' / 'build_targets.py').write_text(
            'instrument.place_order(quantity=1)\n', encoding='utf-8'
        )
        broken = checker.check(package.folder)

        assert clean.problems == []
        assert clean.name == 'jt-momentum'
        assert any('Capital minimum' in problem for problem in broken.problems)
        assert any('place_order' in problem for problem in broken.problems)

    def test_strategy_brief_is_required_in_both_forms(
        self, tmp_path: Path
    ) -> None:
        """A brief missing a section, an HTML page loading a remote script, or a missing HTML page are each named.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        package = _HandoffPackage(tmp_path)
        checker = handoff_package_checker.HandoffPackageChecker(
            secret_scanner.SecretScanner()
        )
        brief = package.skill / 'references' / 'strategy_brief.md'
        page = package.skill / 'references' / 'strategy_brief.html'

        brief.write_text(
            brief.read_text(encoding='utf-8').replace('## Signal', '## Idea'),
            encoding='utf-8',
        )
        page.write_text(
            '<!doctype html><html><script src="https://cdn.example.com/chart.js"></script></html>',
            encoding='utf-8',
        )
        with_remote_script = checker.check(package.folder)
        page.unlink()
        without_page = checker.check(package.folder)

        assert any(
            '"## Signal"' in problem for problem in with_remote_script.problems
        )
        assert any(
            'loads a script from another site' in problem
            for problem in with_remote_script.problems
        )
        assert any(
            'strategy_brief.html' in problem and 'has no' in problem
            for problem in without_page.problems
        )

    def test_install_waits_for_the_gate_then_runs_trading_agent(
        self, tmp_path: Path
    ) -> None:
        """Before the Hand-off gate the install is refused; after it, trading-agent's command runs with the package.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _ProjectSetup(tmp_path)
        package = _HandoffPackage(tmp_path)
        program = tmp_path / 'trading-agent' / 'bin' / 'trading-agent'
        program.parent.mkdir(parents=True)
        program.write_text(
            '#!/bin/sh\necho "installed with $*"\n', encoding='utf-8'
        )
        program.chmod(0o755)
        policy = path_policy.PathPolicy(
            setup.layout.research_analyst_directory('momentum'), []
        )
        install = install_into_trading_agent_tool.InstallIntoTradingAgentTool(
            handoff_package_checker.HandoffPackageChecker(
                secret_scanner.SecretScanner()
            ),
            setup.requirement,
            policy,
            program,
            'momentum',
        )
        arguments = check_handoff_package_tool.CheckHandoffPackageArguments(
            package_folder=str(package.folder)
        )
        setup.keeper.set_stage('momentum', 'handoff', '')

        with pytest.raises(tool.ApprovalRefusedError, match='Hand-off gate'):
            asyncio.run(install.approval_details(arguments))
        setup.keeper.set_stage('momentum', 'upkeep', '')
        details = asyncio.run(install.approval_details(arguments))
        result = asyncio.run(install.run(arguments))

        assert 'packages install --replace' in details
        assert not result.is_error, result.text
        assert (
            f'installed with packages install --replace {package.folder}'
            in (result.text)
        )
