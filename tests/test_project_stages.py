"""Tests for project stages: the stage list, the keeper, complete_stage, gate decisions, stage models and the project routes."""

import asyncio
from pathlib import Path

import fastapi
import fastapi.testclient

from research_agent.backends import model_router
from research_agent.configuration import agent_configuration
from research_agent.gateway import access_guard
from research_agent.gateway.routes import project_routes
from research_agent.requests import user_request_responder
from research_agent.requests import user_request_store
from research_agent.research_analysts import project_stage_keeper
from research_agent.research_analysts import project_stages
from research_agent.research_analysts import research_analyst_store
from research_agent.runtime import event as event_module
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import trigger as trigger_module
from research_agent.runtime import turn_runner
from research_agent.tools import complete_stage_tool
from research_agent.workspace import workspace_layout

_TOKEN = 'test-access-token'


class _ModelRecordingRunner(turn_runner.TurnRunner):
    """A backend that only remembers which model it was told to use.

    Attributes:
        model: The model last set, or None for the configured one.
    """

    def __init__(self):
        """Creates the runner."""
        self.model = None

    async def run_turn(self, trigger: trigger_module.Trigger) -> str:
        """Never runs a turn in these tests.

        Args:
            trigger (trigger_module.Trigger): The trigger.

        Returns:
            str: An empty reply.
        """
        del trigger
        return ''

    def use_model(self, model: str | None) -> None:
        """Remembers the model.

        Args:
            model (str | None): The model, or None.
        """
        self.model = model


class _StandInResearchAnalyst:
    """A Research Analyst that keeps the messages it is sent.

    Attributes:
        triggers: The triggers submitted.
    """

    def __init__(self):
        """Creates the Research Analyst."""
        self.triggers: list[trigger_module.Trigger] = []

    def submit(self, trigger: trigger_module.Trigger) -> None:
        """Keeps a trigger.

        Args:
            trigger (trigger_module.Trigger): The trigger.
        """
        self.triggers.append(trigger)


class _StandInRegistry:
    """The registry parts the project routes use.

    Attributes:
        store: The Research Analyst store.
    """

    def __init__(self, store: research_analyst_store.ResearchAnalystStore):
        """Creates the registry.

        Args:
            store (research_analyst_store.ResearchAnalystStore): The Research Analyst store.
        """
        self.store = store

    def names(self) -> list[str]:
        """The running Research Analysts.

        Returns:
            list[str]: Every Research Analyst in the store.
        """
        names = []
        for record in self.store.records():
            names.append(record.name)
        return names

    def records(self) -> list[agent_configuration.ResearchAnalystConfiguration]:
        """Every record.

        Returns:
            list[agent_configuration.ResearchAnalystConfiguration]: The records.
        """
        return self.store.records()

    def record(
        self, name: str
    ) -> agent_configuration.ResearchAnalystConfiguration | None:
        """One record.

        Args:
            name (str): The Research Analyst.

        Returns:
            agent_configuration.ResearchAnalystConfiguration | None: The record.
        """
        return self.store.find(name)


class _Setup:
    """A workspace with the general Research Analyst and one project Research Analyst, a keeper, the tool and the responder.

    Attributes:
        layout: The workspace layout.
        store: The Research Analyst store.
        event_bus: The event bus.
        requests: The request store.
        keeper: The stage keeper.
        router: The project Research Analyst's model router.
        claude: The router's Claude backend.
        research_analyst: The stand-in project Research Analyst.
        tool: complete_stage for the project Research Analyst.
        responder: The request responder.
    """

    def __init__(self, directory: Path):
        """Builds everything in a scratch workspace.

        Args:
            directory (Path): The scratch folder.
        """
        self.layout = workspace_layout.WorkspaceLayout(directory)
        defaults = agent_configuration.ResearchAnalystsConfiguration(
            backend_order=[
                'claude',
                'deepseek',
            ],
            coding_model='claude-sonnet-5-5',
        )
        backends = {
            'claude': agent_configuration.BackendConfiguration(
                kind='claude_code',
                model='opus',
                context_window=200000,
                other_models=[
                    'claude-sonnet-5-5',
                ],
            ),
            'deepseek': agent_configuration.BackendConfiguration(
                kind='deepseek',
                base_url='https://api.deepseek.com',
                model='deepseek-v4-pro',
                context_window=200000,
            ),
        }
        self.store = research_analyst_store.ResearchAnalystStore(
            self.layout, defaults
        )
        self.store.ensure_first()
        self.store.create(
            research_analyst_store.NewResearchAnalyst(
                name='momentum',
                project='Jegadeesh and Titman (1993) on NSE shares',
            )
        )
        self.event_bus = event_bus_module.EventBus()
        self.requests = user_request_store.UserRequestStore(self.layout)
        self.keeper = project_stage_keeper.ProjectStageKeeper(
            self.store,
            self.layout,
            self.event_bus,
            defaults,
            backends,
        )
        self.claude = _ModelRecordingRunner()
        self.router = model_router.ModelRouter(
            'momentum',
            [
                model_router.BackendRoute('claude', self.claude),
                model_router.BackendRoute('deepseek', _ModelRecordingRunner()),
            ],
            self.event_bus,
        )
        self.keeper.register_router('momentum', self.router)
        self.research_analyst = _StandInResearchAnalyst()
        self.tool = complete_stage_tool.CompleteStageTool(
            self.keeper,
            self.requests,
            self.event_bus,
            'momentum',
        )
        self.responder = user_request_responder.UserRequestResponder(
            self.requests,
            self.event_bus,
            {
                'momentum': self.research_analyst,
            },
            stage_keeper=self.keeper,
        )

    def complete(self, summary: str, tradeable: bool | None = None) -> str:
        """Calls complete_stage.

        Args:
            summary (str): The summary.
            tradeable (bool | None): The tradeable verdict, or None to give none.

        Returns:
            str: The tool's answer.
        """
        result = asyncio.run(
            self.tool.run(
                complete_stage_tool.CompleteStageArguments(
                    summary=summary, tradeable=tradeable
                )
            )
        )
        return result.text


class TestProjectStages:
    """The ten stages and their gates."""

    def test_ten_stages_with_three_gates(self) -> None:
        """There are ten stages, gated at Adapt to India, Publish and Hand-off, ending in Upkeep."""
        stages = project_stages.ProjectStages()
        gates = [stage.name for stage in stages.all() if stage.gate]

        assert len(stages.all()) == 10
        assert gates == ['adapt', 'publish', 'handoff']
        assert stages.following('adapt').name == 'data'
        assert stages.following('upkeep') is None


class TestStageKeeper:
    """Moving a project through its stages."""

    def test_new_project_starts_at_intake_and_general_has_none(
        self, tmp_path: Path
    ) -> None:
        """A new project Research Analyst is at intake with the planning model; general has no stage and no stage section.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)

        assert setup.keeper.stage('momentum').name == 'intake'
        assert setup.keeper.stage('general') is None
        assert setup.keeper.prompt_text('general') == ''
        assert 'stage 1 of 10, Intake' in setup.keeper.prompt_text('momentum')
        assert setup.claude.model is None

    def test_stages_without_gates_move_on_at_once(self, tmp_path: Path) -> None:
        """Finishing intake and reading moves the project to Adapt to India and records both moves.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        subscription = setup.event_bus.subscribe()

        first = setup.complete('Paper filed in paper/, repository started')
        setup.complete('Summary in paper/summary.md')
        published = asyncio.run(subscription.next_event())

        history = setup.keeper.history('momentum')
        assert 'The project is now in Reading' in first
        assert setup.keeper.stage('momentum').name == 'adapt'
        assert [entry['to_stage'] for entry in history] == [
            'reading',
            'adapt',
        ]
        assert history[0]['by'] == 'research_analyst'
        assert published.kind == event_module.EventKind.PROJECT_STAGE
        assert published.payload['to_stage'] == 'reading'

    def test_gate_waits_for_approval_and_switches_to_coding_model(
        self, tmp_path: Path
    ) -> None:
        """At the plan gate, complete_stage sends one gate card; approving it moves the project to Data, where the coding model applies.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'adapt', 'test')

        answer = setup.complete(
            'Use NSE bhavcopies from 2005 and Indian costs', tradeable=True
        )
        repeated = setup.complete(
            'Use NSE bhavcopies from 2005 and Indian costs', tradeable=True
        )
        card = setup.requests.pending()[0]

        assert 'sent to the user for approval' in answer
        assert 'already waiting' in repeated
        assert len(setup.requests.pending()) == 1
        assert card.content['gate'] == 'adapt'
        assert setup.keeper.stage('momentum').name == 'adapt'

        setup.responder.decide_plan(card.request_id, 'approve', 'Go', 'web')

        message = setup.research_analyst.triggers[-1].text
        assert setup.keeper.stage('momentum').name == 'data'
        assert 'The project is now in Data' in message
        assert 'They added: Go' in message
        assert setup.keeper.history('momentum')[-1]['by'] == 'user'
        assert setup.claude.model == 'claude-sonnet-5-5'

    def test_revised_gate_stays(self, tmp_path: Path) -> None:
        """Asking for changes at a gate keeps the project there and tells the Research Analyst to rework it.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'adapt', '')
        setup.complete('A first India plan', tradeable=True)
        card = setup.requests.pending()[0]

        setup.responder.decide_plan(
            card.request_id, 'revise', 'Add the NIFTY 500 benchmark', 'web'
        )

        assert setup.keeper.stage('momentum').name == 'adapt'
        assert (
            'call complete_stage again'
            in setup.research_analyst.triggers[-1].text
        )

    def test_adapt_needs_a_tradeable_verdict(self, tmp_path: Path) -> None:
        """Finishing Adapt to India without saying whether the paper is tradeable is refused, and no gate card is sent.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'adapt', '')

        answer = setup.complete('An India plan without a verdict')

        assert 'needs the tradeable argument' in answer
        assert setup.requests.pending() == []
        assert setup.store.find('momentum').tradeable is None

    def test_untradeable_project_skips_handoff(self, tmp_path: Path) -> None:
        """A paper that cannot be traded shows its verdict on the gate card and goes from Publish straight to Upkeep.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'adapt', '')
        setup.complete(
            'A plan for a study of a market feature', tradeable=False
        )
        adapt_card = setup.requests.pending()[0]
        setup.responder.decide_plan(adapt_card.request_id, 'approve', '', 'web')
        setup.keeper.set_stage('momentum', 'publish', '')

        prompt = setup.keeper.prompt_text('momentum')
        setup.complete('Ready to publish')
        publish_card = setup.requests.pending()[0]
        setup.responder.decide_plan(
            publish_card.request_id, 'approve', '', 'web'
        )

        assert 'will skip Hand-off' in adapt_card.content['plan']
        assert setup.store.find('momentum').tradeable is False
        assert 'Hand-off: trading-agent package, a gate (skipped' in prompt
        assert setup.keeper.stage('momentum').name == 'upkeep'
        assert setup.keeper.history('momentum')[-1]['from_stage'] == 'publish'

    def test_tradeable_project_goes_through_handoff(
        self, tmp_path: Path
    ) -> None:
        """A paper that can be traded goes from Publish to Hand-off.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'results', '')
        setup.complete('Results are in results/summary.md', tradeable=True)
        setup.keeper.set_stage('momentum', 'publish', '')

        setup.complete('Ready to publish')
        card = setup.requests.pending()[0]
        setup.responder.decide_plan(card.request_id, 'approve', '', 'web')

        assert setup.keeper.stage('momentum').name == 'handoff'

    def test_user_model_choice_outranks_the_stage(self, tmp_path: Path) -> None:
        """A model chosen with /model stays through a stage change, and returning to auto brings the stage's model back.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.router.choose('claude', 'claude-fable-5-1')

        setup.keeper.set_stage('momentum', 'build', '')
        chosen = setup.claude.model
        setup.router.choose(None)

        assert chosen == 'claude-fable-5-1'
        assert setup.claude.model == 'claude-sonnet-5-5'

    def test_general_research_analyst_cannot_complete_a_stage(
        self, tmp_path: Path
    ) -> None:
        """complete_stage refuses for a Research Analyst without a project.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        tool = complete_stage_tool.CompleteStageTool(
            setup.keeper, setup.requests, setup.event_bus, 'general'
        )

        result = asyncio.run(
            tool.run(
                complete_stage_tool.CompleteStageArguments(
                    summary='Nothing to finish'
                )
            )
        )

        assert result.is_error


class TestProjectRoutes:
    """GET /api/projects and POST /api/projects/{research_analyst}/stage."""

    def test_projects_and_stage_change(self, tmp_path: Path) -> None:
        """The list shows the project Research Analyst only, with its waiting gate card, and the user can move it.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        setup = _Setup(tmp_path)
        setup.keeper.set_stage('momentum', 'adapt', '')
        setup.complete('The India plan', tradeable=True)
        application = fastapi.FastAPI()
        application.include_router(
            project_routes.ProjectRoutes(
                access_guard.AccessGuard(_TOKEN),
                _StandInRegistry(setup.store),
                setup.keeper,
                setup.requests,
            ).router()
        )
        client = fastapi.testclient.TestClient(application)
        headers = {
            'Authorization': f'Bearer {_TOKEN}',
        }

        listed = client.get('/api/projects', headers=headers).json()
        moved = client.post(
            '/api/projects/momentum/stage',
            json={
                'stage': 'results',
                'reason': 'Data and code already exist',
            },
            headers=headers,
        )
        unknown = client.post(
            '/api/projects/momentum/stage',
            json={
                'stage': 'marketing',
            },
            headers=headers,
        )

        assert len(listed['stages']) == 10
        assert [
            project['research_analyst'] for project in listed['projects']
        ] == [
            'momentum',
        ]
        assert listed['projects'][0]['waiting_gate_request'] is not None
        assert listed['projects'][0]['tradeable'] is True
        assert moved.json()['stage_title'] == 'Results'
        assert moved.json()['position'] == 6
        assert unknown.status_code == 400
