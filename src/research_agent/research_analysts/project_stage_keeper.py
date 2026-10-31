"""Keeps each project's stage: moves it on, records its history, and gives the Research Analyst the model its stage calls for.

The stage lives in the Research Analyst's research_analyst.toml, so it survives restarts, and every move is appended to the Research Analyst's stage_history.jsonl with who made it and why. A move is published on the event bus, so the web page and Telegram see it at once.

A project whose paper cannot become a trading or investment strategy, as the Research Analyst says when it finishes the Adapt to India stage, skips the Hand-off stage and goes from Publish straight to Upkeep. The user can still put it in Hand-off by hand.

Entering Upkeep adds a monthly upkeep job to the Research Analyst's schedule, at [research_analysts] upkeep_schedule in India time.

Planning stages use the planning model and coding stages the coding model, both from the [research_analysts] table of research_agent.toml. A stage's model is given to every backend of the Research Analyst that offers it, and only while the user has not chosen a model with /model.

Typical usage example:

  keeper = ProjectStageKeeper(store, layout, event_bus, configuration.research_analysts, configuration.backends)
  keeper.register_router('momentum', router, ['claude', 'deepseek'])
  stage = keeper.advance('momentum', 'Summary written to paper/summary.md')
"""

import datetime
import json
import threading
import zoneinfo
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from research_agent.backends import model_router as model_router_module
from research_agent.configuration import agent_configuration
from research_agent.research_analysts import project_stages
from research_agent.research_analysts import (
    research_analyst_store as research_analyst_store_module,
)
from research_agent.runtime import event as event_module
from research_agent.runtime import event_bus as event_bus_module
from research_agent.scheduling import cron_job
from research_agent.scheduling import cron_job_store
from research_agent.workspace import workspace_layout

_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')
HISTORY_FILE_NAME = 'stage_history.jsonl'
RESEARCH_ANALYST = 'research_analyst'
USER = 'user'
UPKEEP_STAGE = 'upkeep'
HANDOFF_STAGE = 'handoff'
UPKEEP_JOB_NAME = 'Monthly upkeep'
UPKEEP_MESSAGE = '[Monthly upkeep] Refresh the study as your Upkeep stage says: fetch the new month of data, rerun the tests and the results, rebuild the site snapshot and the target portfolios, commit, push only with github_push after the user approves, and republish the site with publish_site, which the user approves too. Then tell the user in a few lines what changed in the results and anything that went wrong.'


class StageError(ValueError):
    """A stage change that cannot be made, such as for a Research Analyst without a project."""


class ProjectStageKeeper:
    """The stages of every Research Analyst's project."""

    def __init__(
        self,
        store: research_analyst_store_module.ResearchAnalystStore,
        layout: workspace_layout.WorkspaceLayout,
        event_bus: event_bus_module.EventBus,
        defaults: agent_configuration.ResearchAnalystsConfiguration,
        backends: Mapping[str, agent_configuration.BackendConfiguration],
    ):
        """Creates the keeper.

        Args:
            store (research_analyst_store_module.ResearchAnalystStore): Where the Research Analysts' records, which hold their stages, are kept.
            layout (workspace_layout.WorkspaceLayout): Where each Research Analyst's stage history is kept.
            event_bus (event_bus_module.EventBus): Where stage changes are published.
            defaults (agent_configuration.ResearchAnalystsConfiguration): The planning and coding models.
            backends (Mapping[str, agent_configuration.BackendConfiguration]): Every backend, to find which offer those models.
        """
        self._store = store
        self._layout = layout
        self._event_bus = event_bus
        self._defaults = defaults
        self._backends = backends
        self._stages = project_stages.ProjectStages()
        self._routers: dict[str, model_router_module.ModelRouter] = {}
        self._lock = threading.Lock()

    def register_router(
        self,
        research_analyst_name: str,
        router: model_router_module.ModelRouter,
    ) -> None:
        """Remembers a Research Analyst's model router and gives it its stage's models.

        Args:
            research_analyst_name (str): The Research Analyst.
            router (model_router_module.ModelRouter): Its router.
        """
        self._routers[research_analyst_name] = router
        self._apply_models(research_analyst_name)

    def forget(self, research_analyst_name: str) -> None:
        """Forgets a retired Research Analyst's router.

        Args:
            research_analyst_name (str): The Research Analyst.
        """
        self._routers.pop(research_analyst_name, None)

    def stage(
        self, research_analyst_name: str
    ) -> project_stages.ProjectStage | None:
        """The stage a Research Analyst's project is in.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            project_stages.ProjectStage | None: The stage, or None for a Research Analyst without a project or with an unknown stage.
        """
        record = self._store.find(research_analyst_name)
        if record is None or record.stage is None:
            return None
        try:
            return self._stages.find(record.stage)
        except ValueError:
            return None

    def advance(
        self, research_analyst_name: str, summary: str
    ) -> project_stages.ProjectStage:
        """Moves a project from a stage without a gate to the next one, as the Research Analyst asks with complete_stage.

        Args:
            research_analyst_name (str): The Research Analyst.
            summary (str): What the finished stage produced.

        Returns:
            project_stages.ProjectStage: The new stage.

        Raises:
            StageError: The Research Analyst has no project, its stage has a gate, or it is in the last stage.
        """
        current = self._current(research_analyst_name)
        if current.gate:
            raise StageError(
                f"{current.title} is a gate: it needs the user's approval, which complete_stage asks for"
            )
        following = self._next_stage(research_analyst_name, current.name)
        if following is None:
            raise StageError(
                f'{current.title} is the last stage; it does not finish'
            )
        self._move(
            research_analyst_name, current, following, RESEARCH_ANALYST, summary
        )
        return following

    def pass_gate(
        self,
        research_analyst_name: str,
        gate_name: str,
        note: str,
    ) -> project_stages.ProjectStage | None:
        """Moves a project past a gate the user approved.

        Args:
            research_analyst_name (str): The Research Analyst.
            gate_name (str): The gate stage the approval was for.
            note (str): The user's note with the approval, or an empty string.

        Returns:
            project_stages.ProjectStage | None: The new stage, or None when the project is no longer at that gate, because the user moved it meanwhile.

        Raises:
            StageError: The Research Analyst has no project.
        """
        current = self._current(research_analyst_name)
        if current.name != gate_name or not current.gate:
            return None
        following = self._next_stage(research_analyst_name, current.name)
        if following is None:
            return None
        reason = 'Approved by the user'
        if note:
            reason = f'{reason}: {note}'
        self._move(research_analyst_name, current, following, USER, reason)
        return following

    def record_tradeable(
        self, research_analyst_name: str, tradeable: bool
    ) -> None:
        """Records whether the project's paper can become a trading or investment strategy.

        Args:
            research_analyst_name (str): The Research Analyst.
            tradeable (bool): The Research Analyst's verdict.

        Raises:
            StageError: The Research Analyst does not exist.
        """
        with self._lock:
            record = self._store.find(research_analyst_name)
            if record is None:
                raise StageError(
                    f'No Research Analyst named {research_analyst_name!r}'
                )
            self._store.save(record.model_copy(update={'tradeable': tradeable}))

    def set_stage(
        self,
        research_analyst_name: str,
        stage_name: str,
        reason: str,
    ) -> project_stages.ProjectStage:
        """Puts a project in any stage, as the user may at any time, forwards or back.

        Args:
            research_analyst_name (str): The Research Analyst.
            stage_name (str): The stage's short name.
            reason (str): Why, or an empty string.

        Returns:
            project_stages.ProjectStage: The new stage.

        Raises:
            StageError: The Research Analyst does not exist, or the stage is unknown.
        """
        record = self._store.find(research_analyst_name)
        if record is None:
            raise StageError(
                f'No Research Analyst named {research_analyst_name!r}'
            )
        try:
            target = self._stages.find(stage_name)
        except ValueError as error:
            raise StageError(str(error)) from error
        current = None
        if record.stage is not None:
            current = self._stages.find(record.stage)
        self._move(
            research_analyst_name,
            current,
            target,
            USER,
            reason or 'Set by the user',
        )
        return target

    def history(self, research_analyst_name: str) -> list[dict[str, Any]]:
        """Every stage change of a Research Analyst's project, oldest first.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            list[dict[str, Any]]: One entry per change, with at, from_stage, to_stage, by ("Research Analyst" or "user") and reason.
        """
        path = self._history_file(research_analyst_name)
        if not path.is_file():
            return []
        entries = []
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                entries.append(json.loads(line))
        return entries

    def prompt_text(self, research_analyst_name: str) -> str:
        """Describes the project's stage for the Research Analyst's system prompt.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            str: The section, or an empty string for a Research Analyst without a project.
        """
        record = self._store.find(research_analyst_name)
        stage = self.stage(research_analyst_name)
        if record is None or stage is None:
            return ''
        position = self._stages.position(stage.name)
        total = len(self._stages.all())
        since = record.stage_started_at[:10] or 'an unknown date'
        if stage.gate:
            finishing = 'This stage is a gate. When its work is done, call complete_stage with a summary for the user, then end your turn: the project moves on only when the user approves, and their decision arrives as a message. If they ask for changes, rework the stage and call complete_stage again.'
        elif self._stages.following(stage.name) is None:
            finishing = 'This is the last stage, so complete_stage is not used.'
        else:
            finishing = "When this stage's work is done and committed, call complete_stage with a short summary of what it produced; the project then moves to the next stage at once, and you carry on with it."
        lines = [
            "# Your project's stage",
            '',
            f'Your project is in stage {position} of {total}, {stage.title}, since {since}.',
            '',
            f'What to do in this stage: {stage.instructions}',
            '',
            finishing,
            'Work only on the current stage. The user may move the project to another stage at any time; this section always shows where it stands. Planning stages run on the stronger model and coding stages on the faster one, unless the user has chosen a model.',
            '',
            self._tradeable_text(record.tradeable),
            '',
            'The stages, with the three gates that wait for the user:',
            '',
        ]
        for number, each in enumerate(self._stages.all(), start=1):
            marker = ''
            if each.name == stage.name:
                marker = ' (you are here)'
            elif each.name == HANDOFF_STAGE and record.tradeable is False:
                marker = ' (skipped, because the paper cannot become a trading or investment strategy)'
            gate = ''
            if each.gate:
                gate = ', a gate'
            lines.append(
                f'{number}. {each.title}: {each.summary}{gate}{marker}'
            )
        return '\n'.join(lines)

    def stage_models(
        self,
        record: agent_configuration.ResearchAnalystConfiguration,
        stage: project_stages.ProjectStage | None,
    ) -> dict[str, str]:
        """Works out the model each of a Research Analyst's backends should use in a stage.

        Args:
            record (agent_configuration.ResearchAnalystConfiguration): The Research Analyst's record, for its backend order.
            stage (project_stages.ProjectStage | None): The stage, or None for no project.

        Returns:
            dict[str, str]: The stage's model for each backend that offers it, keyed by backend name; empty when the stage asks for none.
        """
        if stage is None:
            return {}
        model = self._defaults.planning_model
        if stage.work_kind == project_stages.CODING:
            model = self._defaults.coding_model
        if model is None:
            return {}
        models = {}
        for backend_name in record.backend_order:
            backend = self._backends.get(backend_name)
            if backend is None:
                continue
            if backend.model == model or model in backend.other_models:
                models[backend_name] = model
        return models

    def _tradeable_text(self, tradeable: bool | None) -> str:
        """Says what the Research Analyst decided about turning the paper into a strategy.

        Args:
            tradeable (bool | None): The Research Analyst's verdict, or None before it decided.

        Returns:
            str: One sentence for the system prompt.
        """
        if tradeable is None:
            return "You have not yet said whether the paper can become a trading or investment strategy; say so with complete_stage's tradeable argument when you finish the Adapt to India stage."
        if tradeable:
            return 'You decided the paper can become a trading or investment strategy, so the project goes through the Hand-off stage.'
        return 'You decided the paper cannot become a trading or investment strategy, so the project skips the Hand-off stage and goes from Publish to Upkeep.'

    def _next_stage(
        self, research_analyst_name: str, stage_name: str
    ) -> project_stages.ProjectStage | None:
        """Gives the stage a project moves to next, stepping over Hand-off when the paper is not tradeable.

        Args:
            research_analyst_name (str): The Research Analyst.
            stage_name (str): The stage it is leaving.

        Returns:
            project_stages.ProjectStage | None: The next stage, or None after the last.
        """
        following = self._stages.following(stage_name)
        if following is None or following.name != HANDOFF_STAGE:
            return following
        record = self._store.find(research_analyst_name)
        if record is not None and record.tradeable is False:
            return self._stages.following(HANDOFF_STAGE)
        return following

    def _current(
        self, research_analyst_name: str
    ) -> project_stages.ProjectStage:
        """The project's stage, which must exist.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            project_stages.ProjectStage: The stage.

        Raises:
            StageError: The Research Analyst does not exist or has no project stage.
        """
        stage = self.stage(research_analyst_name)
        if stage is None:
            raise StageError(
                f'{research_analyst_name} has no project stages; only a Research Analyst made for a project has them'
            )
        return stage

    def _move(
        self,
        research_analyst_name: str,
        current: project_stages.ProjectStage | None,
        target: project_stages.ProjectStage,
        by: str,
        reason: str,
    ) -> None:
        """Records a stage change, gives the Research Analyst the new stage's models and publishes the change.

        Args:
            research_analyst_name (str): The Research Analyst.
            current (project_stages.ProjectStage | None): The stage it leaves, or None.
            target (project_stages.ProjectStage): The stage it enters.
            by (str): RESEARCH_ANALYST or USER.
            reason (str): The summary or the user's reason.

        Raises:
            StageError: The Research Analyst does not exist.
        """
        now = datetime.datetime.now(_INDIA).isoformat(timespec='seconds')
        with self._lock:
            record = self._store.find(research_analyst_name)
            if record is None:
                raise StageError(
                    f'No Research Analyst named {research_analyst_name!r}'
                )
            changed = record.model_copy(
                update={
                    'stage': target.name,
                    'stage_started_at': now,
                }
            )
            self._store.save(changed)
            entry = {
                'at': now,
                'from_stage': None if current is None else current.name,
                'to_stage': target.name,
                'by': by,
                'reason': reason,
            }
            with self._history_file(research_analyst_name).open(
                'a', encoding='utf-8'
            ) as file:
                file.write(json.dumps(entry) + '\n')
        self._apply_models(research_analyst_name)
        if target.name == UPKEEP_STAGE:
            self._schedule_upkeep(research_analyst_name)
        self._event_bus.publish(
            event_module.Event.now(
                event_module.EventKind.PROJECT_STAGE,
                research_analyst_name,
                {
                    **entry,
                    'title': target.title,
                    'position': self._stages.position(target.name),
                    'gate': target.gate,
                },
            )
        )

    def _schedule_upkeep(self, research_analyst_name: str) -> None:
        """Adds the monthly upkeep job to the Research Analyst's schedule, unless it is there already.

        Args:
            research_analyst_name (str): The Research Analyst.
        """
        store = cron_job_store.CronJobStore(
            self._layout.cron_directory(research_analyst_name)
        )
        for job in store.jobs():
            if job.name == UPKEEP_JOB_NAME:
                return
        store.add(
            cron_job.CronJob.new(
                name=UPKEEP_JOB_NAME,
                kind=cron_job.AGENT,
                schedule=self._defaults.upkeep_schedule,
                run_at=None,
                text=UPKEEP_MESSAGE,
                created_by='built-in',
                catch_up=True,
            )
        )

    def _apply_models(self, research_analyst_name: str) -> None:
        """Gives a Research Analyst's router the models of its current stage.

        Args:
            research_analyst_name (str): The Research Analyst.
        """
        router = self._routers.get(research_analyst_name)
        record = self._store.find(research_analyst_name)
        if router is None or record is None:
            return
        router.set_stage_models(
            self.stage_models(record, self.stage(research_analyst_name))
        )

    def _history_file(self, research_analyst_name: str) -> Path:
        """Where a Research Analyst's stage changes are kept.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            Path: The file.
        """
        return (
            self._layout.research_analyst_directory(research_analyst_name)
            / HISTORY_FILE_NAME
        )
