"""The preview_test_order tool: asks UBI to build a test order without sending it, which is free and needs no approval.

Typical usage example:

  tool = PreviewTestOrderTool(desk)
"""

import json

from tradingmachine.unified_broker_interface import exceptions as ubi_exceptions

from research_agent.market_data import market_data_reader as reader_module
from research_agent.orders import test_order as test_order_module
from research_agent.tools import tool


class PreviewTestOrderTool(tool.Tool):
    """Dry-runs a test order."""

    name = 'preview_test_order'
    description = "Dry-runs one cash-equity test order: UBI builds the broker's request and returns it without sending anything, and the order is checked against the per-order and per-day rupee limits. Free and needs no approval. Use it to check that a study's portfolio can really be traded, before asking for a real order with place_test_order."
    arguments_model = test_order_module.TestOrderArguments

    def __init__(self, desk: test_order_module.TestOrder):
        """Creates the tool.

        Args:
            desk (test_order_module.TestOrder): Values and sends test orders.
        """
        self._desk = desk

    async def run(
        self, arguments: test_order_module.TestOrderArguments
    ) -> tool.ToolResult:
        """Values the order and has UBI build it.

        Args:
            arguments (test_order_module.TestOrderArguments): The order.

        Returns:
            tool.ToolResult: The value, the limits it breaks, and the request UBI would send.
        """
        try:
            valuation = await self._desk.valuation(arguments)
            answer = await self._desk.send(arguments, dry_run=True)
        except reader_module.MarketDataError as error:
            return tool.ToolResult.error(str(error))
        except ubi_exceptions.UnifiedBrokerInterfaceError as error:
            return tool.ToolResult.error(f'UBI refused the dry run: {error}')
        lines = [
            f'Dry run of {self._desk.describe(arguments)}: worth Rs {valuation.value:,.2f} at {valuation.price:,.2f}; real test orders today so far Rs {valuation.spent_today:,.2f}. Nothing was sent.',
        ]
        if valuation.problems:
            lines.append('As a real order it would be refused, because:')
            for problem in valuation.problems:
                lines.append(f'- {problem}')
        lines.append('UBI would send:')
        lines.append(json.dumps(answer, indent=2, default=str)[:4000])
        return tool.ToolResult.success('\n'.join(lines))
