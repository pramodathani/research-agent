"""The record_gap tool: adds a gap in tradingmachine to the shared register.

Typical usage example:

  tool = RecordGapTool(register, 'momentum')
"""

import pydantic

from research_agent.tools import tool
from research_agent.workspace import gap_register as gap_register_module


class RecordGapArguments(pydantic.BaseModel):
    """The arguments of record_gap.

    Attributes:
        gap: What tradingmachine or UBI could not give, with a concrete example.
        workaround: How your study got around it.
        possible_fix: What a change to tradingmachine might look like.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    gap: str = pydantic.Field(min_length=10, max_length=600)
    workaround: str = pydantic.Field(min_length=3, max_length=600)
    possible_fix: str = pydantic.Field(min_length=3, max_length=600)


class RecordGapTool(tool.Tool):
    """Adds a gap to the register."""

    name = 'record_gap'
    description = 'Adds something tradingmachine or UBI could not give your study to the shared register of gaps, workspace/shared/tradingmachine_gaps.md, with a concrete example, how you worked around it and what a fix might look like. Read the register with read_file first: if the gap is already there, use its workaround rather than adding it again. The user reads the register to decide what to add to the library.'
    arguments_model = RecordGapArguments

    def __init__(
        self,
        register: gap_register_module.GapRegister,
        research_analyst_name: str,
    ):
        """Creates the tool.

        Args:
            register (gap_register_module.GapRegister): The shared register.
            research_analyst_name (str): The Research Analyst, named in the row.
        """
        self._register = register
        self._research_analyst_name = research_analyst_name

    async def run(self, arguments: RecordGapArguments) -> tool.ToolResult:
        """Adds the gap.

        Args:
            arguments (RecordGapArguments): The gap.

        Returns:
            tool.ToolResult: The gap's number.
        """
        number = self._register.add(
            self._research_analyst_name,
            arguments.gap,
            arguments.workaround,
            arguments.possible_fix,
        )
        return tool.ToolResult.success(
            f'Recorded gap {number} in workspace/shared/tradingmachine_gaps.md.'
        )
