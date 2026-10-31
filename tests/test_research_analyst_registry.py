"""Tests for the Research Analyst store and registry: records, creation, retirement and the shared dictionaries."""

import asyncio
import tomllib
from pathlib import Path

import fastapi
import fastapi.testclient
import pytest

from research_agent import research_analyst_builder
from research_agent.channels import notification_formatter
from research_agent.channels import pairing_store
from research_agent.channels import telegram_channel
from research_agent.channels import telegram_commands
from research_agent.configuration import agent_configuration
from research_agent.configuration import secrets as secrets_module
from research_agent.gateway import access_guard
from research_agent.gateway.routes import roster_routes
from research_agent.research_analysts import research_analyst_registry
from research_agent.research_analysts import research_analyst_store
from research_agent.runtime import event as event_module
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import research_analyst_runtime
from research_agent.workspace import workspace_layout
from tests import test_telegram

_OWNER_CHAT = 1001


class _Workspace:
    """A real workspace, store, builder and registry, with Research Analysts that have no models.

    Attributes:
        layout: Where the files are.
        store: The Research Analysts' records.
        event_bus: The bus.
        registry: The registry.
    """

    def __init__(self, directory: Path):
        """Builds everything over an empty folder.

        Args:
            directory (Path): An empty folder.
        """
        configuration = agent_configuration.AgentConfiguration(
            workspace_directory=directory / 'workspace',
        )
        self.layout = workspace_layout.WorkspaceLayout(
            configuration.workspace_directory
        )
        self.store = research_analyst_store.ResearchAnalystStore(
            self.layout, configuration.research_analysts
        )
        self.event_bus = event_bus_module.EventBus()
        builder = research_analyst_builder.ResearchAnalystBuilder(
            configuration,
            secrets_module.Secrets(_env_file=None),
            self.event_bus,
        )
        self.registry = research_analyst_registry.ResearchAnalystRegistry(
            self.store, builder, self.layout, self.event_bus
        )


class TestResearchAnalystStore:
    """Records are written as TOML in each Research Analyst's folder and read back."""

    def test_first_research_analyst_is_created_once(
        self, tmp_path: Path
    ) -> None:
        """An empty workspace gets the general Research Analyst, and a second call creates nothing.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)

        first = workspace.store.ensure_first()
        again = workspace.store.ensure_first()

        assert first.name == 'general'
        assert again is None
        assert workspace.layout.persona_file('general').is_file()

    def test_existing_folder_gets_a_record_and_keeps_its_persona(
        self, tmp_path: Path
    ) -> None:
        """A general folder from before records existed keeps its Persona.md.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        persona = workspace.layout.persona_file('general')
        persona.parent.mkdir(parents=True)
        persona.write_text('My own persona.', encoding='utf-8')

        workspace.store.ensure_first()

        assert persona.read_text(encoding='utf-8') == 'My own persona.'
        assert workspace.store.find('general') is not None

    def test_record_round_trips_through_toml(self, tmp_path: Path) -> None:
        """A record with quotes and a list is written as valid TOML and read back unchanged.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)

        created = workspace.store.create(
            research_analyst_store.NewResearchAnalyst(
                name='momentum',
                project='Jegadeesh and Titman\'s "winners minus losers" on NSE shares',
                source='https://example.com/jt93.pdf',
                backend_order=(),
            )
        )
        text = workspace.layout.research_analyst_file('momentum').read_text(
            encoding='utf-8'
        )

        assert tomllib.loads(text)['name'] == 'momentum'
        assert workspace.store.find('momentum') == created
        assert 'Project: Jegadeesh' in workspace.layout.persona_file(
            'momentum'
        ).read_text(encoding='utf-8')

    def test_bad_requests_are_refused(self, tmp_path: Path) -> None:
        """A bad name, a taken name, an empty project and an unknown backend are refused.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        store = research_analyst_store.ResearchAnalystStore(
            workspace.layout,
            agent_configuration.ResearchAnalystsConfiguration(),
            ('claude',),
        )
        store.create(
            research_analyst_store.NewResearchAnalyst(
                name='value', project='Value.'
            )
        )

        with pytest.raises(
            research_analyst_store.ResearchAnalystStoreError, match='valid'
        ):
            store.create(
                research_analyst_store.NewResearchAnalyst(
                    name='Bad Name', project='x'
                )
            )
        with pytest.raises(
            research_analyst_store.ResearchAnalystStoreError, match='exists'
        ):
            store.create(
                research_analyst_store.NewResearchAnalyst(
                    name='value', project='x'
                )
            )
        with pytest.raises(
            research_analyst_store.ResearchAnalystStoreError, match='project'
        ):
            store.create(
                research_analyst_store.NewResearchAnalyst(
                    name='other', project=' '
                )
            )
        with pytest.raises(
            research_analyst_store.ResearchAnalystStoreError, match='backend'
        ):
            store.create(
                research_analyst_store.NewResearchAnalyst(
                    name='other',
                    project='x',
                    backend_order=('gpt',),
                )
            )

    def test_name_may_have_up_to_200_characters(self, tmp_path: Path) -> None:
        """A 200-character name is accepted and gets its folder, and a 201-character name is refused.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        longest_name = 'a' * 200
        too_long_name = 'a' * 201

        created = workspace.store.create(
            research_analyst_store.NewResearchAnalyst(
                name=longest_name,
                project='Jegadeesh and Titman (1993) on NSE shares',
            )
        )

        assert created.name == longest_name
        assert workspace.store.find(longest_name) == created
        assert workspace.layout.research_analyst_file(longest_name).exists()
        with pytest.raises(
            research_analyst_store.ResearchAnalystStoreError, match='valid'
        ):
            workspace.store.create(
                research_analyst_store.NewResearchAnalyst(
                    name=too_long_name,
                    project='x',
                )
            )


class TestResearchAnalystRegistry:
    """Research Analysts can be created and retired while the gateway runs."""

    def test_created_research_analyst_runs_and_appears_everywhere(
        self, tmp_path: Path
    ) -> None:
        """A new Research Analyst is in the shared dictionaries, gets its loop, answers its introduction and is named in the others' prompts.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        workspace.store.ensure_first()
        workspace.registry.load()
        research_analysts = workspace.registry.research_analysts
        schedules = workspace.registry.schedules
        subscription = workspace.event_bus.subscribe()

        async def scenario() -> list[event_module.Event]:
            """Starts the registry, creates a Research Analyst and waits for its first answer.

            Returns:
                list[event_module.Event]: The events published until the answer.
            """
            await workspace.registry.start()
            await workspace.registry.create(
                research_analyst_store.NewResearchAnalyst(
                    name='momentum', project='Momentum on NSE shares.'
                )
            )
            seen = []
            while True:
                published = await asyncio.wait_for(subscription.next_event(), 5)
                seen.append(published)
                if (
                    published.kind == event_module.EventKind.TEXT
                    and published.research_analyst == 'momentum'
                ):
                    break
            await workspace.registry.stop()
            return seen

        seen = asyncio.run(scenario())
        kinds = [published.kind for published in seen]

        assert event_module.EventKind.RESEARCH_ANALYST_CREATED in kinds
        assert list(research_analysts) == [
            'general',
            'momentum',
        ]
        assert 'momentum' in schedules
        assert workspace.layout.memory_file('momentum').is_file()
        assert (
            research_analysts['momentum'].state
            == research_analyst_runtime.ResearchAnalystState.STOPPED
        )
        assert workspace.registry.names() == [
            'general',
            'momentum',
        ]

    def test_retired_research_analyst_leaves_and_can_come_back(
        self, tmp_path: Path
    ) -> None:
        """Retiring stops the Research Analyst and keeps its files; restoring brings it back; the last Research Analyst cannot be retired.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        workspace.store.ensure_first()
        workspace.registry.load()

        async def scenario() -> None:
            """Creates, retires and restores a Research Analyst, then tries to retire the last one."""
            await workspace.registry.start()
            await workspace.registry.create(
                research_analyst_store.NewResearchAnalyst(
                    name='value', project='Value.'
                ),
                introduce=False,
            )
            await workspace.registry.retire('value')
            assert 'value' not in workspace.registry.research_analysts
            assert 'value' not in workspace.registry.schedules
            assert workspace.store.find('value').retired
            assert workspace.layout.persona_file('value').is_file()
            await workspace.registry.restore('value')
            assert 'value' in workspace.registry.research_analysts
            await workspace.registry.retire('value')
            with pytest.raises(
                research_analyst_store.ResearchAnalystStoreError, match='last'
            ):
                await workspace.registry.retire('general')
            await workspace.registry.stop()

        asyncio.run(scenario())


class TestRosterRoutes:
    """The API creates, lists, retires and restores Research Analysts through the registry."""

    def _client(self, workspace: _Workspace) -> fastapi.testclient.TestClient:
        """Builds a client for the roster routes.

        Args:
            workspace (_Workspace): The workspace.

        Returns:
            fastapi.testclient.TestClient: The client.
        """
        application = fastapi.FastAPI()
        application.include_router(
            roster_routes.RosterRoutes(
                access_guard.AccessGuard('test-token'), workspace.registry
            ).router()
        )
        return fastapi.testclient.TestClient(application)

    def test_create_list_retire_and_restore(self, tmp_path: Path) -> None:
        """A Research Analyst made through the API is listed as running, then as retired, then running again; bad requests get 400.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        workspace.store.ensure_first()
        workspace.registry.load()
        client = self._client(workspace)
        headers = {
            'Authorization': 'Bearer test-token',
        }

        created = client.post(
            '/api/research-analysts',
            headers=headers,
            json={
                'name': 'momentum',
                'project': 'Momentum on NSE shares.',
                'source': 'Jegadeesh and Titman (1993)',
                'introduce': False,
            },
        )
        duplicate = client.post(
            '/api/research-analysts',
            headers=headers,
            json={
                'name': 'momentum',
                'project': 'Again.',
            },
        )
        listing = client.get('/api/research-analyst-records', headers=headers)
        retired = client.post(
            '/api/research-analysts/momentum/retire', headers=headers
        )
        after_retiring = client.get(
            '/api/research-analyst-records', headers=headers
        )
        restored = client.post(
            '/api/research-analysts/momentum/restore', headers=headers
        )
        unauthorised = client.get('/api/research-analyst-records')

        assert created.status_code == 201
        assert created.json()['source'] == 'Jegadeesh and Titman (1993)'
        assert duplicate.status_code == 400
        assert 'already exists' in duplicate.json()['detail']
        assert [
            (record['name'], record['running'])
            for record in listing.json()['records']
        ] == [
            (
                'general',
                True,
            ),
            (
                'momentum',
                True,
            ),
        ]
        assert retired.json()['retired'] is True
        assert after_retiring.json()['records'][1]['running'] is False
        assert restored.status_code == 200
        assert 'momentum' in workspace.registry.research_analysts
        assert unauthorised.status_code == 401


class TestTelegramResearchAnalystCommands:
    """From Telegram, /create makes a Research Analyst that introduces itself in that chat, and /retire and /research_analysts work."""

    def test_new_introduces_itself_in_the_chat_that_asked(
        self, tmp_path: Path
    ) -> None:
        """/create switches the chat to the new Research Analyst and its introduction comes back there; /research_analysts lists it and /retire stops it.

        Args:
            tmp_path (Path): A scratch folder.
        """
        workspace = _Workspace(tmp_path)
        workspace.store.ensure_first()
        workspace.registry.load()
        pairing = pairing_store.PairingStore(tmp_path / 'pairing.json')
        code = pairing.request(_OWNER_CHAT, 'Owner')
        pairing.approve(code, 'general')
        api = test_telegram._StandInApi()
        research_analysts = workspace.registry.research_analysts
        channel = telegram_channel.TelegramChannel(
            api,
            pairing,
            telegram_commands.TelegramCommands(
                research_analysts, pairing, registry=workspace.registry
            ),
            notification_formatter.NotificationFormatter([]),
            research_analysts,
            {},
            workspace.event_bus,
            'general',
        )

        async def scenario() -> None:
            """Runs the registry and the channel through /create, /research_analysts and /retire."""
            await workspace.registry.start()
            channel_task = asyncio.create_task(channel.run())
            api.receive(_OWNER_CHAT, '/create momentum Momentum on NSE shares.')
            await self._wait_for(api, 2)
            api.receive(_OWNER_CHAT, '/research_analysts')
            await self._wait_for(api, 3)
            api.receive(_OWNER_CHAT, '/retire momentum')
            await self._wait_for(api, 4)
            channel_task.cancel()
            await asyncio.gather(channel_task, return_exceptions=True)
            await workspace.registry.stop()

        asyncio.run(scenario())
        replies = api.sent_to(_OWNER_CHAT)

        assert replies[0].startswith('Created momentum.')
        assert replies[1].startswith('No model')
        assert research_analyst_registry.INTRODUCTION in replies[1]
        assert pairing.paired_chat(_OWNER_CHAT).research_analyst == 'momentum'
        assert 'momentum (' in replies[2]
        assert replies[3].startswith('Retired momentum.')
        assert 'momentum' not in workspace.registry.research_analysts

    async def _wait_for(
        self, api: test_telegram._StandInApi, count: int
    ) -> None:
        """Waits until the owner's chat has received a number of messages.

        Args:
            api (test_telegram._StandInApi): The stand-in for Telegram.
            count (int): How many messages to wait for.

        Raises:
            AssertionError: They did not arrive within three seconds.
        """
        for _ in range(300):
            if len(api.sent_to(_OWNER_CHAT)) >= count:
                return
            await asyncio.sleep(0.01)
        raise AssertionError(f'The chat got {api.sent_to(_OWNER_CHAT)}')


class TestSleepSetting:
    """sleep_after_minutes = 0 keeps Research Analysts awake."""

    def test_zero_means_never_sleep(self, tmp_path: Path) -> None:
        """A Research Analyst built with a sleep time of 0 has no sleep timer, and the default gives 30 minutes.

        Args:
            tmp_path (Path): A scratch folder.
        """
        never = agent_configuration.AgentConfiguration(
            workspace_directory=tmp_path / 'workspace',
            research_analysts=agent_configuration.ResearchAnalystsConfiguration(
                sleep_after_minutes=0
            ),
        )
        builder = research_analyst_builder.ResearchAnalystBuilder(
            never,
            secrets_module.Secrets(_env_file=None),
            event_bus_module.EventBus(),
        )
        default = research_analyst_builder.ResearchAnalystBuilder(
            agent_configuration.AgentConfiguration(
                workspace_directory=tmp_path / 'workspace',
            ),
            secrets_module.Secrets(_env_file=None),
            event_bus_module.EventBus(),
        )

        assert builder._sleep_after_seconds() is None
        assert default._sleep_after_seconds() == 1800.0
