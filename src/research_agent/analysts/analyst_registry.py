"""The running analysts, which can be created and retired while the gateway runs.

The registry owns the dictionaries the rest of the gateway reads: the analysts themselves, their tool registries and their schedules. Route groups, the scheduler, Telegram and the request responder are given these same dictionary objects, never copies, so an analyst created later is visible to all of them at once. The builder's parts dictionary is shared in the same way.

Each analyst runs as its own asyncio task. The gateway calls start() when the web server starts and stop() when it stops; an analyst created in between gets its task at once.

Typical usage example:

  registry = AnalystRegistry(store, builder, layout, event_bus)
  registry.load()
  await registry.start()
  analyst = await registry.create(NewAnalyst(name='momentum', project='Jegadeesh and Titman (1993) on NSE shares'))
"""

import asyncio
import logging

from research_agent import analyst_builder as analyst_builder_module
from research_agent.analysts import analyst_store as analyst_store_module
from research_agent.configuration import agent_configuration
from research_agent.runtime import analyst_runtime
from research_agent.runtime import event as event_module
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import trigger as trigger_module
from research_agent.scheduling import cron_scheduler
from research_agent.tools import tool_registry as tool_registry_module
from research_agent.workspace import workspace_layout

_LOGGER = logging.getLogger(__name__)
INTRODUCTION = '[New project] You have just been created for the project in your Persona.md. Reply to the user with: the project in your own words, what you understand its source to be and whether you can get it, and the first steps you would take. Do not start the work yet; wait for the user to say go.'


class AnalystRegistry:
    """Builds, runs, creates and retires analysts.

    Attributes:
        analysts: The running analysts, keyed by name, oldest first; shared with the rest of the gateway.
        tool_registries: Each running analyst's tools, keyed by name; shared with the request responder.
        schedules: Each running analyst's schedule, keyed by name; shared with the cron scheduler.
    """

    def __init__(
        self,
        store: analyst_store_module.AnalystStore,
        builder: analyst_builder_module.AnalystBuilder,
        layout: workspace_layout.WorkspaceLayout,
        event_bus: event_bus_module.EventBus,
    ):
        """Creates an empty registry.

        Args:
            store (analyst_store_module.AnalystStore): Where the analysts' records are kept.
            builder (analyst_builder_module.AnalystBuilder): Builds each analyst's parts.
            layout (workspace_layout.WorkspaceLayout): Where the analysts' files are.
            event_bus (event_bus_module.EventBus): Where creations and retirements are published.
        """
        self._store = store
        self._builder = builder
        self._layout = layout
        self._event_bus = event_bus
        self.analysts: dict[str, analyst_runtime.AnalystRuntime] = {}
        self.tool_registries: dict[str, tool_registry_module.ToolRegistry] = {}
        self.schedules: dict[str, cron_scheduler.AnalystSchedule] = {}
        self._tasks: dict[str, asyncio.Task] = {}
        self._started = False
        self._lock = asyncio.Lock()
        builder.set_roster(self.names)

    def names(self) -> list[str]:
        """The running analysts' names, oldest first.

        Returns:
            list[str]: The names.
        """
        return list(self.analysts)

    def records(self) -> list[agent_configuration.AnalystConfiguration]:
        """Every analyst's record, retired ones included, oldest first.

        Returns:
            list[agent_configuration.AnalystConfiguration]: The records.
        """
        return self._store.records()

    def record(
        self, name: str
    ) -> agent_configuration.AnalystConfiguration | None:
        """One analyst's record.

        Args:
            name (str): The analyst.

        Returns:
            agent_configuration.AnalystConfiguration | None: The record, or None when there is no such analyst.
        """
        return self._store.find(name)

    def load(self) -> None:
        """Builds every analyst that is not retired, without starting them.

        Raises:
            analyst_store_module.AnalystStoreError: A record cannot be read.
        """
        for record in self._store.active():
            self._add(record)

    async def start(self) -> None:
        """Starts every built analyst's loop; analysts created later start at once."""
        self._started = True
        for analyst in self.analysts.values():
            self._start_task(analyst)

    async def stop(self) -> None:
        """Cancels every analyst's loop and waits for each to close."""
        self._started = False
        tasks = list(self._tasks.values())
        self._tasks.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def create(
        self,
        request: analyst_store_module.NewAnalyst,
        introduce: bool = True,
    ) -> analyst_runtime.AnalystRuntime:
        """Creates an analyst's files, builds it and starts it.

        Args:
            request (analyst_store_module.NewAnalyst): The new analyst.
            introduce (bool): Whether to send it a first message asking it to restate the project and propose its first steps.

        Returns:
            analyst_runtime.AnalystRuntime: The running analyst.

        Raises:
            analyst_store_module.AnalystStoreError: The name is invalid or taken, the project is empty, or a backend is unknown.
        """
        async with self._lock:
            record = self._store.create(request)
            self._layout.create_missing([record.name])
            analyst = self._add(record)
            if self._started:
                self._start_task(analyst)
        self._publish(event_module.EventKind.ANALYST_CREATED, record)
        if introduce:
            analyst.submit(
                trigger_module.Trigger.now(
                    trigger_module.TriggerSource.USER_MESSAGE,
                    record.name,
                    INTRODUCTION,
                )
            )
        return analyst

    async def retire(
        self, name: str
    ) -> agent_configuration.AnalystConfiguration:
        """Stops an analyst and marks it retired; its files stay.

        Args:
            name (str): The analyst.

        Returns:
            agent_configuration.AnalystConfiguration: Its record, now retired.

        Raises:
            analyst_store_module.AnalystStoreError: There is no such running analyst, or it is the last one.
        """
        async with self._lock:
            if name not in self.analysts:
                raise analyst_store_module.AnalystStoreError(
                    f'No running analyst named {name!r}'
                )
            if len(self.analysts) == 1:
                raise analyst_store_module.AnalystStoreError(
                    'The last running analyst cannot be retired'
                )
            task = self._tasks.pop(name, None)
            if task is not None:
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
            del self.analysts[name]
            self.tool_registries.pop(name, None)
            self.schedules.pop(name, None)
            self._builder.forget(name)
            record = self._store.set_retired(name, True)
        self._publish(event_module.EventKind.ANALYST_RETIRED, record)
        return record

    async def restore(self, name: str) -> analyst_runtime.AnalystRuntime:
        """Brings a retired analyst back, with its memory and sessions.

        Args:
            name (str): The analyst.

        Returns:
            analyst_runtime.AnalystRuntime: The running analyst.

        Raises:
            analyst_store_module.AnalystStoreError: There is no such analyst, or it is not retired.
        """
        async with self._lock:
            record = self._store.find(name)
            if record is None or not record.retired:
                raise analyst_store_module.AnalystStoreError(
                    f'No retired analyst named {name!r}'
                )
            record = self._store.set_retired(name, False)
            self._layout.create_missing([name])
            analyst = self._add(record)
            if self._started:
                self._start_task(analyst)
        self._publish(event_module.EventKind.ANALYST_CREATED, record)
        return analyst

    def _add(
        self, record: agent_configuration.AnalystConfiguration
    ) -> analyst_runtime.AnalystRuntime:
        """Builds one analyst and puts it into the shared dictionaries.

        Args:
            record (agent_configuration.AnalystConfiguration): Its record.

        Returns:
            analyst_runtime.AnalystRuntime: The analyst, not yet running.
        """
        analyst = self._builder.build(record)
        self.analysts[record.name] = analyst
        self.tool_registries[record.name] = self._builder.analyst_parts()[
            record.name
        ].tools
        self.schedules[record.name] = self._builder.analyst_schedule(analyst)
        return analyst

    def _start_task(self, analyst: analyst_runtime.AnalystRuntime) -> None:
        """Starts one analyst's loop as its own task.

        Args:
            analyst (analyst_runtime.AnalystRuntime): The analyst.
        """
        self._tasks[analyst.name] = asyncio.create_task(
            analyst.run(), name=f'analyst-{analyst.name}'
        )

    def _publish(
        self,
        kind: event_module.EventKind,
        record: agent_configuration.AnalystConfiguration,
    ) -> None:
        """Publishes a creation or retirement.

        Args:
            kind (event_module.EventKind): ANALYST_CREATED or ANALYST_RETIRED.
            record (agent_configuration.AnalystConfiguration): The analyst's record.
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
