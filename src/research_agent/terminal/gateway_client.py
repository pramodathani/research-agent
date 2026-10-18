"""Talks to a running gateway's HTTP routes, one method per route, as the web page's apiClient.ts does.

Every request carries the access token as a Bearer header, and names the terminal program as the client, so the analysts' requests answered here are recorded as answered "via terminal". A route that answers with an error raises GatewayError with the gateway's own explanation.

Typical usage example:

  async with GatewayClient('http://127.0.0.1:8140', token) as gateway:
      analysts = await gateway.analysts()
      reply = await gateway.send_message('general', '/status')
"""

import urllib.parse
from collections.abc import Sequence
from pathlib import Path
from types import TracebackType
from typing import Any, Self

import httpx

_TIMEOUT_SECONDS = 30.0
_JOURNAL_LIMIT = 1500


class GatewayError(Exception):
    """The gateway answered with an error, or could not be reached.

    Attributes:
        status_code: The HTTP status, or 0 when the gateway could not be reached.
        message: The gateway's explanation.
    """

    def __init__(self, status_code: int, message: str):
        """Creates the error.

        Args:
            status_code (int): The HTTP status, or 0 when the gateway could not be reached.
            message (str): The gateway's explanation.
        """
        super().__init__(f'HTTP {status_code}: {message}')
        self.status_code = status_code
        self.message = message


class GatewayClient:
    """A connection to the gateway's routes."""

    def __init__(
        self,
        base_url: str,
        access_token: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        """Creates the client without connecting.

        Args:
            base_url (str): The gateway's address, such as http://127.0.0.1:8140.
            access_token (str): The gateway's access token.
            transport (httpx.AsyncBaseTransport | None): A transport to use instead of the network, such as one that calls the gateway in the same process in tests.
        """
        self.base_url = base_url.rstrip('/')
        self._access_token = access_token
        self._http = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                'Authorization': f'Bearer {access_token}',
                'X-Research-Agent-Client': 'terminal',
            },
            timeout=_TIMEOUT_SECONDS,
            transport=transport,
        )

    async def __aenter__(self) -> Self:
        """Opens the client.

        Returns:
            GatewayClient: The client.
        """
        return self

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Closes the client's connections.

        Args:
            error_type (type[BaseException] | None): The type of the exception that ended the block, if any.
            error (BaseException | None): The exception, if any.
            traceback (TracebackType | None): Its traceback, if any.
        """
        await self.close()

    async def close(self) -> None:
        """Closes the client's connections."""
        await self._http.aclose()

    def events_address(self, analyst_name: str | None = None) -> str:
        """The WebSocket address of the event stream, with the token.

        Args:
            analyst_name (str | None): An analyst to keep only that analyst's events and events of no analyst, or None for every event.

        Returns:
            str: Such as ws://127.0.0.1:8140/ws/events?token=....
        """
        query = {
            'token': self._access_token,
        }
        if analyst_name is not None:
            query['analyst'] = analyst_name
        address = self.base_url.replace('http', 'ws', 1)
        return f'{address}/ws/events?{urllib.parse.urlencode(query)}'

    async def health(self) -> dict[str, Any]:
        """Whether the gateway is up; this route needs no token.

        Returns:
            dict[str, Any]: The status and each analyst's state.
        """
        return await self._json('GET', '/api/health')

    async def analysts(self) -> dict[str, Any]:
        """Every analyst's state, models and session.

        Returns:
            dict[str, Any]: The analysts.
        """
        return await self._json('GET', '/api/analysts')

    async def analyst(self, analyst_name: str) -> dict[str, Any]:
        """One analyst's state, with its persona.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's summary and Persona.md text.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}'
        )

    async def analyst_context(self, analyst_name: str) -> dict[str, Any]:
        """How full an analyst's context window is, and its tools.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst, its usage snapshot or None, and its tool names.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/context'
        )

    async def analyst_commands(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's slash commands and usable skills.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst and its command entries.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/commands'
        )

    async def send_message(
        self,
        analyst_name: str,
        text: str,
        attachment_ids: Sequence[str] = (),
    ) -> str:
        """Queues a message or /command for an analyst; the reply arrives on the event stream.

        Args:
            analyst_name (str): The analyst.
            text (str): The message or command.
            attachment_ids (Sequence[str]): Uploads to send with it.

        Returns:
            str: The trigger id that the reply's events carry.
        """
        answer = await self._json(
            'POST',
            f'/api/analysts/{self._part(analyst_name)}/messages',
            body={
                'text': text,
                'attachment_ids': list(attachment_ids),
            },
        )
        return answer['trigger_id']

    async def choose_model(
        self,
        analyst_name: str,
        backend_name: str | None,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Makes an analyst try one backend first, or go back to the configured order.

        Args:
            analyst_name (str): The analyst.
            backend_name (str | None): The backend, or None for the configured order.
            model (str | None): Another model of that backend's provider, or None for its configured model.

        Returns:
            dict[str, Any]: The analyst's new summary.
        """
        return await self._json(
            'POST',
            f'/api/analysts/{self._part(analyst_name)}/model',
            body={
                'backend': backend_name,
                'model': model,
            },
        )

    async def upload_attachment(
        self, analyst_name: str, file_path: Path
    ) -> dict[str, Any]:
        """Uploads a file for an analyst, to be named in a later message.

        Args:
            analyst_name (str): The analyst.
            file_path (Path): The file to upload.

        Returns:
            dict[str, Any]: The attachment, with its id, kind and any problem reading it.
        """
        with file_path.open('rb') as file:
            return await self._json(
                'POST',
                f'/api/analysts/{self._part(analyst_name)}/attachments',
                files={
                    'file': (file_path.name, file),
                },
            )

    async def attachment_bytes(
        self, analyst_name: str, attachment_id: str
    ) -> bytes:
        """Downloads an attachment.

        Args:
            analyst_name (str): The analyst.
            attachment_id (str): The attachment's id.

        Returns:
            bytes: The file's contents.
        """
        return await self._bytes(
            f'/api/analysts/{self._part(analyst_name)}/attachments/{self._part(attachment_id)}'
        )

    async def picture_bytes(
        self, analyst_name: str, picture_path: str
    ) -> bytes:
        """Downloads a picture from inside an analyst's folder.

        Args:
            analyst_name (str): The analyst.
            picture_path (str): The picture's path relative to the analyst folder.

        Returns:
            bytes: The picture's contents.
        """
        encoded = '/'.join(
            self._part(segment) for segment in picture_path.split('/')
        )
        return await self._bytes(
            f'/api/analysts/{self._part(analyst_name)}/pictures/{encoded}'
        )

    async def pause(self, analyst_name: str) -> dict[str, Any]:
        """Stops an analyst asking models until it is resumed.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's new summary.
        """
        return await self._json(
            'POST', f'/api/analysts/{self._part(analyst_name)}/pause'
        )

    async def analyst_records(self) -> dict[str, Any]:
        """Every analyst's record, retired ones included.

        Returns:
            dict[str, Any]: The records, oldest first, each saying whether the analyst is running.
        """
        return await self._json('GET', '/api/analyst-records')

    async def create_analyst(self, analyst: dict[str, Any]) -> dict[str, Any]:
        """Creates an analyst and starts it.

        Args:
            analyst (dict[str, Any]): The new analyst: name, project, and optionally source, instructions, backend_order and introduce.

        Returns:
            dict[str, Any]: Its record.
        """
        return await self._json('POST', '/api/analysts', body=analyst)

    async def set_project_stage(
        self,
        analyst_name: str,
        stage: str,
        reason: str,
    ) -> dict[str, Any]:
        """Puts an analyst's project in a stage.

        Args:
            analyst_name (str): The analyst.
            stage (str): The stage's short name.
            reason (str): Why, or an empty string.

        Returns:
            dict[str, Any]: The project afterwards.
        """
        return await self._json(
            'POST',
            f'/api/projects/{self._part(analyst_name)}/stage',
            body={
                'stage': stage,
                'reason': reason,
            },
        )

    async def retire_analyst(self, analyst_name: str) -> dict[str, Any]:
        """Stops an analyst and marks it retired; its files stay.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: Its record, now retired.
        """
        return await self._json(
            'POST', f'/api/analysts/{self._part(analyst_name)}/retire'
        )

    async def restore_analyst(self, analyst_name: str) -> dict[str, Any]:
        """Brings a retired analyst back.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: Its record.
        """
        return await self._json(
            'POST', f'/api/analysts/{self._part(analyst_name)}/restore'
        )

    async def resume(self, analyst_name: str) -> dict[str, Any]:
        """Makes a paused analyst answer again.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The analyst's new summary.
        """
        return await self._json(
            'POST', f'/api/analysts/{self._part(analyst_name)}/resume'
        )

    async def requests(self, status: str = 'pending') -> list[dict[str, Any]]:
        """The analysts' questions, plans and permission requests.

        Args:
            status (str): "pending" for the ones waiting for an answer, or "all".

        Returns:
            list[dict[str, Any]]: The requests.
        """
        answer = await self._json(
            'GET',
            '/api/requests',
            parameters={
                'status': status,
            },
        )
        return answer['requests']

    async def answer_questions(
        self,
        request_id: str,
        answers: Sequence[dict[str, Any]],
    ) -> dict[str, Any]:
        """Answers an analyst's questions.

        Args:
            request_id (str): The request.
            answers (Sequence[dict[str, Any]]): One answer per question, each with "selected" labels and "other" text.

        Returns:
            dict[str, Any]: The request, now answered.
        """
        return await self._json(
            'POST',
            f'/api/requests/{self._part(request_id)}/answer',
            body={
                'answers': list(answers),
            },
        )

    async def decide_plan(
        self,
        request_id: str,
        decision: str,
        feedback: str,
    ) -> dict[str, Any]:
        """Approves an analyst's plan or asks it to keep planning.

        Args:
            request_id (str): The request.
            decision (str): "approve" or "revise".
            feedback (str): What to change, or notes on the approval.

        Returns:
            dict[str, Any]: The request, now answered.
        """
        return await self._json(
            'POST',
            f'/api/requests/{self._part(request_id)}/plan',
            body={
                'decision': decision,
                'feedback': feedback,
            },
        )

    async def decide_permission(
        self,
        request_id: str,
        decision: str,
        reason: str,
    ) -> dict[str, Any]:
        """Allows or denies a tool call that needs permission.

        Args:
            request_id (str): The request.
            decision (str): "allow_once", "always_allow" or "deny".
            reason (str): Why, sent to the analyst with a denial.

        Returns:
            dict[str, Any]: The request, with the call's result when it ran.
        """
        return await self._json(
            'POST',
            f'/api/requests/{self._part(request_id)}/permission',
            body={
                'decision': decision,
                'reason': reason,
            },
        )

    async def dismiss_request(self, request_id: str) -> dict[str, Any]:
        """Dismisses a question or plan without answering it.

        Args:
            request_id (str): The request.

        Returns:
            dict[str, Any]: The request, now dismissed.
        """
        return await self._json(
            'POST', f'/api/requests/{self._part(request_id)}/dismiss'
        )

    async def permission_grants(self) -> list[dict[str, Any]]:
        """The tools each analyst may call without asking.

        Returns:
            list[dict[str, Any]]: The grants, each with analyst, tool_name and granted_at.
        """
        answer = await self._json('GET', '/api/permissions')
        return answer['grants']

    async def revoke_permission(
        self, analyst_name: str, tool_name: str
    ) -> dict[str, Any]:
        """Makes an analyst ask again before calling a tool.

        Args:
            analyst_name (str): The analyst.
            tool_name (str): The tool.

        Returns:
            dict[str, Any]: Whether a grant was revoked.
        """
        return await self._json(
            'POST',
            '/api/permissions/revoke',
            body={
                'analyst': analyst_name,
                'tool_name': tool_name,
            },
        )

    async def analyst_journal(
        self,
        analyst_name: str,
        limit: int = _JOURNAL_LIMIT,
        day: str | None = None,
    ) -> dict[str, Any]:
        """An analyst's events of one day, oldest first.

        Args:
            analyst_name (str): The analyst.
            limit (int): The most events to return, newest kept.
            day (str | None): The day as YYYY-MM-DD, or None for today.

        Returns:
            dict[str, Any]: The day and its events.
        """
        parameters = {
            'limit': str(limit),
        }
        if day is not None:
            parameters['day'] = day
        return await self._json(
            'GET',
            f'/api/analysts/{self._part(analyst_name)}/journal',
            parameters=parameters,
        )

    async def journal(self, limit: int = _JOURNAL_LIMIT) -> dict[str, Any]:
        """Today's events that belong to no analyst, oldest first.

        Args:
            limit (int): The most events to return, newest kept.

        Returns:
            dict[str, Any]: The day and its events.
        """
        return await self._json(
            'GET',
            '/api/journal',
            parameters={
                'limit': str(limit),
            },
        )

    async def sessions(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's sessions.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The current session id and every session with its exchange count.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/sessions'
        )

    async def session(
        self, analyst_name: str, session_id: str
    ) -> dict[str, Any]:
        """One session's exchanges.

        Args:
            analyst_name (str): The analyst.
            session_id (str): The session.

        Returns:
            dict[str, Any]: The session id and its exchanges.
        """
        return await self._json(
            'GET',
            f'/api/analysts/{self._part(analyst_name)}/sessions/{self._part(session_id)}',
        )

    async def summaries(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's daily summaries.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The summaries, each with date and text.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/summaries'
        )

    async def notes(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's notes files.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The notes, each with file and text.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/notes'
        )

    async def search(self, analyst_name: str, keywords: str) -> dict[str, Any]:
        """Searches an analyst's memory.

        Args:
            analyst_name (str): The analyst.
            keywords (str): The words to look for.

        Returns:
            dict[str, Any]: Whether every word matched, and the hits.
        """
        return await self._json(
            'GET',
            f'/api/analysts/{self._part(analyst_name)}/search',
            parameters={
                'keywords': keywords,
                'limit': '40',
            },
        )

    async def files(self) -> dict[str, Any]:
        """The files the user may edit.

        Returns:
            dict[str, Any]: The files, each with name, analyst, whether it exists and its size.
        """
        return await self._json('GET', '/api/files')

    async def file_text(
        self, name: str, analyst_name: str | None
    ) -> dict[str, Any]:
        """Reads an editable file.

        Args:
            name (str): The file's name, such as "ResearchNotes.md".
            analyst_name (str | None): Its analyst, or None for a shared file.

        Returns:
            dict[str, Any]: The name, analyst and text.
        """
        parameters = {
            'name': name,
        }
        if analyst_name is not None:
            parameters['analyst'] = analyst_name
        return await self._json(
            'GET', '/api/files/content', parameters=parameters
        )

    async def save_file(
        self,
        name: str,
        analyst_name: str | None,
        text: str,
    ) -> dict[str, Any]:
        """Writes an editable file.

        Args:
            name (str): The file's name.
            analyst_name (str | None): Its analyst, or None for a shared file.
            text (str): The new text.

        Returns:
            dict[str, Any]: The number of characters written.
        """
        return await self._json(
            'PUT',
            '/api/files/content',
            body={
                'name': name,
                'analyst': analyst_name,
                'text': text,
            },
        )

    async def proposals(self) -> dict[str, Any]:
        """The changes analysts propose to the user's files.

        Returns:
            dict[str, Any]: The proposals, each with its unified diff.
        """
        return await self._json('GET', '/api/proposals')

    async def decide_proposal(
        self, proposal_id: str, accept: bool
    ) -> dict[str, Any]:
        """Accepts or rejects a proposal.

        Args:
            proposal_id (str): The proposal.
            accept (bool): True to apply it, False to reject it.

        Returns:
            dict[str, Any]: The outcome.
        """
        action = 'reject'
        if accept:
            action = 'accept'
        return await self._json(
            'POST', f'/api/proposals/{self._part(proposal_id)}/{action}'
        )

    async def jobs(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's scheduled jobs and their latest runs.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The jobs and recent runs.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/jobs'
        )

    async def create_job(
        self, analyst_name: str, job: dict[str, Any]
    ) -> dict[str, Any]:
        """Schedules a new job for an analyst.

        Args:
            analyst_name (str): The analyst.
            job (dict[str, Any]): The job: name, schedule, run_at, and instructions or command.

        Returns:
            dict[str, Any]: The job as stored.
        """
        return await self._json(
            'POST', f'/api/analysts/{self._part(analyst_name)}/jobs', body=job
        )

    async def delete_job(
        self, analyst_name: str, job_id: str
    ) -> dict[str, Any]:
        """Removes a scheduled job.

        Args:
            analyst_name (str): The analyst.
            job_id (str): The job.

        Returns:
            dict[str, Any]: The deleted job's id.
        """
        return await self._json(
            'DELETE',
            f'/api/analysts/{self._part(analyst_name)}/jobs/{self._part(job_id)}',
        )

    async def run_job(self, analyst_name: str, job_id: str) -> dict[str, Any]:
        """Runs a scheduled job now.

        Args:
            analyst_name (str): The analyst.
            job_id (str): The job.

        Returns:
            dict[str, Any]: The started job's id.
        """
        return await self._json(
            'POST',
            f'/api/analysts/{self._part(analyst_name)}/jobs/{self._part(job_id)}/run',
        )

    async def skills(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's usable and hidden skills.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The available and hidden skills.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/skills'
        )

    async def subagents(self) -> dict[str, Any]:
        """The subagent definitions, and files that could not be read.

        Returns:
            dict[str, Any]: The subagents and the broken files.
        """
        return await self._json('GET', '/api/subagents')

    async def mcp_servers(self) -> dict[str, Any]:
        """The MCP servers and their tools.

        Returns:
            dict[str, Any]: The servers.
        """
        return await self._json('GET', '/api/mcp')

    async def packages(self) -> dict[str, Any]:
        """The installed packages.

        Returns:
            dict[str, Any]: The packages.
        """
        return await self._json('GET', '/api/packages')

    async def checkpoints(self, analyst_name: str) -> dict[str, Any]:
        """An analyst's checkpoints, newest first.

        Args:
            analyst_name (str): The analyst.

        Returns:
            dict[str, Any]: The checkpoints.
        """
        return await self._json(
            'GET', f'/api/analysts/{self._part(analyst_name)}/checkpoints'
        )

    async def restore_checkpoint(
        self, analyst_name: str, checkpoint_id: str
    ) -> dict[str, Any]:
        """Puts an analyst's own files back as they were at a checkpoint.

        Args:
            analyst_name (str): The analyst.
            checkpoint_id (str): The checkpoint.

        Returns:
            dict[str, Any]: The restored checkpoint and the checkpoint that undoes it.
        """
        return await self._json(
            'POST',
            f'/api/analysts/{self._part(analyst_name)}/checkpoints/{self._part(checkpoint_id)}/restore',
        )

    async def usage(self) -> dict[str, Any]:
        """Today's model calls, tokens and costs, and Claude's limits.

        Returns:
            dict[str, Any]: The usage per analyst and backend, and the rate limits.
        """
        return await self._json('GET', '/api/usage')

    async def configuration(self) -> dict[str, Any]:
        """The configuration file's settings, with secrets masked.

        Returns:
            dict[str, Any]: The settings, by section.
        """
        return await self._json('GET', '/api/configuration')

    async def apps(self) -> list[dict[str, Any]]:
        """The packages' web apps.

        Returns:
            list[dict[str, Any]]: The apps, each with its health and unit state.
        """
        answer = await self._json('GET', '/api/apps')
        return answer['apps']

    async def app_action(
        self, package_name: str, action: str
    ) -> dict[str, Any]:
        """Starts, stops or restarts a package's app.

        Args:
            package_name (str): The package.
            action (str): "start", "stop" or "restart".

        Returns:
            dict[str, Any]: The app's new state.
        """
        return await self._json(
            'POST', f'/api/apps/{self._part(package_name)}/{action}'
        )

    async def telegram(self) -> dict[str, Any]:
        """The Telegram channel's state, pairings and paired chats.

        Returns:
            dict[str, Any]: The Telegram status.
        """
        answer = await self._json('GET', '/api/channels')
        return answer['telegram']

    async def approve_pairing(self, code: str) -> dict[str, Any]:
        """Pairs the Telegram chat that the bot gave a code.

        Args:
            code (str): The code.

        Returns:
            dict[str, Any]: The paired chat.
        """
        return await self._json(
            'POST',
            f'/api/channels/telegram/pairings/{self._part(code)}/approve',
        )

    async def revoke_pairing(self, chat_id: int) -> dict[str, Any]:
        """Unpairs a Telegram chat.

        Args:
            chat_id (int): The chat.

        Returns:
            dict[str, Any]: The outcome.
        """
        return await self._json(
            'DELETE', f'/api/channels/telegram/chats/{chat_id}'
        )

    async def _json(
        self,
        method: str,
        path: str,
        body: Any = None,
        parameters: dict[str, str] | None = None,
        files: dict[str, Any] | None = None,
    ) -> Any:
        """Sends one request and reads its JSON answer.

        Args:
            method (str): The HTTP method.
            path (str): The route, such as /api/analysts.
            body (Any): A JSON body, or None.
            parameters (dict[str, str] | None): Query parameters, or None.
            files (dict[str, Any] | None): Multipart files, or None.

        Returns:
            Any: The decoded answer.

        Raises:
            GatewayError: The gateway could not be reached or answered with an error.
        """
        response = await self._send(method, path, body, parameters, files)
        return response.json()

    async def _bytes(self, path: str) -> bytes:
        """Downloads a file.

        Args:
            path (str): The route.

        Returns:
            bytes: The file's contents.

        Raises:
            GatewayError: The gateway could not be reached or answered with an error.
        """
        response = await self._send('GET', path)
        return response.content

    async def _send(
        self,
        method: str,
        path: str,
        body: Any = None,
        parameters: dict[str, str] | None = None,
        files: dict[str, Any] | None = None,
    ) -> httpx.Response:
        """Sends one request and checks its status.

        Args:
            method (str): The HTTP method.
            path (str): The route.
            body (Any): A JSON body, or None.
            parameters (dict[str, str] | None): Query parameters, or None.
            files (dict[str, Any] | None): Multipart files, or None.

        Returns:
            httpx.Response: The response, whose status is below 400.

        Raises:
            GatewayError: The gateway could not be reached or answered with an error.
        """
        try:
            response = await self._http.request(
                method,
                path,
                json=body,
                params=parameters,
                files=files,
            )
        except httpx.TransportError as error:
            raise GatewayError(
                0,
                f'The gateway at {self.base_url} does not answer ({error.__class__.__name__}). Start it with `bin/research-agent serve` or `systemctl --user start research-agent`.',
            ) from error
        if response.status_code >= 400:
            raise GatewayError(response.status_code, self._explain(response))
        return response

    def _explain(self, response: httpx.Response) -> str:
        """The gateway's explanation of an error.

        Args:
            response (httpx.Response): The error response.

        Returns:
            str: FastAPI's detail text when there is one, otherwise the body.
        """
        try:
            detail = response.json().get('detail')
        except ValueError:
            return response.text
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list):
            messages = []
            for item in detail:
                if isinstance(item, dict):
                    messages.append(str(item.get('msg', item)))
                else:
                    messages.append(str(item))
            return '; '.join(messages)
        return response.text

    def _part(self, value: str) -> str:
        """Encodes one path segment.

        Args:
            value (str): The segment, such as an analyst name.

        Returns:
            str: The segment, safe to put in a URL path.
        """
        return urllib.parse.quote(value, safe='')
