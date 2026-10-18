"""Tests for test orders and for actions that are asked about every time."""

import asyncio
import datetime
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from research_agent.agent import messages
from research_agent.configuration import agent_configuration
from research_agent.orders import test_order
from research_agent.orders import test_order_ledger
from research_agent.requests import permission_gate
from research_agent.requests import permission_grants
from research_agent.requests import permission_response
from research_agent.requests import user_request_store
from research_agent.runtime import event_bus as event_bus_module
from research_agent.tools import place_test_order_tool
from research_agent.tools import preview_test_order_tool
from research_agent.tools import tool
from research_agent.workspace import workspace_layout


class _FakeInstrument:
    """A share that remembers the orders placed through it.

    Attributes:
        last_price: Its last price.
        orders: The keyword arguments of every place_order call.
    """

    def __init__(self, orders: list[dict[str, Any]]):
        """Creates the share.

        Args:
            orders (list[dict[str, Any]]): Where orders are recorded.
        """
        self.last_price = 1500.0
        self.orders = orders

    def place_order(self, **order: Any) -> dict[str, Any]:
        """Records an order.

        Args:
            **order (Any): The order.

        Returns:
            dict[str, Any]: A stand-in answer saying whether it was a dry run.
        """
        self.orders.append(order)
        return {
            'dry_run': order['dry_run'],
            'outcome': 'built' if order['dry_run'] else 'placed',
        }


class _FakeReader:
    """A market data reader that hands out the fake share.

    Attributes:
        orders: Every order placed.
    """

    def __init__(self):
        """Creates the reader."""
        self.orders: list[dict[str, Any]] = []

    async def call(self, work: Callable[[], Any]) -> Any:
        """Runs the work at once.

        Args:
            work (Callable[[], Any]): The work.

        Returns:
            Any: Its result.
        """
        return work()

    def tradeable_instrument(
        self, exchange: str, segment: str, symbol: str
    ) -> _FakeInstrument:
        """Hands out the fake share.

        Args:
            exchange (str): The exchange.
            segment (str): The segment.
            symbol (str): The symbol.

        Returns:
            _FakeInstrument: The share.
        """
        del exchange, segment, symbol
        return _FakeInstrument(self.orders)


def _desk(tmp_path: Path) -> tuple[test_order.TestOrder, _FakeReader]:
    """Builds a test order desk with limits of Rs 2,000 an order and Rs 5,000 a day.

    Args:
        tmp_path (Path): A temporary folder.

    Returns:
        tuple[test_order.TestOrder, _FakeReader]: The desk and its reader.
    """
    reader = _FakeReader()
    layout = workspace_layout.WorkspaceLayout(tmp_path / 'workspace')
    desk = test_order.TestOrder(
        reader,
        test_order_ledger.TestOrderLedger(layout),
        agent_configuration.TestOrderConfiguration(),
    )
    return desk, reader


def _order(
    quantity: int, price: float | None = 1500.0
) -> test_order.TestOrderArguments:
    """Builds a buy order of INFY.

    Args:
        quantity (int): How many shares.
        price (float | None): The limit price, or None for a market order.

    Returns:
        test_order.TestOrderArguments: The order.
    """
    return test_order.TestOrderArguments(
        symbol='INFY',
        transaction_type='buy',
        quantity=quantity,
        order_type='limit' if price is not None else 'market',
        price=price,
        reason='Check the study portfolio can be traded',
    )


class TestTestOrders:
    """Dry runs are free; real orders keep to the limits and the ledger."""

    def test_preview_is_a_dry_run(self, tmp_path: Path) -> None:
        """preview_test_order asks UBI for a dry run and reports the value.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        desk, reader = _desk(tmp_path)

        result = asyncio.run(
            preview_test_order_tool.PreviewTestOrderTool(desk).run(_order(1))
        )

        assert reader.orders[0]['dry_run'] is True
        assert reader.orders[0]['tag'] == test_order.ORDER_TAG
        assert 'Rs 1,500.00' in result.text
        assert 'Nothing was sent' in result.text

    def test_real_order_keeps_to_the_limits(self, tmp_path: Path) -> None:
        """One share at Rs 1,500 is allowed; two shares break the Rs 2,000 per-order limit; a fourth single share, reaching Rs 6,000, breaks the Rs 5,000 daily limit.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        desk, reader = _desk(tmp_path)
        place = place_test_order_tool.PlaceTestOrderTool(desk, 'momentum')

        details = asyncio.run(place.approval_details(_order(1)))
        sent = asyncio.run(place.run(_order(1)))
        with pytest.raises(tool.ApprovalRefusedError, match='per order'):
            asyncio.run(place.approval_details(_order(2)))
        asyncio.run(place.run(_order(1)))
        asyncio.run(place.run(_order(1)))
        fourth = asyncio.run(place.run(_order(1)))

        assert 'REAL ORDER' in details
        assert not sent.is_error
        assert [order['dry_run'] for order in reader.orders] == [
            True,
            False,
            False,
            False,
        ]
        assert fourth.is_error
        assert 'a day' in fourth.text


class TestAlwaysAskedTools:
    """Outward actions are asked about every time, without "Always allow"."""

    def test_gate_holds_without_always_allow(self, tmp_path: Path) -> None:
        """place_test_order is held even when not configured and even with a grant, its card offers no "Always allow", and choosing it is refused.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path / 'workspace')
        store = user_request_store.UserRequestStore(layout)
        grants = permission_grants.PermissionGrants(layout)
        grants.grant('momentum', 'place_test_order')
        gate = permission_gate.PermissionGate(
            [],
            5,
            store,
            grants,
            event_bus_module.EventBus(),
        )
        call = messages.ToolCall(
            call_id='call-1',
            name='place_test_order',
            arguments={
                'symbol': 'INFY',
            },
        )

        assert gate.needs_permission('momentum', 'place_test_order')
        assert not gate.needs_permission('momentum', 'read_file')
        gate.hold('momentum', call, 'Worth Rs 1,500')
        request = store.pending()[0]
        assert request.content['always_allow_offered'] is False
        assert request.content['details'] == 'Worth Rs 1,500'
        assert request.expires_at is not None
        with pytest.raises(ValueError, match='every time'):
            permission_response.PermissionResponse(
                request, 'always_allow', ''
            ).check()

    def test_publishing_cards_stay_open_longer_than_orders(
        self, tmp_path: Path
    ) -> None:
        """A github_push card lapses after the publishing expiry, an order card after the short one.

        Args:
            tmp_path (Path): A temporary folder from pytest.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path / 'workspace')
        store = user_request_store.UserRequestStore(layout)
        gate = permission_gate.PermissionGate(
            [],
            5,
            store,
            permission_grants.PermissionGrants(layout),
            event_bus_module.EventBus(),
            60,
        )
        for name in [
            'github_push',
            'place_test_order',
        ]:
            gate.hold(
                'momentum',
                messages.ToolCall(call_id=name, name=name, arguments={}),
            )
        lifetimes = {}
        for request in store.pending():
            created = datetime.datetime.fromisoformat(request.created_at)
            expires = datetime.datetime.fromisoformat(request.expires_at)
            lifetimes[request.content['tool_name']] = round(
                (expires - created).total_seconds() / 60
            )

        assert lifetimes == {
            'github_push': 60,
            'place_test_order': 5,
        }
