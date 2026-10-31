"""Builds one analyst with its tools, model backend and turn runner.

Each milestone adds parts to an analyst, so this one class is where they are put together. Every backend in the analyst's backend_order becomes a route of the analyst's model router, most preferred first.

Typical usage example:

  analyst = AnalystBuilder(configuration, secrets, event_bus).build(analyst_configuration)
"""

import functools
import logging
import os
from collections.abc import Callable, Sequence
from pathlib import Path

from research_agent.agent import agent_loop
from research_agent.agent import agent_turn_runner
from research_agent.agent import context_compressor
from research_agent.agent import loop_guard
from research_agent.agent import prompt_builder
from research_agent.analysts import analyst_store
from research_agent.analysts import project_stage_keeper
from research_agent.attachments import attachment_store
from research_agent.backends import backend as backend_module
from research_agent.backends import claude_code_turn_runner
from research_agent.backends import claude_tool_bridge
from research_agent.backends import deepseek_backend
from research_agent.backends import model_router
from research_agent.backends import ollama_backend
from research_agent.backends import openai_compatible_backend
from research_agent.configuration import agent_configuration
from research_agent.configuration import research_analyst_database_addresses
from research_agent.configuration import secrets as secrets_module
from research_agent.extensions import installed_packages
from research_agent.extensions import mcp_client_manager
from research_agent.gateway import gateway_parts
from research_agent.jobs import job_runner as job_runner_module
from research_agent.jobs import job_store
from research_agent.journal import journal_reader
from research_agent.journal import secret_redactor
from research_agent.journal import usage_tracker as usage_tracker_module
from research_agent.knowledge import knowledge_base
from research_agent.market_data import market_data_reader
from research_agent.memory import checkpoints as checkpoints_module
from research_agent.memory import session_keeper
from research_agent.memory import session_search
from research_agent.memory import session_store
from research_agent.orders import test_order
from research_agent.orders import test_order_ledger
from research_agent.publishing import github_client
from research_agent.publishing import handoff_package_checker
from research_agent.publishing import push_preview
from research_agent.publishing import secret_scanner
from research_agent.publishing import site_previews
from research_agent.publishing import stage_requirement
from research_agent.requests import permission_gate
from research_agent.requests import permission_grants
from research_agent.requests import user_request_store
from research_agent.runtime import analyst_runtime
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import no_model_turn_runner
from research_agent.runtime import slash_commands
from research_agent.runtime import steering_inbox as steering_inbox_module
from research_agent.runtime import turn_runner
from research_agent.runtime import turn_slots
from research_agent.scheduling import built_in_jobs
from research_agent.scheduling import command_job_runner
from research_agent.scheduling import cron_job
from research_agent.scheduling import cron_job_store
from research_agent.scheduling import cron_scheduler
from research_agent.skills import skill_curator
from research_agent.skills import skill_library
from research_agent.skills import skill_usage
from research_agent.skills import skill_writer
from research_agent.subagents import subagent_library
from research_agent.subagents import subagent_runner
from research_agent.subagents import subagent_toolbox
from research_agent.tools import add_note_tool
from research_agent.tools import address_guard
from research_agent.tools import ask_user_tool
from research_agent.tools import bash_background_tool
from research_agent.tools import bash_check_tool
from research_agent.tools import bash_restart_tool
from research_agent.tools import bash_run_tool
from research_agent.tools import bash_sandbox
from research_agent.tools import bash_session
from research_agent.tools import browser_back_tool
from research_agent.tools import browser_click_tool
from research_agent.tools import browser_open_tool
from research_agent.tools import browser_screenshot_tool
from research_agent.tools import browser_session
from research_agent.tools import browser_snapshot_tool
from research_agent.tools import browser_tabs_tool
from research_agent.tools import browser_type_tool
from research_agent.tools import call_mcp_tool_tool
from research_agent.tools import check_handoff_package_tool
from research_agent.tools import complete_stage_tool
from research_agent.tools import cron_create_tool
from research_agent.tools import cron_delete_tool
from research_agent.tools import cron_list_tool
from research_agent.tools import delegate_task_tool
from research_agent.tools import edit_file_tool
from research_agent.tools import export_instruments_tool
from research_agent.tools import export_prices_tool
from research_agent.tools import find_files_tool
from research_agent.tools import get_time_tool
from research_agent.tools import github_create_repository_tool
from research_agent.tools import github_enable_pages_tool
from research_agent.tools import github_make_public_tool
from research_agent.tools import github_push_tool
from research_agent.tools import install_into_trading_agent_tool
from research_agent.tools import job_list_tool
from research_agent.tools import job_log_tool
from research_agent.tools import job_start_tool
from research_agent.tools import job_stop_tool
from research_agent.tools import load_skill_tool
from research_agent.tools import path_policy
from research_agent.tools import place_test_order_tool
from research_agent.tools import present_plan_tool
from research_agent.tools import preview_site_tool
from research_agent.tools import preview_test_order_tool
from research_agent.tools import propose_file_change_tool
from research_agent.tools import read_file_tool
from research_agent.tools import read_paper_tool
from research_agent.tools import record_gap_tool
from research_agent.tools import run_backtest_tool
from research_agent.tools import schedule_wakeup_tool
from research_agent.tools import screenshot_page_tool
from research_agent.tools import search_knowledge_tool
from research_agent.tools import search_papers_tool
from research_agent.tools import search_sessions_tool
from research_agent.tools import search_text_tool
from research_agent.tools import send_image_tool
from research_agent.tools import send_message_tool
from research_agent.tools import skill_archive_tool
from research_agent.tools import skill_create_tool
from research_agent.tools import skill_patch_tool
from research_agent.tools import tool as tool_module
from research_agent.tools import tool_call_executor
from research_agent.tools import tool_registry
from research_agent.tools import tool_search_tool
from research_agent.tools import view_image_tool
from research_agent.tools import view_paper_page_tool
from research_agent.tools import web_fetch_tool
from research_agent.tools import web_search_tool
from research_agent.tools import write_file_tool
from research_agent.workspace import gap_register
from research_agent.workspace import proposal_store
from research_agent.workspace import workspace_layout

_LOGGER = logging.getLogger(__name__)


class AnalystBuilder:
    """Puts an analyst together from the configuration."""

    def __init__(
        self,
        configuration: agent_configuration.AgentConfiguration,
        secrets: secrets_module.Secrets,
        event_bus: event_bus_module.EventBus,
        mcp_manager: mcp_client_manager.McpClientManager | None = None,
        usage_tracker: usage_tracker_module.UsageTracker | None = None,
    ):
        """Creates the builder.

        Args:
            configuration (agent_configuration.AgentConfiguration): The agent's configuration.
            secrets (secrets_module.Secrets): The secrets read from the environment and .env.
            event_bus (event_bus_module.EventBus): The bus every analyst publishes on.
            mcp_manager (mcp_client_manager.McpClientManager | None): The gateway's MCP connections, shared by every analyst, or None.
            usage_tracker (usage_tracker_module.UsageTracker | None): Today's model usage, for /usage, or None.
        """
        self._configuration = configuration
        self._secrets = secrets
        self._event_bus = event_bus
        self._mcp_manager = mcp_manager
        self._usage_tracker = usage_tracker
        self._analyst_parts: dict[str, gateway_parts.AnalystParts] = {}
        self._steering_inboxes: dict[
            str, steering_inbox_module.SteeringInbox
        ] = {}
        self._layout = workspace_layout.WorkspaceLayout(
            configuration.workspace_directory
        )
        self._proposal_store = proposal_store.ProposalStore(self._layout)
        self.user_request_store = user_request_store.UserRequestStore(
            self._layout
        )
        self.permission_grants = permission_grants.PermissionGrants(
            self._layout
        )
        self._permission_gate = permission_gate.PermissionGate(
            configuration.approvals.tools,
            configuration.approvals.expiry_minutes,
            self.user_request_store,
            self.permission_grants,
            event_bus,
            configuration.approvals.publishing_expiry_minutes,
        )
        self._attachment_store = attachment_store.AttachmentStore(self._layout)
        self._schedule_parts: dict[str, tuple] = {}
        self._skill_libraries: dict[str, skill_library.SkillLibrary] = {}
        self._roster: Callable[[], Sequence[str]] | None = None
        self._job_runners: dict[str, job_runner_module.JobRunner] = {}
        self._gap_register = gap_register.GapRegister(self._layout)
        self._market_data_reader = market_data_reader.MarketDataReader(
            configuration.tradingmachine_environment_file
        )
        self._turn_slots = turn_slots.TurnSlots(
            configuration.analysts.maximum_running
        )
        self._packages = installed_packages.InstalledPackages(
            self._layout.packages_directory
        )
        self._subagent_library = subagent_library.SubagentLibrary(
            self._layout.agents_directory,
            self._packages.agent_roots,
        )
        self._knowledge_base = knowledge_base.KnowledgeBase(
            self._layout.knowledge_directory,
            self._layout.knowledge_index_file,
        )
        self.stage_keeper = project_stage_keeper.ProjectStageKeeper(
            analyst_store.AnalystStore(
                self._layout,
                configuration.analysts,
                tuple(configuration.backends),
            ),
            self._layout,
            event_bus,
            configuration.analysts,
            configuration.backends,
        )
        publishing = configuration.publishing
        self._github_client = github_client.GitHubClient(
            publishing.github_owner, publishing.github_command
        )
        self._secret_scanner = secret_scanner.SecretScanner(
            secret_redactor.SecretRedactor.from_files(
                secrets, configuration.tradingmachine_environment_file
            )
        )
        self._push_preview = push_preview.PushPreview(
            self._github_client, self._secret_scanner
        )
        self._stage_requirement = stage_requirement.StageRequirement(
            self.stage_keeper
        )
        self._handoff_checker = handoff_package_checker.HandoffPackageChecker(
            self._secret_scanner
        )
        self._test_order_desk = test_order.TestOrder(
            self._market_data_reader,
            test_order_ledger.TestOrderLedger(self._layout),
            configuration.test_orders,
        )
        self.site_previews = site_previews.SitePreviews(
            self._layout, secrets.gateway_access_token
        )

    def build(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
    ) -> analyst_runtime.AnalystRuntime:
        """Builds one analyst.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.

        Returns:
            analyst_runtime.AnalystRuntime: The analyst, not yet running.
        """
        analyst_name = analyst_configuration.name
        self._steering_inboxes[analyst_name] = (
            steering_inbox_module.SteeringInbox(
                self._event_bus,
                analyst_name,
            )
        )
        checkpoints = checkpoints_module.Checkpoints(
            self._layout.checkpoint_repository(analyst_name),
            self._layout.analyst_directory(analyst_name),
        )
        store = session_store.SessionStore(
            self._layout.sessions_directory(analyst_name)
        )
        project_directory = self._layout.project_directory(analyst_name)
        project_directory.mkdir(parents=True, exist_ok=True)
        sandbox = bash_sandbox.BashSandbox(
            self._layout.scratch_directory(analyst_name),
            self._configuration.sandbox.hidden_paths,
            self._configuration.sandbox.passed_environment,
            project_directory,
            self._sandbox_fixed_environment(),
        )
        library = skill_library.SkillLibrary(
            self._layout.installed_skills_directory,
            self._layout.agent_skills_directory(analyst_name),
            environment=sandbox.environment(),
            package_skill_roots=self._packages.skill_roots,
        )
        self._skill_libraries[analyst_name] = library
        writer = skill_writer.SkillWriter(
            library,
            checkpoints,
            self._layout.skill_ledger_file(analyst_name),
        )
        jobs = cron_job_store.CronJobStore(
            self._layout.cron_directory(analyst_name)
        )
        built_ins = built_in_jobs.BuiltInJobs().jobs(
            analyst_configuration.heartbeat_minutes,
            analyst_configuration.rollover_time,
            analyst_configuration.scheduled_checks,
        )
        executor = self._executor(
            analyst_configuration,
            checkpoints,
            sandbox,
            library,
            writer,
            jobs,
            built_ins,
        )
        self._analyst_parts[analyst_name] = gateway_parts.AnalystParts(
            sessions=store,
            jobs=jobs,
            built_in_jobs=built_ins,
            skills=library,
            checkpoints=checkpoints,
            tools=executor.tool_registry,
        )
        runner = self._turn_runner(analyst_configuration, executor, store)
        keeper = None
        if isinstance(runner, model_router.ModelRouter):
            curator = skill_curator.SkillCurator(
                library,
                skill_usage.SkillUsageReader(
                    self._layout.skill_usage_file(analyst_name)
                ),
                writer,
                self._configuration.skills.archive_after_days,
            )
            keeper = session_keeper.SessionKeeper(
                analyst_name,
                runner,
                store,
                self._event_bus,
                curator,
            )
        return analyst_runtime.AnalystRuntime(
            analyst_configuration,
            self._event_bus,
            runner,
            executor.tool_registry,
            keeper,
            library,
            self._usage_tracker,
            self._steering_inboxes[analyst_name],
            slash_commands.CommandParts(
                subagent_library=self._subagent_library,
                journal_reader=journal_reader.JournalReader(
                    self._layout.analyst_directory(analyst_name) / 'journal'
                ),
            ),
            self._sleep_after_seconds(),
            self._turn_slots,
        )

    def _commit_author(self) -> str:
        """The author of analysts' commits as git shows it, for the prompt.

        Returns:
            str: Such as "Pramod Athani <pramod.athani@gmail.com>", or an empty string when [workbench] names no author.
        """
        settings = self._configuration.workbench
        if not settings.git_author_name or not settings.git_author_email:
            return ''
        return f'{settings.git_author_name} <{settings.git_author_email}>'

    def _git_environment(self) -> dict[str, str]:
        """git's author and committer variables for the commits analysts make, from [workbench].

        Returns:
            dict[str, str]: The variables that are set; empty when [workbench] names no author.
        """
        settings = self._configuration.workbench
        environment = {}
        if settings.git_author_name:
            environment['GIT_AUTHOR_NAME'] = settings.git_author_name
            environment['GIT_COMMITTER_NAME'] = settings.git_author_name
        if settings.git_author_email:
            environment['GIT_AUTHOR_EMAIL'] = settings.git_author_email
            environment['GIT_COMMITTER_EMAIL'] = settings.git_author_email
        return environment

    def _sandbox_fixed_environment(self) -> dict[str, str]:
        """The variables every sandbox is given whatever the gateway's environment: git's author and the Research Analysts' database addresses.

        Returns:
            dict[str, str]: Each variable's name and value.
        """
        environment = self._git_environment()
        addresses = research_analyst_database_addresses.ResearchAnalystDatabaseAddresses(
            self._configuration.research_analyst_databases,
            self._secrets,
        )
        environment.update(addresses.sandbox_environment())
        return environment

    def _sleep_after_seconds(self) -> float | None:
        """How long an analyst may sit idle before it falls asleep.

        Returns:
            float | None: Seconds, or None when analysts never sleep.
        """
        minutes = self._configuration.analysts.sleep_after_minutes
        if minutes == 0:
            return None
        return minutes * 60.0

    def analyst_parts(self) -> dict[str, gateway_parts.AnalystParts]:
        """The stores and tools of every analyst build() made, for the gateway's API.

        The dictionary is the builder's own, so an analyst built later appears in it for everyone holding it.

        Returns:
            dict[str, gateway_parts.AnalystParts]: The parts, keyed by analyst name.
        """
        return self._analyst_parts

    def job_runners(self) -> dict[str, job_runner_module.JobRunner]:
        """Each analyst's job runner, for the job watcher; the builder's own dictionary, so analysts built later appear in it.

        Returns:
            dict[str, job_runner_module.JobRunner]: The runners, keyed by analyst name.
        """
        return self._job_runners

    def set_roster(self, names: Callable[[], Sequence[str]]) -> None:
        """Tells the builder where to find the running analysts' names, which each prompt lists.

        Args:
            names (Callable[[], Sequence[str]]): Returns the names of the analysts now running.
        """
        self._roster = names

    def forget(self, analyst_name: str) -> None:
        """Drops what build() kept for an analyst that has been retired.

        Args:
            analyst_name (str): The analyst.
        """
        self._analyst_parts.pop(analyst_name, None)
        self._steering_inboxes.pop(analyst_name, None)
        self._skill_libraries.pop(analyst_name, None)
        self._schedule_parts.pop(analyst_name, None)
        self._job_runners.pop(analyst_name, None)
        self.stage_keeper.forget(analyst_name)

    def shared_parts(self) -> gateway_parts.SharedParts:
        """The parts every analyst shares, for the gateway's API.

        Returns:
            gateway_parts.SharedParts: The shared parts.
        """
        return gateway_parts.SharedParts(
            layout=self._layout,
            proposals=self._proposal_store,
            subagents=self._subagent_library,
            packages=self._packages,
            attachments=self._attachment_store,
        )

    def analyst_schedule(
        self,
        analyst: analyst_runtime.AnalystRuntime,
    ) -> cron_scheduler.AnalystSchedule:
        """What the cron scheduler needs for an analyst that build() made.

        Args:
            analyst (analyst_runtime.AnalystRuntime): The analyst.

        Returns:
            cron_scheduler.AnalystSchedule: Its jobs, built-in jobs, command runner and subagent runner.
        """
        jobs, built_ins, sandbox, subagents = self._schedule_parts[analyst.name]
        return cron_scheduler.AnalystSchedule(
            analyst=analyst,
            store=jobs,
            built_in_jobs=built_ins,
            command_runner=command_job_runner.CommandJobRunner(
                sandbox,
                self._configuration.sandbox.command_timeout_seconds,
            ),
            subagent_runner=subagents,
        )

    def _turn_runner(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
        executor: tool_call_executor.ToolCallExecutor,
        store: session_store.SessionStore,
    ) -> turn_runner.TurnRunner:
        """Builds a model router over every backend in the analyst's order.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.
            executor (tool_call_executor.ToolCallExecutor): The analyst's tool executor, shared by every backend.
            store (session_store.SessionStore): Where the router keeps the analyst's sessions.

        Returns:
            turn_runner.TurnRunner: The router, or a no-model runner when the analyst names no backend.
        """
        routes = []
        for backend_name in analyst_configuration.backend_order:
            backend_configuration = self._configuration.backends[backend_name]
            runner = self.backend_runner(
                analyst_configuration,
                backend_name,
                backend_configuration,
                executor,
                self._prompt_builder(analyst_configuration),
                self._configuration.agent.maximum_rounds,
                self._steering_inboxes[analyst_configuration.name],
            )
            routes.append(model_router.BackendRoute(backend_name, runner))
        if not routes:
            _LOGGER.warning(
                'Analyst %s has no backend; it will answer without a model',
                analyst_configuration.name,
            )
            return no_model_turn_runner.NoModelTurnRunner()
        router = model_router.ModelRouter(
            analyst_configuration.name,
            routes,
            self._event_bus,
            session_store=store,
            completed_calls=executor.completed_calls,
        )
        self.stage_keeper.register_router(analyst_configuration.name, router)
        return router

    def backend_runner(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
        backend_name: str,
        backend_configuration: agent_configuration.BackendConfiguration,
        executor: tool_call_executor.ToolCallExecutor,
        prompt: prompt_builder.PromptBuilder,
        maximum_rounds: int,
        steering_inbox: steering_inbox_module.SteeringInbox | None = None,
    ) -> turn_runner.TurnRunner:
        """Builds the turn runner for one backend, according to its kind.

        The analyst's own runners and its subagents' runners are both built here.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.
            backend_name (str): The backend's name in research_agent.toml.
            backend_configuration (agent_configuration.BackendConfiguration): Its settings.
            executor (tool_call_executor.ToolCallExecutor): The tool executor the runner calls tools through.
            prompt (prompt_builder.PromptBuilder): Builds the instructions; anything with a build() method returning a SystemPrompt.
            maximum_rounds (int): The most model calls one turn may make.
            steering_inbox (steering_inbox_module.SteeringInbox | None): The analyst's mid-turn messages, for the analyst's own runners; None for a subagent's.

        Returns:
            turn_runner.TurnRunner: The runner.
        """
        if backend_configuration.kind == 'claude_code':
            return self._claude_code_runner(
                analyst_configuration,
                backend_name,
                backend_configuration,
                executor,
                prompt,
                maximum_rounds,
                steering_inbox,
            )
        api_key = self._secrets.openai_api_key
        if backend_configuration.api_key_variable is not None:
            api_key = self._secrets.named(
                backend_configuration.api_key_variable
            )
        if backend_configuration.kind == 'deepseek':
            model_backend = deepseek_backend.DeepSeekBackend(
                backend_name,
                backend_configuration,
                api_key,
            )
        elif backend_configuration.kind == 'openai_compatible':
            model_backend = openai_compatible_backend.OpenAICompatibleBackend(
                backend_name,
                backend_configuration,
                api_key,
            )
        else:
            model_backend = ollama_backend.OllamaBackend(
                backend_name,
                backend_configuration,
            )
        return self._agent_loop_runner(
            analyst_configuration,
            model_backend,
            backend_configuration,
            executor,
            prompt,
            maximum_rounds,
            steering_inbox,
        )

    def _executor(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
        checkpoints: checkpoints_module.Checkpoints,
        sandbox: bash_sandbox.BashSandbox,
        library: skill_library.SkillLibrary,
        writer: skill_writer.SkillWriter,
        jobs: cron_job_store.CronJobStore,
        built_ins: list[cron_job.CronJob],
    ) -> tool_call_executor.ToolCallExecutor:
        """Builds the analyst's tools and the executor that runs them.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.
            checkpoints (checkpoints_module.Checkpoints): Snapshots the analyst's files before the file tools change them.
            sandbox (bash_sandbox.BashSandbox): The analyst's bash sandbox.
            library (skill_library.SkillLibrary): The analyst's skills, for load_skill.
            writer (skill_writer.SkillWriter): Changes the analyst's own skills.
            jobs (cron_job_store.CronJobStore): The analyst's scheduled jobs.
            built_ins (list[cron_job.CronJob]): The analyst's heartbeat and rollover jobs.

        Returns:
            tool_call_executor.ToolCallExecutor: The executor.
        """
        agent_settings = self._configuration.agent
        sandbox_settings = self._configuration.sandbox
        web_settings = self._configuration.web
        session = bash_session.BashSession(
            sandbox,
            sandbox_settings.command_timeout_seconds,
            sandbox_settings.maximum_output_characters,
        )
        analyst_directory = self._layout.analyst_directory(
            analyst_configuration.name
        )
        policy = path_policy.PathPolicy(
            analyst_directory,
            sandbox.hidden_paths(),
            sandbox.project_directory,
        )
        job_runner = job_runner_module.JobRunner(
            analyst_configuration.name,
            sandbox,
            job_store.JobStore(analyst_directory / 'jobs'),
            self._layout.scratch_directory(analyst_configuration.name),
        )
        self._job_runners[analyst_configuration.name] = job_runner
        browser = browser_session.BrowserSession(
            analyst_directory / 'browser_profile',
            self._layout.scratch_directory(analyst_configuration.name)
            / 'screenshots',
            address_guard.AddressGuard(),
            self._configuration.browser,
        )
        tools = [
            get_time_tool.GetTimeTool(),
            propose_file_change_tool.ProposeFileChangeTool(
                self._proposal_store,
                analyst_configuration.name,
            ),
            bash_run_tool.BashRunTool(session),
            bash_restart_tool.BashRestartTool(session),
            bash_background_tool.BashBackgroundTool(session),
            bash_check_tool.BashCheckTool(session),
            job_start_tool.JobStartTool(job_runner),
            job_list_tool.JobListTool(job_runner),
            job_log_tool.JobLogTool(job_runner),
            job_stop_tool.JobStopTool(job_runner),
            read_file_tool.ReadFileTool(policy),
            write_file_tool.WriteFileTool(policy, checkpoints),
            edit_file_tool.EditFileTool(policy, checkpoints),
            add_note_tool.AddNoteTool(
                self._layout.notes_directory(analyst_configuration.name),
                checkpoints,
            ),
            search_sessions_tool.SearchSessionsTool(
                session_search.SessionSearch(analyst_directory)
            ),
            load_skill_tool.LoadSkillTool(library),
            search_knowledge_tool.SearchKnowledgeTool(self._knowledge_base),
            cron_create_tool.CronCreateTool(jobs),
            cron_list_tool.CronListTool(jobs, built_ins),
            cron_delete_tool.CronDeleteTool(jobs),
            schedule_wakeup_tool.ScheduleWakeupTool(jobs),
            send_message_tool.SendMessageTool(
                self._event_bus,
                analyst_configuration.name,
            ),
            send_image_tool.SendImageTool(
                policy,
                self._attachment_store,
                self._event_bus,
                analyst_configuration.name,
            ),
            view_image_tool.ViewImageTool(
                policy,
                conversion_directory=self._layout.scratch_directory(
                    analyst_configuration.name
                )
                / 'screenshots',
            ),
            screenshot_page_tool.ScreenshotPageTool(
                policy,
                self._layout.scratch_directory(analyst_configuration.name)
                / 'screenshots',
            ),
            find_files_tool.FindFilesTool(policy),
            read_paper_tool.ReadPaperTool(policy),
            record_gap_tool.RecordGapTool(
                self._gap_register, analyst_configuration.name
            ),
            export_instruments_tool.ExportInstrumentsTool(
                self._market_data_reader, policy
            ),
            export_prices_tool.ExportPricesTool(
                self._market_data_reader, policy
            ),
            run_backtest_tool.RunBacktestTool(sandbox, policy),
            complete_stage_tool.CompleteStageTool(
                self.stage_keeper,
                self.user_request_store,
                self._event_bus,
                analyst_configuration.name,
            ),
            *self._output_tools(analyst_configuration.name, sandbox, policy),
            view_paper_page_tool.ViewPaperPageTool(
                policy,
                self._layout.scratch_directory(analyst_configuration.name)
                / 'screenshots',
            ),
            search_papers_tool.SearchPapersTool(web_settings.searxng_base_url),
            search_text_tool.SearchTextTool(policy),
            skill_create_tool.SkillCreateTool(writer),
            skill_patch_tool.SkillPatchTool(writer),
            skill_archive_tool.SkillArchiveTool(writer),
            web_search_tool.WebSearchTool(
                web_settings.searxng_base_url,
                web_settings.search_result_limit,
            ),
            web_fetch_tool.WebFetchTool(
                web_settings.fetch_timeout_seconds,
                web_settings.maximum_page_characters,
            ),
            browser_open_tool.BrowserOpenTool(browser),
            browser_snapshot_tool.BrowserSnapshotTool(browser),
            browser_click_tool.BrowserClickTool(browser),
            browser_type_tool.BrowserTypeTool(browser),
            browser_screenshot_tool.BrowserScreenshotTool(
                browser,
                analyst_directory,
            ),
            browser_back_tool.BrowserBackTool(browser),
            browser_tabs_tool.BrowserTabsTool(browser),
        ]
        if self._mcp_manager is not None and self._mcp_manager.connections:
            tools.append(tool_search_tool.ToolSearchTool(self._mcp_manager))
            tools.append(call_mcp_tool_tool.CallMcpToolTool(self._mcp_manager))
        subagents = self._subagent_runner(analyst_configuration, sandbox, tools)
        tools.append(delegate_task_tool.DelegateTaskTool(subagents))
        tools.append(
            ask_user_tool.AskUserTool(
                self.user_request_store,
                self._event_bus,
                analyst_configuration.name,
            )
        )
        tools.append(
            present_plan_tool.PresentPlanTool(
                self.user_request_store,
                self._event_bus,
                analyst_configuration.name,
            )
        )
        self._schedule_parts[analyst_configuration.name] = (
            jobs,
            built_ins,
            sandbox,
            subagents,
        )
        registry = tool_registry.ToolRegistry(
            tools,
            timeout_seconds=agent_settings.tool_timeout_seconds,
        )
        return tool_call_executor.ToolCallExecutor(
            analyst_configuration.name,
            registry,
            self._event_bus,
            loop_guard.LoopGuard(agent_settings.maximum_identical_tool_calls),
            self._permission_gate,
        )

    def _subagent_runner(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
        sandbox: bash_sandbox.BashSandbox,
        analyst_tools: list,
    ) -> subagent_runner.SubagentRunner:
        """Builds the runner that carries out the analyst's delegated tasks.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.
            sandbox (bash_sandbox.BashSandbox): The analyst's sandbox, in which each task gets a fresh bash session.
            analyst_tools (list): The analyst's tools, which subagents share; delegate_task is not among them yet, so it can never be given to a subagent.

        Returns:
            subagent_runner.SubagentRunner: The runner.
        """
        agent_settings = self._configuration.agent
        sandbox_settings = self._configuration.sandbox
        toolbox = subagent_toolbox.SubagentToolbox(
            list(analyst_tools),
            functools.partial(
                bash_session.BashSession,
                sandbox,
                sandbox_settings.command_timeout_seconds,
                sandbox_settings.maximum_output_characters,
            ),
            agent_settings.tool_timeout_seconds,
        )
        return subagent_runner.SubagentRunner(
            analyst_configuration.name,
            self._subagent_library,
            toolbox,
            functools.partial(self.backend_runner, analyst_configuration),
            analyst_configuration.backend_order,
            self._configuration.backends,
            self._event_bus,
            agent_settings.maximum_identical_tool_calls,
            self._permission_gate,
        )

    def _claude_code_runner(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
        backend_name: str,
        backend_configuration: agent_configuration.BackendConfiguration,
        executor: tool_call_executor.ToolCallExecutor,
        prompt: prompt_builder.PromptBuilder,
        maximum_rounds: int,
        steering_inbox: steering_inbox_module.SteeringInbox | None = None,
    ) -> claude_code_turn_runner.ClaudeCodeTurnRunner:
        """Builds a Claude Code session for an analyst or one of its subagents.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.
            backend_name (str): The backend's name in research_agent.toml.
            backend_configuration (agent_configuration.BackendConfiguration): Its settings.
            executor (tool_call_executor.ToolCallExecutor): The tool executor.
            prompt (prompt_builder.PromptBuilder): Builds the instructions.
            maximum_rounds (int): The most model calls one turn may make.
            steering_inbox (steering_inbox_module.SteeringInbox | None): The analyst's mid-turn messages, for the analyst's own runners; None for a subagent's.

        Returns:
            claude_code_turn_runner.ClaudeCodeTurnRunner: The runner.
        """
        working_directory = self._layout.scratch_directory(
            analyst_configuration.name
        )
        settings = claude_code_turn_runner.ClaudeCodeSettings(
            prompt_builder=prompt,
            oauth_token=self._secrets.claude_code_oauth_token,
            working_directory=working_directory.resolve(),
            maximum_rounds=maximum_rounds,
            sessions_directory=self._claude_sessions_directory(),
            compression_threshold=self._configuration.agent.compression_threshold,
            emergency_compression_threshold=self._configuration.agent.emergency_compression_threshold,
        )
        return claude_code_turn_runner.ClaudeCodeTurnRunner(
            analyst_configuration.name,
            backend_name,
            backend_configuration,
            claude_tool_bridge.ClaudeToolBridge(executor),
            self._event_bus,
            settings,
            steering_inbox,
        )

    def _claude_sessions_directory(self) -> Path:
        """Where Claude Code keeps its session files.

        Returns:
            Path: The projects folder inside CLAUDE_CONFIG_DIR, or inside ~/.claude when that is not set.
        """
        configuration_directory = os.environ.get('CLAUDE_CONFIG_DIR')
        if configuration_directory:
            return Path(configuration_directory) / 'projects'
        return Path.home() / '.claude' / 'projects'

    def _agent_loop_runner(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
        model_backend: backend_module.ModelBackend,
        backend_configuration: agent_configuration.BackendConfiguration,
        executor: tool_call_executor.ToolCallExecutor,
        prompt: prompt_builder.PromptBuilder,
        maximum_rounds: int,
        steering_inbox: steering_inbox_module.SteeringInbox | None = None,
    ) -> agent_turn_runner.AgentTurnRunner:
        """Builds an agent loop, with its own conversation and compressor, on a model backend.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.
            model_backend (backend_module.ModelBackend): The model the loop asks.
            backend_configuration (agent_configuration.BackendConfiguration): Its settings, for the context window.
            executor (tool_call_executor.ToolCallExecutor): The tool executor.
            prompt (prompt_builder.PromptBuilder): Builds the instructions.
            maximum_rounds (int): The most model calls one turn may make.
            steering_inbox (steering_inbox_module.SteeringInbox | None): The analyst's mid-turn messages, for the analyst's own runners; None for a subagent's.

        Returns:
            agent_turn_runner.AgentTurnRunner: The runner.
        """
        agent_settings = self._configuration.agent
        compressor = context_compressor.ContextCompressor(
            analyst_configuration.name,
            backend_configuration.context_window,
            agent_settings.compression_threshold,
            agent_settings.emergency_compression_threshold,
            self._event_bus,
        )
        loop = agent_loop.AgentLoop(
            analyst_configuration.name,
            model_backend,
            executor,
            self._event_bus,
            maximum_rounds,
            compressor,
            steering_inbox,
        )
        return agent_turn_runner.AgentTurnRunner(
            loop,
            prompt,
            backend_configuration.context_window,
        )

    def _output_tools(
        self,
        analyst_name: str,
        sandbox: bash_sandbox.BashSandbox,
        policy: path_policy.PathPolicy,
    ) -> list[tool_module.Tool]:
        """Builds the tools that take a study off the machine: site previews, GitHub, the trading-agent hand-off and test orders.

        Args:
            analyst_name (str): The analyst.
            sandbox (bash_sandbox.BashSandbox): The analyst's sandbox, for its project folder.
            policy (path_policy.PathPolicy): The analyst's file rules.

        Returns:
            list[tool_module.Tool]: The tools.
        """
        project_directory = sandbox.project_directory
        gateway = self._configuration.gateway
        return [
            preview_site_tool.PreviewSiteTool(
                self.site_previews,
                project_directory,
                analyst_name,
                f'http://{gateway.host}:{gateway.port}',
            ),
            github_create_repository_tool.GitHubCreateRepositoryTool(
                self._github_client, project_directory
            ),
            github_push_tool.GitHubPushTool(
                self._github_client, self._push_preview, project_directory
            ),
            github_make_public_tool.GitHubMakePublicTool(
                self._github_client,
                self._secret_scanner,
                self._stage_requirement,
                project_directory,
                analyst_name,
            ),
            github_enable_pages_tool.GitHubEnablePagesTool(
                self._github_client,
                self._stage_requirement,
                project_directory,
                analyst_name,
            ),
            check_handoff_package_tool.CheckHandoffPackageTool(
                self._handoff_checker, policy
            ),
            install_into_trading_agent_tool.InstallIntoTradingAgentTool(
                self._handoff_checker,
                self._stage_requirement,
                policy,
                self._configuration.publishing.trading_agent_command,
                analyst_name,
            ),
            preview_test_order_tool.PreviewTestOrderTool(self._test_order_desk),
            place_test_order_tool.PlaceTestOrderTool(
                self._test_order_desk, analyst_name
            ),
        ]

    def _prompt_builder(
        self,
        analyst_configuration: agent_configuration.AnalystConfiguration,
    ) -> prompt_builder.PromptBuilder:
        """Builds the prompt builder for an analyst, with the skill library build() made for it.

        Args:
            analyst_configuration (agent_configuration.AnalystConfiguration): The analyst's settings.

        Returns:
            prompt_builder.PromptBuilder: The builder.
        """
        return prompt_builder.PromptBuilder(
            self._layout,
            analyst_configuration.name,
            self._skill_libraries.get(analyst_configuration.name),
            self._mcp_manager,
            self._subagent_library,
            functools.partial(
                self._other_analyst_names, analyst_configuration.name
            ),
            self._layout.project_directory(
                analyst_configuration.name
            ).resolve(),
            self._commit_author(),
            functools.partial(
                self.stage_keeper.prompt_text, analyst_configuration.name
            ),
        )

    def _other_analyst_names(self, analyst_name: str) -> list[str]:
        """The running analysts other than one.

        Args:
            analyst_name (str): The analyst to leave out.

        Returns:
            list[str]: The other running analysts' names, oldest first, or none before set_roster() is called.
        """
        names = []
        if self._roster is None:
            return names
        for name in self._roster():
            if name != analyst_name:
                names.append(name)
        return names
