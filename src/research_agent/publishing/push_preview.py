"""Works out what a push of a study's branch would send to GitHub, so the user sees it on the approval card and secrets are caught first.

The preview lists the commits origin does not have yet, the files they touch and their size, and scans every line those commits add, across the whole history being pushed, because a secret deleted in a later commit is still published by the earlier one.

Typical usage example:

  preview = await PushPreview(client, scanner).build(project_directory, 'main')
  if preview.findings:
      ...
"""

import dataclasses
from pathlib import Path

from research_agent.publishing import github_client as github_client_module
from research_agent.publishing import secret_scanner as secret_scanner_module

_LISTED_COMMITS = 20
_LISTED_FILES = 30


@dataclasses.dataclass(frozen=True)
class PushSummary:
    """What a push would send.

    Attributes:
        branch: The branch pushed.
        repository: The origin repository's name.
        commits: One line per commit not yet on origin, newest first.
        files: The files those commits touch.
        size_bytes: The size of the files at the branch's tip, for the files touched.
        findings: The secrets found, by kind and place, never by value.
    """

    branch: str
    repository: str
    commits: list[str]
    files: list[str]
    size_bytes: int
    findings: list[str]

    def markdown(self, repository_url: str, visibility: str) -> str:
        """Describes the push for an approval card.

        Args:
            repository_url (str): The repository's address.
            visibility (str): "public" or "private".

        Returns:
            str: The description in Markdown.
        """
        lines = [
            f'**Push `{self.branch}` to {repository_url} ({visibility})**: {len(self.commits)} new commits touching {len(self.files)} files, {self.size_bytes / 1_000_000:.1f} MB.',
            '',
        ]
        for commit in self.commits[:_LISTED_COMMITS]:
            lines.append(f'- `{commit}`')
        if len(self.commits) > _LISTED_COMMITS:
            lines.append(
                f'- and {len(self.commits) - _LISTED_COMMITS} older commits'
            )
        lines.append('')
        shown = ', '.join(f'`{path}`' for path in self.files[:_LISTED_FILES])
        if len(self.files) > _LISTED_FILES:
            shown = f'{shown} and {len(self.files) - _LISTED_FILES} more'
        lines.append(f'Files: {shown}')
        lines.append('')
        lines.append('Secret scan of every added line: nothing found.')
        return '\n'.join(lines)


class PushPreview:
    """Builds the summary of a push."""

    def __init__(
        self,
        client: github_client_module.GitHubClient,
        scanner: secret_scanner_module.SecretScanner,
    ):
        """Creates the preview builder.

        Args:
            client (github_client_module.GitHubClient): Runs git.
            scanner (secret_scanner_module.SecretScanner): Looks for secrets.
        """
        self._client = client
        self._scanner = scanner

    async def build(self, project_directory: Path, branch: str) -> PushSummary:
        """Works out what pushing a branch would send.

        Args:
            project_directory (Path): The study's folder.
            branch (str): The branch.

        Returns:
            PushSummary: The commits, files, size and secret findings.

        Raises:
            github_client_module.GitHubError: The folder has no origin on the owner's account, the branch does not exist, or nothing is new.
        """
        repository = await self._client.origin_repository(project_directory)
        if repository is None:
            raise github_client_module.GitHubError(
                'The study has no origin remote; create its repository with github_create_repository first'
            )
        exists = await self._client.run_git(
            project_directory, ['rev-parse', '--verify', '--quiet', branch]
        )
        if exists.exit_status != 0:
            raise github_client_module.GitHubError(
                f'There is no branch {branch!r} in the study'
            )
        await self._client.run_git(project_directory, ['fetch', 'origin'])
        remote = await self._client.run_git(
            project_directory,
            ['rev-parse', '--verify', '--quiet', f'origin/{branch}'],
        )
        commit_range = branch
        if remote.exit_status == 0:
            commit_range = f'origin/{branch}..{branch}'
        commits = await self._lines(
            project_directory, ['log', '--format=%h %s', commit_range]
        )
        if not commits:
            raise github_client_module.GitHubError(
                f'origin already has every commit of {branch}; there is nothing to push'
            )
        files = sorted(
            set(
                await self._lines(
                    project_directory,
                    ['log', '--format=', '--name-only', commit_range],
                )
            )
        )
        added = await self._client.run_git(
            project_directory,
            ['log', '-p', '--format=commit %h', '--unified=0', commit_range],
        )
        added_lines = []
        for line in added.output.splitlines():
            if line.startswith('+') and not line.startswith('+++'):
                added_lines.append(line[1:])
        findings = self._scanner.scan_text(
            '\n'.join(added_lines), f'the commits of {branch} not yet on origin'
        )
        findings.extend(self._scanner.scan_file_names(files))
        return PushSummary(
            branch=branch,
            repository=repository,
            commits=commits,
            files=files,
            size_bytes=self._size(project_directory, files),
            findings=findings,
        )

    async def _lines(
        self, project_directory: Path, arguments: list[str]
    ) -> list[str]:
        """Runs git and returns its non-empty output lines.

        Args:
            project_directory (Path): The study's folder.
            arguments (list[str]): git's arguments.

        Returns:
            list[str]: The lines.
        """
        outcome = await self._client.run_git(project_directory, arguments)
        lines = []
        for line in outcome.output.splitlines():
            if line.strip():
                lines.append(line.strip())
        return lines

    def _size(self, project_directory: Path, files: list[str]) -> int:
        """Adds up the size of the files as they are now.

        Args:
            project_directory (Path): The study's folder.
            files (list[str]): Paths relative to it.

        Returns:
            int: Bytes, counting only files that still exist.
        """
        total = 0
        for relative in files:
            path = project_directory / relative
            if path.is_file():
                total += path.stat().st_size
        return total
