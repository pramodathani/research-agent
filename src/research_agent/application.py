"""Builds every component of research-agent and runs the chosen command.

Typical usage example:

  Application().run()
"""

import asyncio
import logging
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

import uvicorn

from research_agent import command_line
from research_agent import research_analyst_builder
from research_agent.channels import notification_formatter
from research_agent.channels import pairing_store
from research_agent.channels import telegram_api
from research_agent.channels import telegram_channel
from research_agent.channels import telegram_commands
from research_agent.channels import telegram_requests
from research_agent.client import app_commands
from research_agent.client import checkpoint_commands
from research_agent.client import mcp_commands
from research_agent.client import message_client
from research_agent.client import package_commands
from research_agent.client import pairing_commands
from research_agent.client import proposal_commands
from research_agent.client import research_analyst_commands
from research_agent.client import skill_commands
from research_agent.client import subagent_commands
from research_agent.configuration import agent_configuration
from research_agent.configuration import configuration_loader
from research_agent.configuration import research_analyst_database_addresses
from research_agent.configuration import secrets as secrets_module
from research_agent.devices import device_store
from research_agent.devices import firebase_sender
from research_agent.devices import push_channel
from research_agent.doctor import doctor
from research_agent.extensions import app_catalog
from research_agent.extensions import hook_runner
from research_agent.extensions import installed_packages
from research_agent.extensions import mcp_client_manager
from research_agent.extensions import mcp_server_configuration
from research_agent.extensions import systemd_user_units
from research_agent.gateway import access_guard
from research_agent.gateway import gateway_application
from research_agent.gateway import token_redacting_filter
from research_agent.gateway.routes import app_routes
from research_agent.gateway.routes import attachment_routes
from research_agent.gateway.routes import channel_routes
from research_agent.gateway.routes import device_routes
from research_agent.gateway.routes import extension_routes
from research_agent.gateway.routes import file_routes
from research_agent.gateway.routes import memory_routes
from research_agent.gateway.routes import project_routes
from research_agent.gateway.routes import request_routes
from research_agent.gateway.routes import research_analyst_routes
from research_agent.gateway.routes import roster_routes
from research_agent.gateway.routes import route_group
from research_agent.gateway.routes import schedule_routes
from research_agent.gateway.routes import site_preview_routes
from research_agent.gateway.routes import system_routes
from research_agent.gateway.routes import visitor_report_routes
from research_agent.jobs import job_watcher
from research_agent.journal import secret_redactor
from research_agent.journal import trade_journal
from research_agent.journal import usage_tracker as usage_tracker_module
from research_agent.memory import checkpoints as checkpoints_module
from research_agent.requests import request_expiry_watcher
from research_agent.requests import user_request_responder
from research_agent.research_analysts import research_analyst_registry
from research_agent.research_analysts import research_analyst_store
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import research_analyst_runtime
from research_agent.scheduling import cron_scheduler
from research_agent.skills import skill_usage
from research_agent.subagents import subagent_library
from research_agent.terminal import gateway_client
from research_agent.terminal import prompt_history
from research_agent.terminal import terminal_application
from research_agent.terminal import terminal_settings
from research_agent.tools import bash_sandbox
from research_agent.workspace import proposal_store
from research_agent.workspace import workspace_layout

_LOG_FORMAT = '%(asctime)s %(levelname)s %(name)s: %(message)s'


class Application:
    """The whole of research-agent: its configuration, Research Analysts and gateway."""

    def __init__(self, argument_list: Sequence[str] | None = None):
        """Creates the application without reading or starting anything.

        Args:
            argument_list (Sequence[str] | None): The command-line arguments, or None to read them from sys.argv.
        """
        self._argument_list = argument_list

    def run(self) -> None:
        """Reads the configuration and runs the chosen command until it ends.

        The process exits with status 2 when the configuration is invalid, and with the command's own status after the terminal program, `doctor`, `send`, `-p`, `proposals`, `checkpoints`, `skills`, `packages`, `subagents` and `mcp`.
        """
        arguments = command_line.CommandLine().parse(self._argument_list)
        log_level = logging.INFO
        if arguments.command != 'serve':
            log_level = logging.WARNING
        logging.basicConfig(level=log_level, format=_LOG_FORMAT)
        loader = configuration_loader.ConfigurationLoader(
            arguments.configuration
        )
        try:
            configuration = loader.load()
        except configuration_loader.ConfigurationError as error:
            print(error, file=sys.stderr)
            sys.exit(2)
        secrets = secrets_module.Secrets()
        layout = workspace_layout.WorkspaceLayout(
            configuration.workspace_directory
        )
        store = research_analyst_store.ResearchAnalystStore(
            layout,
            configuration.research_analysts,
            tuple(configuration.backends),
        )
        try:
            store.ensure_first()
            research_analyst_names = [record.name for record in store.active()]
        except research_analyst_store.ResearchAnalystStoreError as error:
            print(error, file=sys.stderr)
            sys.exit(2)
        for created in layout.create_missing(research_analyst_names):
            logging.getLogger(__name__).info(
                'Created %s from its template', created
            )
        if arguments.command == 'doctor':
            sys.exit(
                doctor.Doctor(
                    configuration, secrets, research_analyst_names
                ).run()
            )
        if arguments.command == 'send':
            client = message_client.MessageClient(
                f'http://{configuration.gateway.host}:{configuration.gateway.port}',
                secrets.gateway_access_token,
            )
            sys.exit(
                asyncio.run(
                    client.send(arguments.research_analyst, arguments.text)
                )
            )
        if arguments.command == 'research-analysts':
            commands = research_analyst_commands.ResearchAnalystCommands(
                f'http://{configuration.gateway.host}:{configuration.gateway.port}',
                secrets.gateway_access_token,
            )
            if arguments.research_analyst_action == 'new':
                sys.exit(
                    asyncio.run(
                        commands.create(
                            arguments.name,
                            arguments.project,
                            arguments.source,
                            arguments.instructions,
                        )
                    )
                )
            if arguments.research_analyst_action == 'retire':
                sys.exit(asyncio.run(commands.retire(arguments.name)))
            if arguments.research_analyst_action == 'restore':
                sys.exit(asyncio.run(commands.restore(arguments.name)))
            if arguments.research_analyst_action == 'stage':
                sys.exit(
                    asyncio.run(
                        commands.set_stage(
                            arguments.name,
                            arguments.stage,
                            arguments.reason,
                        )
                    )
                )
            sys.exit(asyncio.run(commands.list()))
        if arguments.command == 'print':
            client = message_client.MessageClient(
                f'http://{configuration.gateway.host}:{configuration.gateway.port}',
                secrets.gateway_access_token,
                output_format=arguments.output_format,
            )
            text = arguments.print_text
            if not sys.stdin.isatty():
                piped = sys.stdin.read().strip()
                if piped:
                    text = f'{piped}\n\n{text}'
            sys.exit(
                asyncio.run(
                    client.send(
                        arguments.chosen_research_analyst or 'general', text
                    )
                )
            )
        if arguments.command == 'terminal':
            sys.exit(
                self._terminal(
                    f'http://{configuration.gateway.host}:{configuration.gateway.port}',
                    secrets.gateway_access_token,
                    arguments.chosen_research_analyst,
                )
            )
        if arguments.command == 'proposals':
            commands = proposal_commands.ProposalCommands(
                proposal_store.ProposalStore(layout)
            )
            sys.exit(
                commands.run(
                    arguments.proposal_action,
                    vars(arguments).get('proposal_id'),
                )
            )
        if arguments.command == 'checkpoints':
            if arguments.research_analyst not in research_analyst_names:
                print(
                    f'No Research Analyst named {arguments.research_analyst!r}',
                    file=sys.stderr,
                )
                sys.exit(1)
            commands = checkpoint_commands.CheckpointCommands(
                checkpoints_module.Checkpoints(
                    layout.checkpoint_repository(arguments.research_analyst),
                    layout.research_analyst_directory(
                        arguments.research_analyst
                    ),
                )
            )
            sys.exit(
                commands.run(
                    arguments.checkpoint_action,
                    vars(arguments).get('checkpoint_id'),
                    vars(arguments).get('limit', 20),
                )
            )
        if arguments.command == 'skills':
            addresses = research_analyst_database_addresses.ResearchAnalystDatabaseAddresses(
                configuration.research_analyst_databases,
                secrets,
            )
            sandbox = bash_sandbox.BashSandbox(
                layout.root,
                [],
                configuration.sandbox.passed_environment,
                fixed_environment=addresses.sandbox_environment(),
            )
            commands = skill_commands.SkillCommands(
                layout,
                research_analyst_names,
                sandbox.environment(),
            )
            sys.exit(
                commands.run(
                    arguments.skill_action,
                    vars(arguments).get('source'),
                    vars(arguments).get('replace', False),
                )
            )
        packages = installed_packages.InstalledPackages(
            layout.packages_directory
        )
        if arguments.command == 'packages':
            commands = package_commands.PackageCommands(packages)
            argument = vars(arguments).get('source') or vars(arguments).get(
                'name'
            )
            sys.exit(
                commands.run(
                    arguments.package_action,
                    argument,
                    vars(arguments).get('replace', False),
                )
            )
        if arguments.command == 'apps':
            commands = app_commands.AppCommands(
                app_catalog.AppCatalog(
                    packages,
                    systemd_user_units.SystemdUserUnits(),
                )
            )
            if arguments.app_action == 'enable':
                sys.exit(asyncio.run(commands.enable(arguments.package)))
            if arguments.app_action == 'disable':
                sys.exit(asyncio.run(commands.disable(arguments.package)))
            sys.exit(asyncio.run(commands.list()))
        if arguments.command == 'pairing':
            commands = pairing_commands.PairingCommands(
                pairing_store.PairingStore(layout.telegram_pairing_file),
                configuration.telegram.default_research_analyst,
            )
            if arguments.pairing_action == 'approve':
                sys.exit(commands.approve(arguments.code))
            if arguments.pairing_action == 'revoke':
                sys.exit(commands.revoke(arguments.chat_id))
            sys.exit(commands.list())
        if arguments.command == 'subagents':
            library = subagent_library.SubagentLibrary(
                layout.agents_directory,
                packages.agent_roots,
            )
            sys.exit(subagent_commands.SubagentCommands(library).list())
        try:
            mcp_servers = mcp_server_configuration.McpConfigurationReader(
                configuration.mcp_servers_file
            ).read_with_packages(packages.mcp_files())
        except mcp_server_configuration.McpConfigurationError as error:
            print(error, file=sys.stderr)
            sys.exit(2)
        manager = mcp_client_manager.McpClientManager(mcp_servers)
        if arguments.command == 'mcp':
            sys.exit(asyncio.run(mcp_commands.McpCommands(manager).list()))
        self._serve(configuration, secrets, manager, packages)

    def _terminal(
        self,
        base_url: str,
        access_token: str,
        research_analyst_name: str | None,
    ) -> int:
        """Runs the terminal program until the user leaves it.

        Args:
            base_url (str): The gateway's address.
            access_token (str): The gateway's access token.
            research_analyst_name (str | None): The Research Analyst to open on, or None for the one used last.

        Returns:
            int: 0 when the user left normally, 1 when the gateway refused the token.
        """
        settings = terminal_settings.TerminalSettings.load()
        history = prompt_history.PromptHistory(
            terminal_settings.TerminalSettings.state_directory() / 'history'
        )
        program = terminal_application.TerminalApplication(
            gateway_client.GatewayClient(base_url, access_token),
            settings,
            history,
            research_analyst_name,
        )
        exit_code = program.run()
        if program.problem is not None:
            print(program.problem, file=sys.stderr)
        return exit_code or 0

    def _serve(
        self,
        configuration: agent_configuration.AgentConfiguration,
        secrets: secrets_module.Secrets,
        manager: mcp_client_manager.McpClientManager,
        packages: installed_packages.InstalledPackages,
    ) -> None:
        """Builds the Research Analysts and the gateway and serves until stopped.

        Args:
            configuration (agent_configuration.AgentConfiguration): The agent's configuration.
            secrets (secrets_module.Secrets): The secrets read from the environment and .env.
            manager (mcp_client_manager.McpClientManager): The MCP connections, run beside the Research Analysts.
            packages (installed_packages.InstalledPackages): The installed packages, whose hooks run beside the user's.
        """
        event_bus = event_bus_module.EventBus()
        layout = workspace_layout.WorkspaceLayout(
            configuration.workspace_directory
        )
        store = research_analyst_store.ResearchAnalystStore(
            layout,
            configuration.research_analysts,
            tuple(configuration.backends),
        )
        active_names = [record.name for record in store.active()]
        model_usage = usage_tracker_module.UsageTracker(
            event_bus,
            layout,
            active_names,
            configuration.backends,
        )
        builder = research_analyst_builder.ResearchAnalystBuilder(
            configuration,
            secrets,
            event_bus,
            manager,
            model_usage,
        )
        registry = research_analyst_registry.ResearchAnalystRegistry(
            store, builder, layout, event_bus
        )
        registry.load()
        research_analysts = registry.research_analysts
        guard = access_guard.AccessGuard(secrets.gateway_access_token)
        responder = user_request_responder.UserRequestResponder(
            builder.user_request_store,
            event_bus,
            research_analysts,
            registry.tool_registries,
            builder.permission_grants,
            builder.stage_keeper,
        )
        redactor = secret_redactor.SecretRedactor.from_files(
            secrets,
            configuration.tradingmachine_environment_file,
            [
                Path('.env'),
            ],
        )
        journal = trade_journal.TradeJournal(
            event_bus,
            layout,
            redactor,
        )
        scheduler = cron_scheduler.CronScheduler(
            registry.schedules,
            event_bus,
            redactor,
        )
        hooks = hook_runner.HookRunner(
            event_bus,
            layout.hooks_directory,
            packages,
            redactor,
        )
        skill_uses = skill_usage.SkillUsageTracker(
            event_bus,
            layout,
        )
        pairing = pairing_store.PairingStore(layout.telegram_pairing_file)
        telegram = self._telegram_channel(
            configuration,
            secrets,
            builder,
            research_analysts,
            event_bus,
            pairing,
            responder,
            registry,
        )
        workers = [
            journal,
            skill_uses,
            model_usage,
            manager,
            hooks,
            scheduler,
            request_expiry_watcher.RequestExpiryWatcher(
                builder.user_request_store,
                responder,
            ),
            job_watcher.JobWatcher(research_analysts, builder.job_runners()),
        ]
        if telegram is not None:
            workers.append(telegram)
        phones = device_store.DeviceStore(layout.phone_devices_file)
        push, push_problem = self._push_channel(
            configuration, secrets, event_bus, phones
        )
        if push is not None:
            workers.append(push)
        route_groups = self._route_groups(
            configuration,
            builder,
            research_analysts,
            guard,
            scheduler,
            model_usage,
            manager,
            redactor,
            pairing,
            bool(secrets.telegram_bot_token),
            telegram,
            responder,
        )
        route_groups.append(
            device_routes.DeviceRoutes(guard, phones, push, push_problem)
        )
        route_groups.append(roster_routes.RosterRoutes(guard, registry))
        route_groups.append(
            project_routes.ProjectRoutes(
                guard,
                registry,
                builder.stage_keeper,
                builder.user_request_store,
                builder.site_previews,
                builder.published_website,
                builder.visitor_report,
            )
        )
        route_groups.append(
            site_preview_routes.SitePreviewRoutes(builder.site_previews)
        )
        route_groups.append(
            visitor_report_routes.VisitorReportRoutes(builder.visitor_report)
        )
        gateway = gateway_application.GatewayApplication(
            event_bus,
            research_analysts,
            guard,
            workers,
            redactor,
            secrets.webhook_token,
            route_groups,
            configuration.gateway.frontend_directory,
            configuration.gateway.allowed_origins,
            registry,
        )
        server_configuration = uvicorn.Config(
            gateway.build(),
            host=configuration.gateway.host,
            port=configuration.gateway.port,
        )
        token_redacting_filter.TokenRedactingFilter().install()
        try:
            uvicorn.Server(server_configuration).run()
        except KeyboardInterrupt:
            return

    def _route_groups(
        self,
        configuration: agent_configuration.AgentConfiguration,
        builder: research_analyst_builder.ResearchAnalystBuilder,
        research_analysts: Mapping[
            str, research_analyst_runtime.ResearchAnalystRuntime
        ],
        guard: access_guard.AccessGuard,
        scheduler: cron_scheduler.CronScheduler,
        model_usage: usage_tracker_module.UsageTracker,
        manager: mcp_client_manager.McpClientManager,
        redactor: secret_redactor.SecretRedactor,
        pairing: pairing_store.PairingStore,
        telegram_token_present: bool,
        telegram: telegram_channel.TelegramChannel | None,
        responder: user_request_responder.UserRequestResponder,
    ) -> list[route_group.RouteGroup]:
        """Creates every route group of the gateway's API.

        Args:
            configuration (agent_configuration.AgentConfiguration): The agent's configuration.
            builder (research_analyst_builder.ResearchAnalystBuilder): The builder that made the Research Analysts, holding their parts.
            research_analysts (Mapping[str, research_analyst_runtime.ResearchAnalystRuntime]): The running Research Analysts.
            guard (access_guard.AccessGuard): Checks the access token.
            scheduler (cron_scheduler.CronScheduler): The cron scheduler.
            model_usage (usage_tracker_module.UsageTracker): Today's model usage.
            manager (mcp_client_manager.McpClientManager): The MCP connections.
            redactor (secret_redactor.SecretRedactor): Masks secrets.
            pairing (pairing_store.PairingStore): The Telegram pairing file.
            telegram_token_present (bool): Whether a Telegram bot token is set.
            telegram (telegram_channel.TelegramChannel | None): The running Telegram channel, or None.
            responder (user_request_responder.UserRequestResponder): Records the user's responses to the Research Analysts' requests.

        Returns:
            list[route_group.RouteGroup]: The route groups.
        """
        parts = builder.research_analyst_parts()
        shared = builder.shared_parts()
        research_analyst_names = list(research_analysts)
        return [
            research_analyst_routes.ResearchAnalystRoutes(
                research_analysts,
                guard,
                parts,
                shared.layout,
                shared.attachments,
                configuration.backends,
            ),
            attachment_routes.AttachmentRoutes(
                research_analysts,
                shared.attachments,
                shared.layout,
                guard,
            ),
            memory_routes.MemoryRoutes(guard, parts, shared.layout),
            file_routes.FileRoutes(
                guard,
                shared.layout,
                parts,
                shared.proposals,
            ),
            schedule_routes.ScheduleRoutes(guard, parts, scheduler),
            extension_routes.ExtensionRoutes(guard, parts, shared, manager),
            system_routes.SystemRoutes(
                guard,
                configuration,
                model_usage,
                redactor,
                research_analyst_names,
            ),
            channel_routes.ChannelRoutes(
                guard,
                pairing,
                configuration.telegram,
                telegram_token_present,
                telegram,
            ),
            app_routes.AppRoutes(
                guard,
                app_catalog.AppCatalog(
                    shared.packages,
                    systemd_user_units.SystemdUserUnits(),
                ),
            ),
            request_routes.RequestRoutes(
                guard,
                builder.user_request_store,
                responder,
                builder.permission_grants,
            ),
        ]

    def _push_channel(
        self,
        configuration: agent_configuration.AgentConfiguration,
        secrets: secrets_module.Secrets,
        event_bus: event_bus_module.EventBus,
        phones: device_store.DeviceStore,
    ) -> tuple[push_channel.PushChannel | None, str]:
        """Builds the push channel for the Android app, when it is switched on and has a Firebase key.

        Args:
            configuration (agent_configuration.AgentConfiguration): The agent's configuration.
            secrets (secrets_module.Secrets): The secrets, holding the Firebase key file's path.
            event_bus (event_bus_module.EventBus): The event bus.
            phones (device_store.DeviceStore): The registered phones.

        Returns:
            tuple[push_channel.PushChannel | None, str]: The channel, or None with the reason push is off.
        """
        settings = configuration.push
        if not settings.enabled:
            return (
                None,
                'Push notifications are off: [push] enabled is false in research_agent.toml.',
            )
        if not secrets.firebase_service_account_file:
            problem = 'Push notifications are off: RESEARCH_AGENT_FIREBASE_SERVICE_ACCOUNT_FILE is not set in .env.'
            logging.getLogger(__name__).warning(problem)
            return None, problem
        try:
            sender = firebase_sender.FirebaseSender(
                Path(secrets.firebase_service_account_file).expanduser()
            )
        except (OSError, ValueError) as error:
            problem = f'Push notifications are off: the Firebase key file could not be read ({error}).'
            logging.getLogger(__name__).warning(problem)
            return None, problem
        channel = push_channel.PushChannel(
            phones,
            sender,
            notification_formatter.NotificationFormatter(
                settings.notifications
            ),
            event_bus,
            settings.notifications,
        )
        return channel, ''

    def _telegram_channel(
        self,
        configuration: agent_configuration.AgentConfiguration,
        secrets: secrets_module.Secrets,
        builder: research_analyst_builder.ResearchAnalystBuilder,
        research_analysts: Mapping[
            str, research_analyst_runtime.ResearchAnalystRuntime
        ],
        event_bus: event_bus_module.EventBus,
        pairing: pairing_store.PairingStore,
        responder: user_request_responder.UserRequestResponder,
        registry: research_analyst_registry.ResearchAnalystRegistry,
    ) -> telegram_channel.TelegramChannel | None:
        """Builds the Telegram channel, when it is switched on and has a token.

        Args:
            configuration (agent_configuration.AgentConfiguration): The agent's configuration.
            secrets (secrets_module.Secrets): The secrets, holding the bot token.
            builder (research_analyst_builder.ResearchAnalystBuilder): The builder, for the shared and Research Analyst parts.
            research_analysts (Mapping[str, research_analyst_runtime.ResearchAnalystRuntime]): The running Research Analysts.
            event_bus (event_bus_module.EventBus): The event bus.
            pairing (pairing_store.PairingStore): The pairing file.
            responder (user_request_responder.UserRequestResponder): Records answers given with Telegram's buttons.
            registry (research_analyst_registry.ResearchAnalystRegistry): Creates, retires and restores Research Analysts for /new, /retire and /restore.

        Returns:
            telegram_channel.TelegramChannel | None: The channel, or None when Telegram is off or has no token.
        """
        settings = configuration.telegram
        if not settings.enabled:
            return None
        if not secrets.telegram_bot_token:
            logging.getLogger(__name__).warning(
                '[telegram] is enabled but RESEARCH_AGENT_TELEGRAM_BOT_TOKEN is not set; Telegram stays off'
            )
            return None
        api = telegram_api.TelegramApi(
            secrets.telegram_bot_token, settings.poll_seconds
        )
        return telegram_channel.TelegramChannel(
            api,
            pairing,
            telegram_commands.TelegramCommands(
                research_analysts,
                pairing,
                request_store=builder.user_request_store,
                responder=responder,
                registry=registry,
            ),
            notification_formatter.NotificationFormatter(
                settings.notifications
            ),
            research_analysts,
            builder.research_analyst_parts(),
            event_bus,
            settings.default_research_analyst,
            builder.shared_parts().attachments,
            telegram_requests.TelegramRequests(
                api,
                pairing,
                builder.user_request_store,
                responder,
            ),
        )
