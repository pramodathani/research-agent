"""One test order a Research Analyst wants to send: its arguments, its value and the limits it must stay within.

Test orders are for checking that a study's portfolio can really be traded, not for trading. They are limited to cash equities, valued at the limit price or else the last price, and kept within the per-order and per-day limits of [test_orders] in research_agent.toml.

Typical usage example:

  order = TestOrder(reader, ledger, limits)
  valuation = await order.valuation(arguments)
"""

import dataclasses
import functools
from typing import Any, Literal

import pydantic

from research_agent.configuration import agent_configuration
from research_agent.market_data import market_data_reader as reader_module
from research_agent.orders import test_order_ledger as ledger_module

ORDER_TAG = 'RESEARCHTEST'
SEGMENT = 'equities'


class TestOrderArguments(pydantic.BaseModel):
    """One cash-equity test order.

    Attributes:
        exchange: "nse" or "bse".
        symbol: The share's symbol, such as "INFY".
        transaction_type: "buy" or "sell".
        quantity: How many shares.
        order_type: "limit" with a price, or "market".
        price: The limit price in rupees, needed for a limit order.
        product: "cnc" for delivery or "mis" for intraday.
        reason: Why the order is needed, such as the study and the check it makes.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    exchange: Literal['nse', 'bse'] = 'nse'
    symbol: str = pydantic.Field(min_length=1, max_length=40)
    transaction_type: Literal['buy', 'sell']
    quantity: int = pydantic.Field(ge=1, le=100000)
    order_type: Literal['limit', 'market'] = 'limit'
    price: float | None = pydantic.Field(default=None, gt=0)
    product: Literal['cnc', 'mis'] = 'cnc'
    reason: str = pydantic.Field(min_length=5, max_length=500)

    @pydantic.model_validator(mode='after')
    def _limit_needs_price(self) -> TestOrderArguments:
        """Checks that a limit order has a price.

        Returns:
            TestOrderArguments: The arguments.

        Raises:
            ValueError: A limit order has no price.
        """
        if self.order_type == 'limit' and self.price is None:
            raise ValueError('A limit order needs a price')
        return self


@dataclasses.dataclass(frozen=True)
class Valuation:
    """What an order is worth against the limits.

    Attributes:
        price: The price it is valued at.
        value: Quantity times price, in rupees.
        spent_today: The value of today's real test orders so far.
        problems: The limits it breaks; empty when it is within them.
    """

    price: float
    value: float
    spent_today: float
    problems: list[str]


class TestOrder:
    """Values, previews and sends test orders through UBI."""

    def __init__(
        self,
        reader: reader_module.MarketDataReader,
        ledger: ledger_module.TestOrderLedger,
        limits: agent_configuration.TestOrderConfiguration,
    ):
        """Creates the order desk.

        Args:
            reader (reader_module.MarketDataReader): Reaches UBI through tradingmachine.
            ledger (ledger_module.TestOrderLedger): The record of real test orders.
            limits (agent_configuration.TestOrderConfiguration): The per-order and per-day limits.
        """
        self._reader = reader
        self._ledger = ledger
        self._limits = limits

    def describe(self, arguments: TestOrderArguments) -> str:
        """Writes the order in one line.

        Args:
            arguments (TestOrderArguments): The order.

        Returns:
            str: Such as "BUY 2 NSE INFY limit 1500.00, cnc".
        """
        price = 'at market'
        if arguments.price is not None:
            price = f'limit {arguments.price:,.2f}'
        return f'{arguments.transaction_type.upper()} {arguments.quantity} {arguments.exchange.upper()} {arguments.symbol} {price}, {arguments.product}'

    async def valuation(self, arguments: TestOrderArguments) -> Valuation:
        """Values the order and checks it against the limits.

        Args:
            arguments (TestOrderArguments): The order.

        Returns:
            Valuation: Its value and the limits it breaks.

        Raises:
            reader_module.MarketDataError: tradingmachine is not configured.
            tradingmachine.unified_broker_interface.exceptions.UnifiedBrokerInterfaceError: UBI could not look the share up.
        """
        price = arguments.price
        if price is None:
            price = await self._reader.call(
                functools.partial(self._last_price, arguments)
            )
        problems = []
        if price is None:
            problems.append(
                'UBI has no last price for this share, so a market order cannot be valued; use a limit order'
            )
            price = 0.0
        value = arguments.quantity * price
        spent_today = self._ledger.value_today()
        if value > self._limits.maximum_order_value:
            problems.append(
                f'it is worth Rs {value:,.2f}, above the limit of Rs {self._limits.maximum_order_value:,.2f} per order'
            )
        if spent_today + value > self._limits.maximum_daily_value:
            problems.append(
                f"with today's Rs {spent_today:,.2f} it would reach Rs {spent_today + value:,.2f}, above the limit of Rs {self._limits.maximum_daily_value:,.2f} a day"
            )
        return Valuation(price, value, spent_today, problems)

    async def send(self, arguments: TestOrderArguments, dry_run: bool) -> Any:
        """Sends the order to UBI, or asks UBI to build it without sending it.

        Args:
            arguments (TestOrderArguments): The order.
            dry_run (bool): True to have UBI build the broker's request and return it without sending it.

        Returns:
            Any: UBI's answer.

        Raises:
            reader_module.MarketDataError: tradingmachine is not configured.
            tradingmachine.unified_broker_interface.exceptions.UnifiedBrokerInterfaceError: UBI refused the order.
        """
        return await self._reader.call(
            functools.partial(self._place, arguments, dry_run)
        )

    def record(
        self,
        arguments: TestOrderArguments,
        valuation: Valuation,
        research_analyst_name: str,
        answer: Any,
    ) -> None:
        """Adds a real order to the ledger.

        Args:
            arguments (TestOrderArguments): The order.
            valuation (Valuation): Its value.
            research_analyst_name (str): The Research Analyst that placed it.
            answer (Any): UBI's answer.
        """
        self._ledger.record(
            {
                'research_analyst': research_analyst_name,
                'order': self.describe(arguments),
                'value': valuation.value,
                'reason': arguments.reason,
                'answer': answer,
            }
        )

    def _last_price(self, arguments: TestOrderArguments) -> float | None:
        """Reads the share's last price. It runs in a worker thread, under the UBI lock.

        Args:
            arguments (TestOrderArguments): The order.

        Returns:
            float | None: The price, or None when UBI has none.
        """
        instrument = self._reader.tradeable_instrument(
            arguments.exchange, SEGMENT, arguments.symbol
        )
        return instrument.last_price

    def _place(self, arguments: TestOrderArguments, dry_run: bool) -> Any:
        """Places the order through tradingmachine. It runs in a worker thread, under the UBI lock.

        Args:
            arguments (TestOrderArguments): The order.
            dry_run (bool): Whether UBI only builds the request.

        Returns:
            Any: UBI's answer.
        """
        instrument = self._reader.tradeable_instrument(
            arguments.exchange, SEGMENT, arguments.symbol
        )
        return instrument.place_order(
            transaction_type=arguments.transaction_type,
            order_type=arguments.order_type,
            quantity=arguments.quantity,
            product=arguments.product,
            price=arguments.price,
            tag=ORDER_TAG,
            dry_run=dry_run,
        )
