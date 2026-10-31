"""Serves the Research Analyst's readable files over HTTP on 127.0.0.1, for screenshot_page.

screenshot_page runs Chrome in the gateway, outside the sandbox that hides secret files, so a local page must not be opened as a file:// address: a file page may load other files, and a page the Research Analyst wrote could embed a hidden .env. Served from here instead, the page is an ordinary web page, which Chrome never lets load file:// addresses, and every file it asks for, by any path, passes the Research Analyst's read rules first; anything else gets 404.

The server listens on a free port only while one screenshot is taken.

Typical usage example:

  with LocalFileServer(policy) as server:
      address = server.address_of(path)
"""

import http.server
import mimetypes
import threading
import urllib.parse
from pathlib import Path
from typing import Self

from research_agent.tools import path_policy as path_policy_module


class _PolicyServer(http.server.ThreadingHTTPServer):
    """A local HTTP server that knows the read rules its handler applies.

    Attributes:
        policy: The Research Analyst's read rules.
    """

    daemon_threads = True

    def __init__(self, policy: path_policy_module.PathPolicy):
        """Binds a free port on 127.0.0.1.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules.
        """
        super().__init__(('127.0.0.1', 0), _PolicyHandler)
        self.policy = policy


class _PolicyHandler(http.server.BaseHTTPRequestHandler):
    """Answers each request with the file at that absolute path, if the read rules allow it."""

    def do_GET(self) -> None:
        """Sends the file, or 404."""
        self._answer(include_body=True)

    def do_HEAD(self) -> None:
        """Sends the file's headers, or 404."""
        self._answer(include_body=False)

    def log_message(self, format: str, *arguments: object) -> None:
        """Keeps request lines out of the gateway's log.

        Args:
            format (str): The message's format, as http.server passes it.
            *arguments (object): Its values.
        """
        del format, arguments

    def _answer(self, include_body: bool) -> None:
        """Answers one request.

        Args:
            include_body (bool): Whether to send the file's contents, False for HEAD.
        """
        requested = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        try:
            path = self.server.policy.readable(requested)
        except path_policy_module.PathRefusedError:
            self.send_error(404)
            return
        if not path.is_file():
            self.send_error(404)
            return
        content = path.read_bytes()
        media_type = mimetypes.guess_type(path.name)[0]
        self.send_response(200)
        self.send_header(
            'Content-Type', media_type or 'application/octet-stream'
        )
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        if include_body:
            self.wfile.write(content)


class LocalFileServer:
    """Serves readable files while it is open."""

    def __init__(self, policy: path_policy_module.PathPolicy):
        """Creates the server without starting it.

        Args:
            policy (path_policy_module.PathPolicy): The Research Analyst's read rules.
        """
        self._policy = policy
        self._server: _PolicyServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> Self:
        """Starts serving in a background thread.

        Returns:
            LocalFileServer: This server.
        """
        self._server = _PolicyServer(self._policy)
        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True
        )
        self._thread.start()
        return self

    def __exit__(self, *exception: object) -> None:
        """Stops serving.

        Args:
            *exception (object): The exception that ended the block, if any; it is not suppressed.
        """
        del exception
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()

    def address_of(self, path: Path) -> str:
        """The address at which a file is served.

        Args:
            path (Path): A resolved, readable file.

        Returns:
            str: Such as http://127.0.0.1:41234/home/user/.../site/index.html.
        """
        port = self._server.server_address[1]
        return f'http://127.0.0.1:{port}{urllib.parse.quote(path.as_posix())}'
