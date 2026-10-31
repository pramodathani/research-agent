"""Runs every doctor check and prints a report.

Typical usage example:

  exit_code = Doctor(configuration, secrets).run()
"""

from collections.abc import Sequence

from research_agent.channels import pairing_store
from research_agent.configuration import agent_configuration
from research_agent.configuration import secrets as secrets_module
from research_agent.doctor import doctor_check
from research_agent.doctor.checks import backtesting_engine_check
from research_agent.doctor.checks import bubblewrap_check
from research_agent.doctor.checks import chrome_check
from research_agent.doctor.checks import claude_code_backend_check
from research_agent.doctor.checks import deepseek_backend_check
from research_agent.doctor.checks import gateway_token_check
from research_agent.doctor.checks import injection_check
from research_agent.doctor.checks import mcp_servers_check
from research_agent.doctor.checks import ollama_backend_check
from research_agent.doctor.checks import openai_compatible_backend_check
from research_agent.doctor.checks import python_version_check
from research_agent.doctor.checks import research_analyst_databases_check
from research_agent.doctor.checks import searxng_check
from research_agent.doctor.checks import service_check
from research_agent.doctor.checks import telegram_check
from research_agent.doctor.checks import telegram_pairing_check
from research_agent.doctor.checks import website_check
from research_agent.workspace import workspace_layout

_STATUS_LABELS = {
    doctor_check.CheckStatus.OK: '[ ok ]',
    doctor_check.CheckStatus.WARNING: '[warn]',
    doctor_check.CheckStatus.FAILED: '[FAIL]',
}


class Doctor:
    """Checks that everything the agent depends on is in place."""

    def __init__(
        self,
        configuration: agent_configuration.AgentConfiguration,
        secrets: secrets_module.Secrets,
        research_analyst_names: Sequence[str] = (),
    ):
        """Creates the doctor.

        Args:
            configuration (agent_configuration.AgentConfiguration): The agent's configuration.
            secrets (secrets_module.Secrets): The secrets read from the environment and .env.
            research_analyst_names (Sequence[str]): The Research Analysts whose files the injection check reads.
        """
        self._configuration = configuration
        self._secrets = secrets
        self._research_analyst_names = list(research_analyst_names)

    def run(self) -> int:
        """Runs every check, prints one line per check, and a summary.

        Returns:
            int: 0 when nothing failed, 1 when at least one check failed, for use as the process exit code.
        """
        failed_count = 0
        warning_count = 0
        for check in self._checks():
            try:
                result = check.run()
            except Exception as error:  # noqa: BLE001
                result = doctor_check.CheckResult(
                    doctor_check.CheckStatus.FAILED,
                    f'The check itself crashed: {error!r}',
                )
            if result.status == doctor_check.CheckStatus.FAILED:
                failed_count += 1
            if result.status == doctor_check.CheckStatus.WARNING:
                warning_count += 1
            label = _STATUS_LABELS[result.status]
            print(f'{label} {check.name}: {result.message}')
        print(f'\n{failed_count} failed, {warning_count} warnings.')
        if failed_count:
            return 1
        return 0

    def _checks(self) -> list[doctor_check.DoctorCheck]:
        """Builds the list of checks, including one per configured backend.

        Returns:
            list[doctor_check.DoctorCheck]: The checks in the order they are reported.
        """
        checks = [
            python_version_check.PythonVersionCheck(),
            gateway_token_check.GatewayTokenCheck(self._secrets),
        ]
        for backend_name, backend in self._configuration.backends.items():
            if backend.kind == 'ollama':
                checks.append(
                    ollama_backend_check.OllamaBackendCheck(
                        backend_name, backend
                    )
                )
            if backend.kind == 'openai_compatible':
                checks.append(
                    openai_compatible_backend_check.OpenAICompatibleBackendCheck(
                        backend_name,
                        backend,
                    )
                )
            if backend.kind == 'deepseek':
                checks.append(
                    deepseek_backend_check.DeepSeekBackendCheck(
                        backend_name,
                        backend,
                        self._secrets,
                    )
                )
            if backend.kind == 'claude_code':
                checks.append(
                    claude_code_backend_check.ClaudeCodeBackendCheck(
                        backend_name,
                        self._secrets,
                    )
                )
        checks.append(
            searxng_check.SearxngCheck(self._configuration.web.searxng_base_url)
        )
        checks.append(backtesting_engine_check.BacktestingEngineCheck())
        checks.append(website_check.WebsiteCheck(self._configuration.website))
        checks.append(
            research_analyst_databases_check.ResearchAnalystDatabasesCheck(
                self._configuration.research_analyst_databases,
                self._secrets,
            )
        )
        checks.append(
            telegram_check.TelegramCheck(
                self._configuration.telegram,
                self._secrets,
            )
        )
        checks.append(
            injection_check.InjectionCheck(
                workspace_layout.WorkspaceLayout(
                    self._configuration.workspace_directory
                ),
                self._research_analyst_names,
            )
        )
        checks.append(
            mcp_servers_check.McpServersCheck(
                self._configuration.mcp_servers_file
            )
        )
        checks.append(bubblewrap_check.BubblewrapCheck())
        checks.append(chrome_check.ChromeCheck())
        layout = workspace_layout.WorkspaceLayout(
            self._configuration.workspace_directory
        )
        checks.append(
            telegram_pairing_check.TelegramPairingCheck(
                self._configuration.telegram.enabled,
                pairing_store.PairingStore(layout.telegram_pairing_file),
            )
        )
        checks.append(service_check.ServiceCheck())
        return checks
