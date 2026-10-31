"""The `research-agent Research Analysts` commands: list, create, retire and restore Research Analysts, and set a project's stage, through the running gateway.

They talk to the gateway rather than writing the Research Analysts' folders themselves, because the gateway owns the running Research Analysts: a new Research Analyst must be built and started inside it, and a retired one stopped there.

Typical usage example:

  commands = ResearchAnalystCommands('http://127.0.0.1:8140', token)
  exit_code = asyncio.run(commands.create('momentum', 'Jegadeesh and Titman (1993) on NSE shares', '', ''))
"""

import sys
from typing import Any, TextIO

from research_agent.research_analysts import project_stages
from research_agent.terminal import gateway_client


class ResearchAnalystCommands:
    """Changes which Research Analysts exist, for the user at a terminal."""

    def __init__(
        self,
        base_url: str,
        access_token: str,
        output: TextIO = sys.stdout,
    ):
        """Creates the commands.

        Args:
            base_url (str): The gateway's address, such as http://127.0.0.1:8140.
            access_token (str): The gateway's access token.
            output (TextIO): Where to print.
        """
        self._base_url = base_url
        self._access_token = access_token
        self._output = output

    async def list(self) -> int:
        """Prints every Research Analyst with its state and project.

        Returns:
            int: 0 when the gateway answered, 1 otherwise.
        """
        try:
            async with self._gateway() as gateway:
                records = (await gateway.research_analyst_records())['records']
        except gateway_client.GatewayError as error:
            return self._problem(error)
        for record in records:
            state = 'running'
            if record['retired']:
                state = 'retired'
            elif not record['running']:
                state = 'not running'
            self._print(f'{record["name"]} ({state}): {record["project"]}')
            if record['source']:
                self._print(f'  source: {record["source"]}')
            if record.get('stage'):
                stage = project_stages.ProjectStages().find(record['stage'])
                self._print(f'  stage: {stage.title}')
        return 0

    async def set_stage(self, name: str, stage: str, reason: str) -> int:
        """Puts a Research Analyst's project in a stage.

        Args:
            name (str): The Research Analyst.
            stage (str): The stage's short name.
            reason (str): Why, or an empty string.

        Returns:
            int: 0 when the stage was set, 1 otherwise.
        """
        try:
            async with self._gateway() as gateway:
                project = await gateway.set_project_stage(name, stage, reason)
        except gateway_client.GatewayError as error:
            return self._problem(error)
        self._print(
            f'{name} is now in stage {project["position"]} of 10, {project["stage_title"]}. It sees the change from its next turn.'
        )
        return 0

    async def create(
        self,
        name: str,
        project: str,
        source: str,
        instructions: str,
    ) -> int:
        """Creates a Research Analyst, which then introduces itself on the web page and in Telegram.

        Args:
            name (str): The Research Analyst's name.
            project (str): What it will work on.
            source (str): The paper, link or title the project starts from, or an empty string.
            instructions (str): Anything else it should know, or an empty string.

        Returns:
            int: 0 when it was created, 1 otherwise.
        """
        try:
            async with self._gateway() as gateway:
                record = await gateway.create_research_analyst(
                    {
                        'name': name,
                        'project': project,
                        'source': source,
                        'instructions': instructions,
                    }
                )
        except gateway_client.GatewayError as error:
            return self._problem(error)
        self._print(
            f'Created {record["name"]}. It is reading its project now; its first reply will appear on the web page and in Telegram, or ask it with: research-agent send --research-analyst {record["name"]} "..."'
        )
        return 0

    async def retire(self, name: str) -> int:
        """Retires a Research Analyst.

        Args:
            name (str): The Research Analyst.

        Returns:
            int: 0 when it was retired, 1 otherwise.
        """
        try:
            async with self._gateway() as gateway:
                await gateway.retire_research_analyst(name)
        except gateway_client.GatewayError as error:
            return self._problem(error)
        self._print(
            f'Retired {name}. Its files stay; bring it back with: research-agent Research Analysts restore {name}'
        )
        return 0

    async def restore(self, name: str) -> int:
        """Brings a retired Research Analyst back.

        Args:
            name (str): The Research Analyst.

        Returns:
            int: 0 when it is running again, 1 otherwise.
        """
        try:
            async with self._gateway() as gateway:
                await gateway.restore_research_analyst(name)
        except gateway_client.GatewayError as error:
            return self._problem(error)
        self._print(f'{name} is running again, with its memory and sessions.')
        return 0

    def _gateway(self) -> gateway_client.GatewayClient:
        """Opens a client for the gateway.

        Returns:
            gateway_client.GatewayClient: The client, used as an async context manager.
        """
        return gateway_client.GatewayClient(self._base_url, self._access_token)

    def _problem(self, error: gateway_client.GatewayError) -> int:
        """Prints why a command failed.

        Args:
            error (gateway_client.GatewayError): The gateway's error.

        Returns:
            int: 1, the exit status for a failure.
        """
        if error.status_code == 0:
            print(
                f'The gateway at {self._base_url} does not answer: {error.message}. Start it with `systemctl --user start research-agent`.',
                file=sys.stderr,
            )
            return 1
        print(error.message, file=sys.stderr)
        return 1

    def _print(self, line: Any) -> None:
        """Prints one line.

        Args:
            line (Any): The line.
        """
        print(line, file=self._output)
