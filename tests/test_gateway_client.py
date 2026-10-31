"""Tests for GatewayClient, run against the gateway in the same process."""

import asyncio
from typing import Any

import httpx
import pytest

from research_agent.configuration import agent_configuration
from research_agent.gateway import access_guard
from research_agent.gateway import gateway_application
from research_agent.runtime import event_bus as event_bus_module
from research_agent.runtime import no_model_turn_runner
from research_agent.runtime import research_analyst_runtime
from research_agent.terminal import gateway_client

_TOKEN = 'test-token-that-is-long-enough-1234567890'


def _gateway_transport() -> httpx.ASGITransport:
    """Builds a gateway with one Research Analyst, reached without the network.

    Returns:
        httpx.ASGITransport: A transport that calls the gateway in this process.
    """
    event_bus = event_bus_module.EventBus()
    research_analysts = {
        'general': research_analyst_runtime.ResearchAnalystRuntime(
            agent_configuration.ResearchAnalystConfiguration(name='general'),
            event_bus,
            no_model_turn_runner.NoModelTurnRunner(),
        ),
    }
    application = gateway_application.GatewayApplication(
        event_bus,
        research_analysts,
        access_guard.AccessGuard(_TOKEN),
    ).build()
    return httpx.ASGITransport(app=application)


def _call(token: str, method_name: str, *arguments: Any) -> Any:
    """Calls one GatewayClient method against the in-process gateway.

    Args:
        token (str): The access token to send.
        method_name (str): The method to call.
        *arguments (Any): Its arguments.

    Returns:
        Any: The method's answer.
    """

    async def call() -> Any:
        """Opens the client, calls the method and closes the client.

        Returns:
            Any: The method's answer.
        """
        client = gateway_client.GatewayClient(
            'http://gateway', token, transport=_gateway_transport()
        )
        async with client:
            method = getattr(client, method_name)
            return await method(*arguments)

    return asyncio.run(call())


class TestGatewayClient:
    """Tests for answers and errors."""

    def test_research_analysts(self) -> None:
        """The Research Analysts route lists the Research Analyst."""
        answer = _call(_TOKEN, 'research_analysts')

        assert answer['research_analysts'][0]['name'] == 'general'

    def test_research_analyst_commands(self) -> None:
        """The commands route lists the built-in commands with how they run."""
        answer = _call(_TOKEN, 'research_analyst_commands', 'general')

        commands = {}
        for entry in answer['commands']:
            commands[entry['usage']] = entry
        assert commands['/status']['runs'] == 'at_once'
        assert commands['/btw <question>']['runs'] == 'beside'
        assert commands['/new']['runs'] == 'queued'
        assert commands['/stop']['runs'] == 'at_once'
        assert '/<skill-name> ...' not in commands

    def test_a_wrong_token_raises(self) -> None:
        """A wrong token is reported with the gateway's explanation."""
        with pytest.raises(gateway_client.GatewayError) as raised:
            _call('wrong', 'research_analysts')

        assert raised.value.status_code == 401
        assert 'access token' in raised.value.message

    def test_an_unknown_research_analyst_raises(self) -> None:
        """An unknown Research Analyst is a 404."""
        with pytest.raises(gateway_client.GatewayError) as raised:
            _call(_TOKEN, 'research_analyst_context', 'nobody')

        assert raised.value.status_code == 404

    def test_events_address(self) -> None:
        """The event stream's address carries the token and the Research Analyst."""
        client = gateway_client.GatewayClient('http://127.0.0.1:8140', 'a b')

        assert (
            client.events_address('general')
            == 'ws://127.0.0.1:8140/ws/events?token=a+b&research_analyst=general'
        )
        asyncio.run(client.close())
