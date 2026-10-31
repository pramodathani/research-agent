"""The check_handoff_package tool: checks a study's trading-agent package before it is installed.

Typical usage example:

  tool = CheckHandoffPackageTool(checker, policy)
"""

import pydantic

from research_agent.publishing import handoff_package_checker as checker_module
from research_agent.tools import path_policy as path_policy_module
from research_agent.tools import tool


class CheckHandoffPackageArguments(pydantic.BaseModel):
    """The arguments of check_handoff_package.

    Attributes:
        package_folder: The absolute path of the package folder in your project, such as <project>/handoff/<package-name>.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    package_folder: str = pydantic.Field(min_length=1)


class CheckHandoffPackageTool(tool.Tool):
    """Checks a hand-off package."""

    name = 'check_handoff_package'
    description = "Checks your study's hand-off package for trading-agent, as the trading-agent-handoff skill describes: package.toml, one skill per strategy with the sections Strategy, Monthly target command, Risk limits, Capital minimum and Backtest summary, a scripts/*.py target command that places no orders, and scans for secrets and prompt injection. Run it until it reports no problems, before the Hand-off gate."
    arguments_model = CheckHandoffPackageArguments

    def __init__(
        self,
        checker: checker_module.HandoffPackageChecker,
        policy: path_policy_module.PathPolicy,
    ):
        """Creates the tool.

        Args:
            checker (checker_module.HandoffPackageChecker): Checks packages.
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules.
        """
        self._checker = checker
        self._policy = policy

    async def run(
        self, arguments: CheckHandoffPackageArguments
    ) -> tool.ToolResult:
        """Checks the package.

        Args:
            arguments (CheckHandoffPackageArguments): The package folder.

        Returns:
            tool.ToolResult: The package's parts and problems; an error result when there are problems.
        """
        try:
            folder = self._policy.readable(arguments.package_folder)
        except path_policy_module.PathRefusedError as error:
            return tool.ToolResult.error(str(error))
        report = self._checker.check(folder)
        if report.problems:
            return tool.ToolResult.error(report.markdown())
        return tool.ToolResult.success(report.markdown())
