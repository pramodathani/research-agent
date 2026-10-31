"""Checks that a project has passed a gate before an action that the gate approves, such as making a repository public after the Publish gate.

Typical usage example:

  StageRequirement(keeper).require_past('momentum', 'publish', 'make its repository public')
"""

from research_agent.research_analysts import (
    project_stage_keeper as keeper_module,
)
from research_agent.research_analysts import project_stages
from research_agent.tools import tool


class StageRequirement:
    """The rule that some actions wait for a project's gate."""

    def __init__(self, keeper: keeper_module.ProjectStageKeeper):
        """Creates the rule.

        Args:
            keeper (keeper_module.ProjectStageKeeper): Knows each project's stage.
        """
        self._keeper = keeper
        self._stages = project_stages.ProjectStages()

    def require_past(
        self,
        research_analyst_name: str,
        gate_name: str,
        action: str,
    ) -> None:
        """Refuses an action until the project has moved past a gate.

        Args:
            research_analyst_name (str): The Research Analyst.
            gate_name (str): The gate, such as "publish".
            action (str): What the Research Analyst wants to do, for the message.

        Raises:
            tool.ApprovalRefusedError: The Research Analyst has no project, or its project has not passed the gate.
        """
        gate = self._stages.find(gate_name)
        stage = self._keeper.stage(research_analyst_name)
        if stage is None:
            raise tool.ApprovalRefusedError(
                f'Only a Research Analyst with a project can {action}, after its {gate.title} gate.'
            )
        if self._stages.position(stage.name) <= self._stages.position(
            gate.name
        ):
            raise tool.ApprovalRefusedError(
                f'You cannot {action} until the user has passed your {gate.title} gate; your project is in {stage.title}. Finish that stage with complete_stage first.'
            )
