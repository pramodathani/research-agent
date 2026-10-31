"""The complete_stage tool: the Research Analyst says its project's current stage is done.

When the Research Analyst finishes the Adapt to India stage it must also say whether the paper can become a trading or investment strategy; a project that cannot skips the Hand-off stage. The verdict is shown on the gate card, and the Research Analyst may revise it at any later stage.

A stage without a gate moves on at once, and the tool answers with the next stage's instructions. A gate stage instead sends the user a gate card, a plan card naming the gate, with the Research Analyst's summary; the project waits there until the user approves, and their decision reaches the Research Analyst as a message.

Typical usage example:

  tool = CompleteStageTool(keeper, store, event_bus, 'momentum')
"""

import pydantic

from research_agent.requests import user_request as user_request_module
from research_agent.requests import (
    user_request_store as user_request_store_module,
)
from research_agent.research_analysts import (
    project_stage_keeper as keeper_module,
)
from research_agent.runtime import event as event_module
from research_agent.runtime import event_bus as event_bus_module
from research_agent.tools import tool

GATE_KEY = 'gate'
ADAPT_STAGE = 'adapt'


class CompleteStageArguments(pydantic.BaseModel):
    """The arguments of complete_stage.

    Attributes:
        summary: What the stage produced, in Markdown: the files written, the main findings or decisions, and anything left open. At a gate this is what the user reads to decide.
        tradeable: Whether the paper can become a trading or investment strategy that trading-agent could run, required when finishing Adapt to India and optional afterwards to revise the verdict; None leaves the verdict as it is.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    summary: str = pydantic.Field(min_length=10, max_length=20000)
    tradeable: bool | None = None


class CompleteStageTool(tool.Tool):
    """Finishes the current project stage, or asks the user to pass a gate."""

    name = 'complete_stage'
    description = "Says your project's current stage is finished. In a stage without a gate the project moves to the next stage at once and you get its instructions; carry on with it. In a gate stage (Adapt to India, Publish, Hand-off) the summary goes to the user as a gate card to approve: end your turn, and do not start the next stage's work until their approval arrives as a message. Give a summary of what the stage produced, naming its files. When finishing Adapt to India, also set tradeable: true when the paper can become a trading or investment strategy for trading-agent, false when it cannot, in which case the project skips Hand-off. Only for a Research Analyst with a project."
    arguments_model = CompleteStageArguments

    def __init__(
        self,
        keeper: keeper_module.ProjectStageKeeper,
        store: user_request_store_module.UserRequestStore,
        event_bus: event_bus_module.EventBus,
        research_analyst_name: str,
    ):
        """Creates the tool.

        Args:
            keeper (keeper_module.ProjectStageKeeper): Keeps the project's stage.
            store (user_request_store_module.UserRequestStore): Where a gate card is saved.
            event_bus (event_bus_module.EventBus): Where a gate card is published for the web page and Telegram.
            research_analyst_name (str): The Research Analyst finishing the stage.
        """
        self._keeper = keeper
        self._store = store
        self._event_bus = event_bus
        self._research_analyst_name = research_analyst_name

    async def run(self, arguments: CompleteStageArguments) -> tool.ToolResult:
        """Moves the project on, or sends the gate card.

        Args:
            arguments (CompleteStageArguments): The summary.

        Returns:
            tool.ToolResult: The next stage's instructions, the gate card's identifier, or why the stage cannot finish.
        """
        stage = self._keeper.stage(self._research_analyst_name)
        if stage is None:
            return tool.ToolResult.error(
                'You have no project stages; only a Research Analyst made for a project has them.'
            )
        if stage.name == ADAPT_STAGE and arguments.tradeable is None:
            return tool.ToolResult.error(
                'Finishing Adapt to India needs the tradeable argument: true when the paper can become a trading or investment strategy that trading-agent could run, false when it cannot. Call complete_stage again with it.'
            )
        if arguments.tradeable is not None:
            try:
                self._keeper.record_tradeable(
                    self._research_analyst_name, arguments.tradeable
                )
            except keeper_module.StageError as error:
                return tool.ToolResult.error(str(error))
        if not stage.gate:
            try:
                following = self._keeper.advance(
                    self._research_analyst_name, arguments.summary
                )
            except keeper_module.StageError as error:
                return tool.ToolResult.error(str(error))
            return tool.ToolResult.success(
                f'{stage.title} is finished. The project is now in {following.title}.\nWhat to do in this stage: {following.instructions}'
            )
        waiting = self._waiting_gate_card(stage.name)
        if waiting is not None:
            return tool.ToolResult.error(
                f'The gate card for {stage.title} is already waiting for the user (request {waiting.request_id}). End your turn and wait for their decision.'
            )
        request = user_request_module.UserRequest.new(
            self._research_analyst_name,
            user_request_module.PLAN,
            {
                'title': f'{stage.title} gate',
                'plan': self._card_text(arguments),
                GATE_KEY: stage.name,
            },
        )
        self._store.save(request)
        self._event_bus.publish(
            event_module.Event.now(
                event_module.EventKind.USER_REQUEST,
                self._research_analyst_name,
                request.to_json_dictionary(),
            )
        )
        return tool.ToolResult.success(
            f'{stage.title} is a gate, so your summary was sent to the user for approval as request {request.request_id}. End this turn now and do not start the next stage. Their decision will arrive as a message: an approval moves the project on, and a request for changes means reworking this stage and calling complete_stage again.'
        )

    def _card_text(self, arguments: CompleteStageArguments) -> str:
        """Writes the gate card's text: the summary, and the tradeable verdict when one was given.

        Args:
            arguments (CompleteStageArguments): The summary and verdict.

        Returns:
            str: The card's Markdown.
        """
        if arguments.tradeable is None:
            return arguments.summary
        if arguments.tradeable:
            verdict = '**Can become a trading or investment strategy:** yes, so the project will go through Hand-off to trading-agent.'
        else:
            verdict = '**Can become a trading or investment strategy:** no, so the project will skip Hand-off and go from Publish to Upkeep.'
        return f'{arguments.summary}\n\n{verdict}'

    def _waiting_gate_card(
        self, stage_name: str
    ) -> user_request_module.UserRequest | None:
        """Finds a gate card for this stage that the user has not answered yet.

        Args:
            stage_name (str): The gate stage.

        Returns:
            user_request_module.UserRequest | None: The waiting card, or None.
        """
        for request in self._store.pending():
            if (
                request.research_analyst == self._research_analyst_name
                and request.content.get(GATE_KEY) == stage_name
            ):
                return request
        return None
