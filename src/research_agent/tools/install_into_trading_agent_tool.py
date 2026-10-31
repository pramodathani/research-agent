"""The install_into_trading_agent tool: installs a study's checked hand-off package into trading-agent, after the Hand-off gate and the user's approval.

The gateway runs trading-agent's own `packages install --replace` with the package folder, so trading-agent copies the package into its workspace exactly as it would for a package the user installs. The package is checked again first, and a package with problems is refused before the user is asked.

Typical usage example:

  tool = InstallIntoTradingAgentTool(checker, requirement, policy, Path('~/Projects/trading-agent/bin/trading-agent').expanduser(), 'momentum')
"""

import asyncio
from pathlib import Path

from research_agent.publishing import handoff_package_checker as checker_module
from research_agent.publishing import stage_requirement as requirement_module
from research_agent.tools import check_handoff_package_tool
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool

_TIMEOUT_SECONDS = 300.0


class InstallIntoTradingAgentTool(tool.Tool):
    """Installs a hand-off package into trading-agent."""

    name = 'install_into_trading_agent'
    description = "Installs your study's checked hand-off package into trading-agent, replacing an earlier version of the same package. Only after the user has passed your Hand-off gate, and the user approves this call too. The package is checked again first, as check_handoff_package does. Installing places no orders: trading-agent's desks decide what to trade under their own rules."
    arguments_model = check_handoff_package_tool.CheckHandoffPackageArguments

    def __init__(
        self,
        checker: checker_module.HandoffPackageChecker,
        requirement: requirement_module.StageRequirement,
        policy: path_policy_module.PathPolicy,
        trading_agent_command: Path | None,
        research_analyst_name: str,
    ):
        """Creates the tool.

        Args:
            checker (checker_module.HandoffPackageChecker): Checks packages.
            requirement (requirement_module.StageRequirement): Holds the call until the Hand-off gate is passed.
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules.
            trading_agent_command (Path | None): trading-agent's program, or None when there is none here.
            research_analyst_name (str): The Research Analyst.
        """
        self._checker = checker
        self._requirement = requirement
        self._policy = policy
        self._trading_agent_command = trading_agent_command
        self._research_analyst_name = research_analyst_name

    async def approval_details(
        self,
        arguments: check_handoff_package_tool.CheckHandoffPackageArguments,
    ) -> str:
        """Describes the package and the command, or refuses.

        Args:
            arguments (check_handoff_package_tool.CheckHandoffPackageArguments): The package folder.

        Returns:
            str: The details for the card.

        Raises:
            tool.ApprovalRefusedError: The gate is not passed, trading-agent is not set up, or the package has problems.
        """
        report, command = self._checked(arguments)
        return '\n'.join(
            [
                report.markdown(),
                '',
                f"Command: `{' '.join(command)}`. It replaces an installed package of the same name; trading-agent uses the new skill from its desks' next turns.",
            ]
        )

    async def run(
        self,
        arguments: check_handoff_package_tool.CheckHandoffPackageArguments,
    ) -> tool.ToolResult:
        """Checks again and installs.

        Args:
            arguments (check_handoff_package_tool.CheckHandoffPackageArguments): The package folder.

        Returns:
            tool.ToolResult: trading-agent's report, or why the package was not installed.
        """
        try:
            report, command = self._checked(arguments)
        except tool.ApprovalRefusedError as error:
            return tool.ToolResult.error(str(error))
        process = await asyncio.create_subprocess_exec(
            *command,
            cwd=self._trading_agent_command.parent.parent,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            output, _ = await asyncio.wait_for(
                process.communicate(), timeout=_TIMEOUT_SECONDS
            )
        except TimeoutError:
            process.kill()
            await process.wait()
            return tool.ToolResult.error(
                'trading-agent did not finish installing in time'
            )
        text = output.decode('utf-8', errors='replace').strip()
        if process.returncode != 0:
            return tool.ToolResult.error(
                f'trading-agent refused the package (exit status {process.returncode}):\n{text[-3000:]}'
            )
        return tool.ToolResult.success(
            f'Installed {report.name} into trading-agent.\n{text[-3000:]}'
        )

    def _checked(
        self,
        arguments: check_handoff_package_tool.CheckHandoffPackageArguments,
    ) -> tuple[checker_module.HandoffReport, list[str]]:
        """Checks the gate, the setup and the package.

        Args:
            arguments (check_handoff_package_tool.CheckHandoffPackageArguments): The package folder.

        Returns:
            tuple[checker_module.HandoffReport, list[str]]: The package's report and the install command.

        Raises:
            tool.ApprovalRefusedError: The call cannot go ahead.
        """
        self._requirement.require_past(
            self._research_analyst_name,
            'handoff',
            'install your package into trading-agent',
        )
        if (
            self._trading_agent_command is None
            or not self._trading_agent_command.is_file()
        ):
            raise tool.ApprovalRefusedError(
                'trading-agent is not set up here: [publishing] trading_agent_command in research_agent.toml names no program.'
            )
        try:
            folder = self._policy.readable(arguments.package_folder)
        except path_policy_module.PathRefusedError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        report = self._checker.check(folder)
        if report.problems:
            raise tool.ApprovalRefusedError(
                f'The package was not installed:\n{report.markdown()}'
            )
        command = [
            str(self._trading_agent_command),
            'packages',
            'install',
            '--replace',
            str(folder),
        ]
        return report, command
