"""The running Research Analysts, which can be created and retired while the gateway runs.

The registry owns the dictionaries the rest of the gateway reads: the Research Analysts themselves, their tool registries and their schedules. Route groups, the scheduler, Telegram and the request responder are given these same dictionary objects, never copies, so a Research Analyst created later is visible to all of them at once. The builder's parts dictionary is shared in the same way.

Each Research Analyst runs as its own asyncio task. The gateway calls start() when the web server starts and stop() when it stops; a Research Analyst created in between gets its task at once.

Typical usage example:

  registry = ResearchAnalystRegistry(store, builder, layout, event_bus)
  registry.load()
  await registry.start()
  Research Analyst = await registry.create(NewResearchAnalyst(name='momentum', project='Jegadeesh and Titman (1993) on NSE shares'))
"""

import asyncio
import logging

from research_agent import (
    research_analyst_builder as research_analyst_builder_module,
)
from research_agent.configuration import agent_configuration
from research_agent.research_analysts import (
    research_analyst_store as research_analyst_store_module,
)
from research_agent.runtime import event as event_module
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import research_analyst_runtime
from research_agent.runtime import trigger as trigger_module
from research_agent.scheduling import cron_scheduler
from research_agent.tools import tool_registry as tool_registry_module
from research_agent.workspace import workspace_layout

_LOGGER = logging.getLogger(__name__)
INTRODUCTION = '[New project] You have just been created for the project in your Persona.md. Reply to the user with: the project in your own words, what you understand its source to be and whether you can get it, and the first steps you would take. Do not start the work yet; wait for the user to say go.'


class ResearchAnalystRegistry:
    """Builds, runs, creates and retires Research Analysts.

    Attributes:
        research_analysts: The running Research Analysts, keyed by name, oldest first; shared with the rest of the gateway.
        tool_registries: Each running Research Analyst's tools, keyed by name; shared with the request responder.
        schedules: Each running Research Analyst's schedule, keyed by name; shared with the cron scheduler.
    """

    def __init__(
        self,
        store: research_analyst_store_module.ResearchAnalystStore,
        builder: research_analyst_builder_module.ResearchAnalystBuilder,
        layout: workspace_layout.WorkspaceLayout,
        event_bus: event_bus_module.EventBus,
    ):
        """Creates an empty registry.

        Args:
            store (research_analyst_store_module.ResearchAnalystStore): Where the Research Analysts' records are kept.
            builder (research_analyst_builder_module.ResearchAnalystBuilder): Builds each Research Analyst's parts.
            layout (workspace_layout.WorkspaceLayout): Where the Research Analysts' files are.
            event_bus (event_bus_module.EventBus): Where creations and retirements are published.
        """
        self._store = store
        self._builder = builder
        self._layout = layout
        self._event_bus = event_bus
        self.research_analysts: dict[
            str, research_analyst_runtime.ResearchAnalystRuntime
        ] = {}
        self.tool_registries: dict[str, tool_registry_module.ToolRegistry] = {}
        self.schedules: dict[str, cron_scheduler.ResearchAnalystSchedule] = {}
        self._tasks: dict[str, asyncio.Task] = {}
        self._started = False
        self._lock = asyncio.Lock()
        builder.set_roster(self.names)

    def names(self) -> list[str]:
        """The running Research Analysts' names, oldest first.

        Returns:
            list[str]: The names.
        """
        return list(self.research_analysts)

    def records(self) -> list[agent_configuration.ResearchAnalystConfiguration]:
        """Every Research Analyst's record, retired ones included, oldest first.

        Returns:
            list[agent_configuration.ResearchAnalystConfiguration]: The records.
        """
        return self._store.records()

    def record(
        self, name: str
    ) -> agent_configuration.ResearchAnalystConfiguration | None:
        """One Research Analyst's record.

        Args:
            name (str): The Research Analyst.

        Returns:
            agent_configuration.ResearchAnalystConfiguration | None: The record, or None when there is no such Research Analyst.
        """
        return self._store.find(name)

    def load(self) -> None:
        """Builds every Research Analyst that is not retired, without starting them.

        Raises:
            research_analyst_store_module.ResearchAnalystStoreError: A record cannot be read.
        """
        for record in self._store.active():
            self._add(record)

    async def start(self) -> None:
        """Starts every built Research Analyst's loop; Research Analysts created later start at once."""
        self._started = True
        for research_analyst in self.research_analysts.values():
            self._start_task(research_analyst)

    async def stop(self) -> None:
        """Cancels every Research Analyst's loop and waits for each to close."""
        self._started = False
        tasks = list(self._tasks.values())
        self._tasks.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def create(
        self,
        request: research_analyst_store_module.NewResearchAnalyst,
        introduce: bool = True,
    ) -> research_analyst_runtime.ResearchAnalystRuntime:
        """Creates a Research Analyst's files, builds it and starts it.

        Args:
            request (research_analyst_store_module.NewResearchAnalyst): The new Research Analyst.
            introduce (bool): Whether to send it a first message asking it to restate the project and propose its first steps.

        Returns:
            research_analyst_runtime.ResearchAnalystRuntime: The running Research Analyst.

        Raises:
            research_analyst_store_module.ResearchAnalystStoreError: The name is invalid or taken, the project is empty, or a backend is unknown.
        """
        async with self._lock:
            record = self._store.create(request)
            self._layout.create_missing([record.name])
            research_analyst = self._add(record)
            if self._started:
                self._start_task(research_analyst)
        self._publish(event_module.EventKind.RESEARCH_ANALYST_CREATED, record)
        if introduce:
            research_analyst.submit(
                trigger_module.Trigger.now(
                    trigger_module.TriggerSource.USER_MESSAGE,
                    record.name,
                    INTRODUCTION,
                )
            )
        return research_analyst

    async def retire(
        self, name: str
    ) -> agent_configuration.ResearchAnalystConfiguration:
        """Stops a Research Analyst and marks it retired; its files stay.

        Args:
            name (str): The Research Analyst.

        Returns:
            agent_configuration.ResearchAnalystConfiguration: Its record, now retired.

        Raises:
            research_analyst_store_module.ResearchAnalystStoreError: There is no such running Research Analyst, or it is the last one.
        """
        async with self._lock:
            if name not in self.research_analysts:
                raise research_analyst_store_module.ResearchAnalystStoreError(
                    f'No running Research Analyst named {name!r}'
                )
            if len(self.research_analysts) == 1:
                raise research_analyst_store_module.ResearchAnalystStoreError(
                    'The last running Research Analyst cannot be retired'
                )
            task = self._tasks.pop(name, None)
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            del self.research_analysts[name]
            self.tool_registries.pop(name, None)
            self.schedules.pop(name, None)
            self._builder.forget(name)
            record = self._store.set_retired(name, True)
        self._publish(event_module.EventKind.RESEARCH_ANALYST_RETIRED, record)
        return record

    async def restore(
        self, name: str
    ) -> research_analyst_runtime.ResearchAnalystRuntime:
        """Brings a retired Research Analyst back, with its memory and sessions.

        Args:
            name (str): The Research Analyst.

        Returns:
            research_analyst_runtime.ResearchAnalystRuntime: The running Research Analyst.

        Raises:
            research_analyst_store_module.ResearchAnalystStoreError: There is no such Research Analyst, or it is not retired.
        """
        async with self._lock:
            record = self._store.find(name)
            if record is None or not record.retired:
                raise research_analyst_store_module.ResearchAnalystStoreError(
                    f'No retired Research Analyst named {name!r}'
                )
            record = self._store.set_retired(name, False)
            self._layout.create_missing([name])
            research_analyst = self._add(record)
            if self._started:
                self._start_task(research_analyst)
        self._publish(event_module.EventKind.RESEARCH_ANALYST_CREATED, record)
        return research_analyst

    def _add(
        self, record: agent_configuration.ResearchAnalystConfiguration
    ) -> research_analyst_runtime.ResearchAnalystRuntime:
        """Builds one Research Analyst and puts it into the shared dictionaries.

        Args:
            record (agent_configuration.ResearchAnalystConfiguration): Its record.

        Returns:
            research_analyst_runtime.ResearchAnalystRuntime: The Research Analyst, not yet running.
        """
        research_analyst = self._builder.build(record)
        self.research_analysts[record.name] = research_analyst
        self.tool_registries[record.name] = (
            self._builder.research_analyst_parts()[record.name].tools
        )
        self.schedules[record.name] = self._builder.research_analyst_schedule(
            research_analyst
        )
        return research_analyst

    def _start_task(
        self, research_analyst: research_analyst_runtime.ResearchAnalystRuntime
    ) -> None:
        """Starts one Research Analyst's loop as its own task.

        Args:
            research_analyst (research_analyst_runtime.ResearchAnalystRuntime): The Research Analyst.
        """
        self._tasks[research_analyst.name] = asyncio.create_task(
            research_analyst.run(),
            name=f'research-analyst-{research_analyst.name}',
        )

    def _publish(
        self,
        kind: event_module.EventKind,
        record: agent_configuration.ResearchAnalystConfiguration,
    ) -> None:
        """Publishes a creation or retirement.

        Args:
            kind (event_module.EventKind): RESEARCH_ANALYST_CREATED or RESEARCH_ANALYST_RETIRED.
            record (agent_configuration.ResearchAnalystConfiguration): The Research Analyst's record.
        """
        self._event_bus.publish(
            event_module.Event.now(
                kind,
                record.name,
                {
                    'project': record.project,
                    'source': record.source,
                    'retired': record.retired,
                },
            )
        )
