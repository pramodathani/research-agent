"""The one place research-agent itself reads market data from UBI, through tradingmachine's client.

tradingmachine is synchronous, so each request runs in a worker thread and the analysts keep working while UBI answers. A lock lets one request run at a time, as the tradingmachine MCP server does, because UBI holds a single access token and the brokers' rate limits are shared.

The client is built from tradingmachine's own `.env`, named by `tradingmachine_environment_file` in research_agent.toml. Left to itself, tradingmachine would look for a `.env` in the gateway's folder and find research-agent's, which has no UBI settings. The settings are read into the client only, never into the gateway's environment, so the analysts' sandboxes and Claude Code processes never see them.

Only read routes are used. UBI's batch prices route is a POST, because it takes a list of instruments in its body, but it reads.

Typical usage example:

  reader = MarketDataReader(Path('/home/pramod/Projects/tradingmachine/.env'))
  master = await reader.call(lambda: reader.get('/api/instruments/master', {'exchange': 'nse', 'segment': 'equities'}))
"""

import asyncio
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from tradingmachine.unified_broker_interface import client as ubi_client
from tradingmachine.utilities import (
    configuration as tradingmachine_configuration,
)

_Result = TypeVar('_Result')


class MarketDataError(RuntimeError):
    """Market data cannot be read, because tradingmachine is not configured."""


class MarketDataReader:
    """Reads instrument lists and prices from UBI."""

    def __init__(self, environment_file: Path | None):
        """Remembers where tradingmachine's settings are, without connecting.

        Args:
            environment_file (Path | None): tradingmachine's `.env` file, or None when research_agent.toml names none.
        """
        self._environment_file = environment_file
        self._client = None
        self._lock = threading.Lock()

    async def call(self, work: Callable[[], _Result]) -> _Result:
        """Runs one piece of UBI work in a worker thread, one at a time.

        Args:
            work (Callable[[], _Result]): The work, such as reading a batch of prices.

        Returns:
            _Result: What the work returned.

        Raises:
            MarketDataError: tradingmachine's .env is not configured.
            tradingmachine.unified_broker_interface.exceptions.UnifiedBrokerInterfaceError: UBI refused or failed the request.
        """
        return await asyncio.to_thread(self._locked, work)

    def get(self, path: str, parameters: dict[str, Any] | None = None) -> Any:
        """Sends a GET request to one of UBI's read routes. Call it inside call().

        Args:
            path (str): The route, such as /api/instruments/master.
            parameters (dict[str, Any] | None): The query parameters, or None.

        Returns:
            Any: UBI's decoded JSON answer.
        """
        return self._shared_client().get(path, params=parameters)

    def post(self, path: str, body: dict[str, Any]) -> Any:
        """Sends a POST request to one of UBI's batch read routes, such as /api/instruments/prices. Call it inside call().

        Args:
            path (str): The route.
            body (dict[str, Any]): The request body.

        Returns:
            Any: UBI's decoded JSON answer.
        """
        return self._shared_client().post(path, body=body)

    def _locked(self, work: Callable[[], _Result]) -> _Result:
        """Runs the work while holding the UBI lock.

        Args:
            work (Callable[[], _Result]): The work.

        Returns:
            _Result: What the work returned.
        """
        with self._lock:
            return work()

    def _shared_client(self) -> ubi_client.UnifiedBrokerInterface:
        """The UBI client, built on first use from tradingmachine's settings.

        Returns:
            ubi_client.UnifiedBrokerInterface: The client.

        Raises:
            MarketDataError: No .env is configured, or the file does not exist.
        """
        if self._client is None:
            if (
                self._environment_file is None
                or not self._environment_file.is_file()
            ):
                raise MarketDataError(
                    'Market data is not available: research_agent.toml names no tradingmachine_environment_file, or the file does not exist.'
                )
            settings = tradingmachine_configuration.Configuration(
                environment_file=str(self._environment_file),
            )
            self._client = ubi_client.UnifiedBrokerInterface(
                project_configuration=settings,
            )
        return self._client
