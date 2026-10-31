"""Runs gh and git in the gateway for a study's repository, with the user's own GitHub login.

The gateway, not the Research Analyst's sandbox, runs these programs. gh keeps the user's token in the desktop keyring and git reaches it through gh's credential helper, so the token never enters a sandbox or anything the model wrote. Each method here is called only after the user has approved the action on an approval card.

Typical usage example:

  client = GitHubClient('pramodathani')
  await client.create_repository('jegadeesh-titman-momentum-india', 'Momentum on NSE shares', project_directory)
"""

import asyncio
import dataclasses
import re
from pathlib import Path

REPOSITORY_NAME_PREFIX = 'Research-Paper-'
DESCRIPTION_PREFIX = 'Research Paper - '
_TIMEOUT_SECONDS = 600.0
_REPOSITORY_NAME_PATTERN = re.compile(r'^[A-Za-z0-9._-]{1,100}$')
_REMOTE_PATTERN = re.compile(
    r'github\.com[:/](?P<owner>[A-Za-z0-9-]+)/(?P<name>[A-Za-z0-9._-]+?)(?:\.git)?/?$'
)


class GitHubError(RuntimeError):
    """A gh or git command failed, or a repository is not one the gateway may act on."""


@dataclasses.dataclass(frozen=True)
class CommandOutcome:
    """What one command printed and how it ended.

    Attributes:
        exit_status: The exit status.
        output: Its standard output and error together.
    """

    exit_status: int
    output: str


class GitHubClient:
    """The user's GitHub account, as seen through gh and git.

    Attributes:
        owner: The account study repositories are created under.
    """

    def __init__(self, owner: str, gh_command: str = 'gh'):
        """Remembers the account and the gh program.

        Args:
            owner (str): The GitHub account.
            gh_command (str): The gh program.
        """
        self.owner = owner
        self._gh_command = gh_command

    def check_name(self, name: str) -> None:
        """Checks a repository name.

        Args:
            name (str): The name, without the owner.

        Raises:
            GitHubError: The name has characters GitHub does not allow.
        """
        if not _REPOSITORY_NAME_PATTERN.fullmatch(name):
            raise GitHubError(
                f'{name!r} is not a valid repository name; use letters, digits, ".", "-" and "_"'
            )

    def study_repository_name(self, name: str) -> str:
        """Gives a study repository's name the prefix every study repository carries.

        A name that already starts with the prefix, in any letter case, has it written the standard way instead of getting a second one.

        Args:
            name (str): The name the Research Analyst chose, with or without the prefix.

        Returns:
            str: The name starting with REPOSITORY_NAME_PREFIX.
        """
        prefix_length = len(REPOSITORY_NAME_PREFIX)
        if name[:prefix_length].lower() == REPOSITORY_NAME_PREFIX.lower():
            name = name[prefix_length:]
        return f'{REPOSITORY_NAME_PREFIX}{name}'

    def study_description(self, description: str) -> str:
        """Gives a study repository's description the prefix every study repository carries.

        Args:
            description (str): The description the Research Analyst wrote, with or without the prefix.

        Returns:
            str: The description starting with DESCRIPTION_PREFIX.
        """
        prefix_length = len(DESCRIPTION_PREFIX)
        if description[:prefix_length].lower() == DESCRIPTION_PREFIX.lower():
            description = description[prefix_length:]
        return f'{DESCRIPTION_PREFIX}{description}'

    def repository_url(self, name: str) -> str:
        """The web address of one of the owner's repositories.

        Args:
            name (str): The repository's name.

        Returns:
            str: The address.
        """
        return f'https://github.com/{self.owner}/{name}'

    def pages_url(self, name: str) -> str:
        """The GitHub Pages address of one of the owner's repositories.

        Args:
            name (str): The repository's name.

        Returns:
            str: The address.
        """
        return f'https://{self.owner.lower()}.github.io/{name}/'

    async def origin_repository(self, project_directory: Path) -> str | None:
        """Finds which of the owner's repositories a study's origin remote points to.

        Args:
            project_directory (Path): The study's folder.

        Returns:
            str | None: The repository's name, or None when there is no origin remote.

        Raises:
            GitHubError: The folder is not a git repository, or origin points somewhere other than the owner's GitHub account.
        """
        outcome = await self.run_git(
            project_directory, ['remote', 'get-url', 'origin']
        )
        if outcome.exit_status != 0:
            if 'not a git repository' in outcome.output:
                raise GitHubError(
                    f'{project_directory} is not a git repository'
                )
            return None
        url = outcome.output.strip()
        match = _REMOTE_PATTERN.search(url)
        if match is None or match.group('owner').lower() != self.owner.lower():
            raise GitHubError(
                f'origin is {url}, which is not a repository of {self.owner} on GitHub'
            )
        return match.group('name')

    async def create_repository(
        self,
        name: str,
        description: str,
        project_directory: Path,
    ) -> str:
        """Creates a private repository and makes it the study's origin remote, without pushing.

        Args:
            name (str): The repository's name.
            description (str): Its one-line description.
            project_directory (Path): The study's folder, which becomes the repository's source.

        Returns:
            str: The repository's web address.

        Raises:
            GitHubError: The name is invalid, or gh refused.
        """
        self.check_name(name)
        outcome = await self.run_gh(
            [
                'repo',
                'create',
                f'{self.owner}/{name}',
                '--private',
                '--description',
                description,
                '--source',
                str(project_directory),
                '--remote',
                'origin',
            ],
            project_directory,
        )
        self._raise_on_failure(outcome, 'gh repo create')
        return self.repository_url(name)

    async def push_commit(
        self,
        project_directory: Path,
        commit: str,
        branch: str,
    ) -> str:
        """Pushes exactly one commit, with its history, as a branch on origin.

        Args:
            project_directory (Path): The study's folder.
            commit (str): The commit to push.
            branch (str): The branch on origin that should point to it.

        Returns:
            str: git's report.

        Raises:
            GitHubError: git refused.
        """
        outcome = await self.run_git(
            project_directory,
            [
                'push',
                'origin',
                f'{commit}:refs/heads/{branch}',
            ],
        )
        self._raise_on_failure(outcome, 'git push')
        await self.run_git(project_directory, ['fetch', 'origin'])
        await self.run_git(
            project_directory,
            [
                'branch',
                f'--set-upstream-to=origin/{branch}',
                branch,
            ],
        )
        return outcome.output.strip()

    async def make_public(self, name: str) -> None:
        """Makes one of the owner's repositories public.

        Args:
            name (str): The repository's name.

        Raises:
            GitHubError: gh refused.
        """
        self.check_name(name)
        outcome = await self.run_gh(
            [
                'api',
                '-X',
                'PATCH',
                f'repos/{self.owner}/{name}',
                '-f',
                'visibility=public',
            ]
        )
        self._raise_on_failure(outcome, 'making the repository public')

    async def visibility(self, name: str) -> str:
        """Reads whether a repository is public or private.

        Args:
            name (str): The repository's name.

        Returns:
            str: "public" or "private".

        Raises:
            GitHubError: gh refused.
        """
        self.check_name(name)
        outcome = await self.run_gh(
            [
                'api',
                f'repos/{self.owner}/{name}',
                '--jq',
                '.visibility',
            ]
        )
        self._raise_on_failure(outcome, 'reading the repository')
        return outcome.output.strip()

    async def enable_pages(self, name: str) -> str:
        """Turns on GitHub Pages built by a workflow, and sets the repository's homepage to the Pages address.

        Args:
            name (str): The repository's name.

        Returns:
            str: The Pages address.

        Raises:
            GitHubError: gh refused for a reason other than Pages being on already.
        """
        self.check_name(name)
        outcome = await self.run_gh(
            [
                'api',
                '-X',
                'POST',
                f'repos/{self.owner}/{name}/pages',
                '-f',
                'build_type=workflow',
            ]
        )
        if outcome.exit_status != 0 and 'already' not in outcome.output:
            self._raise_on_failure(outcome, 'turning on Pages')
        address = self.pages_url(name)
        homepage = await self.run_gh(
            [
                'repo',
                'edit',
                f'{self.owner}/{name}',
                '--homepage',
                address,
            ]
        )
        self._raise_on_failure(homepage, 'setting the homepage')
        return address

    async def run_git(
        self, project_directory: Path, arguments: list[str]
    ) -> CommandOutcome:
        """Runs git in a study's folder.

        Args:
            project_directory (Path): The study's folder.
            arguments (list[str]): git's arguments.

        Returns:
            CommandOutcome: How it ended.
        """
        return await self._run(
            [
                'git',
                '-C',
                str(project_directory),
                *arguments,
            ],
            None,
        )

    async def run_gh(
        self,
        arguments: list[str],
        directory: Path | None = None,
    ) -> CommandOutcome:
        """Runs gh.

        Args:
            arguments (list[str]): gh's arguments.
            directory (Path | None): The folder to run it in, or None for the gateway's.

        Returns:
            CommandOutcome: How it ended.
        """
        return await self._run([self._gh_command, *arguments], directory)

    async def _run(
        self, command: list[str], directory: Path | None
    ) -> CommandOutcome:
        """Runs one program and collects its output.

        Args:
            command (list[str]): The program and its arguments.
            directory (Path | None): The folder to run it in, or None.

        Returns:
            CommandOutcome: How it ended; exit status 127 when the program is missing and 124 when it ran too long.
        """
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=directory,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
        except FileNotFoundError as error:
            return CommandOutcome(127, str(error))
        try:
            output, _ = await asyncio.wait_for(
                process.communicate(), timeout=_TIMEOUT_SECONDS
            )
        except TimeoutError:
            process.kill()
            await process.wait()
            return CommandOutcome(124, f'{command[0]} ran too long')
        return CommandOutcome(
            process.returncode or 0,
            output.decode('utf-8', errors='replace'),
        )

    def _raise_on_failure(self, outcome: CommandOutcome, action: str) -> None:
        """Turns a failed command into an error.

        Args:
            outcome (CommandOutcome): How the command ended.
            action (str): What was being done, for the message.

        Raises:
            GitHubError: The command failed.
        """
        if outcome.exit_status != 0:
            raise GitHubError(
                f'{action} failed (exit status {outcome.exit_status}): {outcome.output.strip()[-2000:]}'
            )
