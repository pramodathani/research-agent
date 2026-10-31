"""The place_test_order tool: sends one real cash-equity test order through UBI, with real money, after the user approves it.

Every call is held for the user on an approval card that shows the order in full, its value, today's total and UBI's dry run of it, and never offers "Always allow". An order beyond the per-order or per-day limit is refused before the user is asked, and the limits are checked again when it is sent.

Typical usage example:

  tool = PlaceTestOrderTool(desk, 'momentum')
"""

import json

from tradingmachine.unified_broker_interface import exceptions as ubi_exceptions

from research_agent.market_data import market_data_reader as reader_module
from research_agent.orders import test_order as test_order_module
from research_agent.tools import tool


class PlaceTestOrderTool(tool.Tool):
    """Places one real test order."""

    name = 'place_test_order'
    description = "Places one REAL cash-equity test order through UBI, with real money, to check that a study's portfolio can be traded. The user approves every call on a card showing the full order; it is never always allowed, and orders beyond the per-order or per-day rupee limits are refused. Dry-run it with preview_test_order first. Never use it to trade a strategy: trading-agent does that."
    arguments_model = test_order_module.TestOrderArguments

    def __init__(
        self, desk: test_order_module.TestOrder, research_analyst_name: str
    ):
        """Creates the tool.

        Args:
            desk (test_order_module.TestOrder): Values and sends test orders.
            research_analyst_name (str): The Research Analyst, recorded in the ledger.
        """
        self._desk = desk
        self._research_analyst_name = research_analyst_name

    async def approval_details(
        self, arguments: test_order_module.TestOrderArguments
    ) -> str:
        """Shows the order in full, or refuses it beyond the limits.

        Args:
            arguments (test_order_module.TestOrderArguments): The order.

        Returns:
            str: The details for the card.

        Raises:
            tool.ApprovalRefusedError: The order breaks a limit, cannot be valued, or UBI refuses its dry run.
        """
        valuation = await self._checked(arguments)
        try:
            dry_run = await self._desk.send(arguments, dry_run=True)
        except ubi_exceptions.UnifiedBrokerInterfaceError as error:
            raise tool.ApprovalRefusedError(
                f'UBI refused the dry run of this order: {error}'
            ) from error
        return '\n'.join(
            [
                f'**REAL ORDER, real money: {self._desk.describe(arguments)}**',
                f'Worth Rs {valuation.value:,.2f} at {valuation.price:,.2f}. Real test orders today so far: Rs {valuation.spent_today:,.2f}.',
                f'Reason: {arguments.reason}',
                '',
                "UBI's dry run of it:",
                '```json',
                json.dumps(dry_run, indent=2, default=str)[:3000],
                '```',
            ]
        )

    async def run(
        self, arguments: test_order_module.TestOrderArguments
    ) -> tool.ToolResult:
        """Checks the limits again and sends the order.

        Args:
            arguments (test_order_module.TestOrderArguments): The order.

        Returns:
            tool.ToolResult: UBI's answer, or why the order was not sent.
        """
        try:
            valuation = await self._checked(arguments)
            answer = await self._desk.send(arguments, dry_run=False)
        except tool.ApprovalRefusedError as error:
            return tool.ToolResult.error(str(error))
        except ubi_exceptions.UnifiedBrokerInterfaceError as error:
            return tool.ToolResult.error(
                f'UBI refused the order, or its outcome is unknown: {error}. Check the order book before trying again.'
            )
        self._desk.record(
            arguments, valuation, self._research_analyst_name, answer
        )
        return tool.ToolResult.success(
            f'Sent {self._desk.describe(arguments)}, worth Rs {valuation.value:,.2f}. UBI answered:\n{json.dumps(answer, indent=2, default=str)[:4000]}'
        )

    async def _checked(
        self, arguments: test_order_module.TestOrderArguments
    ) -> test_order_module.Valuation:
        """Values the order and refuses it beyond the limits.

        Args:
            arguments (test_order_module.TestOrderArguments): The order.

        Returns:
            test_order_module.Valuation: Its value.

        Raises:
            tool.ApprovalRefusedError: The order cannot be sent.
        """
        try:
            valuation = await self._desk.valuation(arguments)
        except reader_module.MarketDataError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        except ubi_exceptions.UnifiedBrokerInterfaceError as error:
            raise tool.ApprovalRefusedError(
                f'UBI could not look the share up: {error}'
            ) from error
        if valuation.problems:
            listed = '; '.join(valuation.problems)
            raise tool.ApprovalRefusedError(
                f'The test order was refused, because {listed}.'
            )
        return valuation
