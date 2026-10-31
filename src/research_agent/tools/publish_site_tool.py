"""The publish_site tool: copies the study's companion site onto the user's own website, after its Publish gate and the user's approval.

The study is published at https://<domain>/papers/<study>/, where <study> comes from its repository's name, so every later version of the same study lands at the same address. The repository must already be public, because the page's "data and code availability" section links to it. Every file is checked before the card and again before copying: no links to elsewhere, no credential files and no secrets in text files.

Typical usage example:

  tool = PublishSiteTool(website, client, scanner, requirement, project_directory, 'momentum')
"""

from pathlib import Path

import pydantic

from research_agent.publishing import github_client as github_client_module
from research_agent.publishing import published_website as website_module
from research_agent.publishing import secret_scanner as secret_scanner_module
from research_agent.publishing import stage_requirement as requirement_module
from research_agent.tools import tool

MAXIMUM_SITE_BYTES = 100 * 1024 * 1024
MAXIMUM_SITE_FILES = 5000
_TEXT_SUFFIXES = frozenset(
    {
        '.html',
        '.htm',
        '.js',
        '.mjs',
        '.css',
        '.json',
        '.csv',
        '.txt',
        '.md',
        '.svg',
        '.xml',
        '.bib',
        '.cff',
        '.yml',
        '.yaml',
    }
)


class PublishSiteArguments(pydantic.BaseModel):
    """The arguments of publish_site.

    Attributes:
        site_folder: The absolute path of the folder holding the site's index.html, inside your project, such as <project>/src/<package>/site.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    site_folder: str = pydantic.Field(min_length=1)


class _CheckedSite:
    """A site folder that passed every check.

    Attributes:
        folder: The site folder.
        repository: The study's repository name.
        study_name: The study's name on the website.
        file_count: How many files the site has.
        total_bytes: Their total size.
        title: The page's title.
    """

    def __init__(
        self,
        folder: Path,
        repository: str,
        study_name: str,
        file_count: int,
        total_bytes: int,
        title: str,
    ):
        """Holds the checked site.

        Args:
            folder (Path): The site folder.
            repository (str): The study's repository name.
            study_name (str): The study's name on the website.
            file_count (int): How many files the site has.
            total_bytes (int): Their total size.
            title (str): The page's title.
        """
        self.folder = folder
        self.repository = repository
        self.study_name = study_name
        self.file_count = file_count
        self.total_bytes = total_bytes
        self.title = title


class PublishSiteTool(tool.Tool):
    """Publishes the study's companion site on the user's website."""

    name = 'publish_site'
    description = "Publishes your study's companion site on the user's own website, at https://<domain>/papers/<study>/, where <study> comes from the repository's name, and lists it on the website's home page. Give the folder holding index.html, which needs a <title> and a <meta name=\"description\"> for the home page. Only after the user has passed your Publish gate and the repository is public; the user approves every call. Publishing again replaces the earlier version at the same address, so use it after each monthly upkeep too."
    arguments_model = PublishSiteArguments

    def __init__(
        self,
        website: website_module.PublishedWebsite,
        client: github_client_module.GitHubClient,
        scanner: secret_scanner_module.SecretScanner,
        requirement: requirement_module.StageRequirement,
        project_directory: Path,
        research_analyst_name: str,
    ):
        """Creates the tool.

        Args:
            website (website_module.PublishedWebsite): The user's website.
            client (github_client_module.GitHubClient): Runs gh with the user's login, to find the repository and set its homepage.
            scanner (secret_scanner_module.SecretScanner): Looks for secrets in the site's files.
            requirement (requirement_module.StageRequirement): Holds the call until the Publish gate is passed.
            project_directory (Path): The Research Analyst's project folder.
            research_analyst_name (str): The Research Analyst.
        """
        self._website = website
        self._client = client
        self._scanner = scanner
        self._requirement = requirement
        self._project_directory = project_directory.resolve()
        self._research_analyst_name = research_analyst_name

    async def approval_details(self, arguments: PublishSiteArguments) -> str:
        """Says what will be published where, or refuses.

        Args:
            arguments (PublishSiteArguments): The site folder.

        Returns:
            str: The details for the card.

        Raises:
            tool.ApprovalRefusedError: The gate is not passed, the repository is not public, or the site fails a check.
        """
        site = await self._checked(arguments)
        address = self._website.paper_address(site.study_name)
        size = self._size_words(site.total_bytes)
        lines = [
            f'Publish "{site.title}" on the website: {site.file_count} files ({size}) from `{site.folder}` to {address}.',
        ]
        earlier = self._website.paper_entry(site.study_name)
        if earlier is None:
            lines.append(
                f'This is its first version, and it is added to the home page at {self._website.address}.'
            )
        else:
            lines.append(
                f'It replaces the version published at {earlier["last_published"]}.'
            )
        lines.append(
            f'The repository {self._client.repository_url(site.repository)} gets this address as its homepage. Anyone on the internet can read the page.'
        )
        return '\n'.join(lines)

    async def run(self, arguments: PublishSiteArguments) -> tool.ToolResult:
        """Checks again, copies the site, checks the copy, puts it on the website and sets the repository's homepage.

        Args:
            arguments (PublishSiteArguments): The site folder.

        Returns:
            tool.ToolResult: The page's address, or why it was not published.
        """
        staged = None
        try:
            site = await self._checked(arguments)
            staged = self._website.stage(site.study_name, site.folder)
            self._check_files(staged)
            address = self._website.install(
                site.study_name,
                staged,
                self._client.repository_url(site.repository),
                self._research_analyst_name,
            )
        except tool.ApprovalRefusedError as error:
            self._discard(staged)
            return tool.ToolResult.error(str(error))
        except (OSError, website_module.WebsiteError) as error:
            self._discard(staged)
            return tool.ToolResult.error(f'Publishing failed: {error}')
        homepage = 'The repository now links to it as its homepage.'
        try:
            await self._client.set_homepage(site.repository, address)
        except github_client_module.GitHubError as error:
            homepage = f'Setting the repository homepage failed ({error}); the page is published anyway.'
        return tool.ToolResult.success(
            f'Published at {address}, and listed on {self._website.address}. {homepage} The web server reads the files straight from disk, so the page is live now. Check it with screenshot_page or web_fetch on that address.'
        )

    async def _checked(self, arguments: PublishSiteArguments) -> _CheckedSite:
        """Checks the gate, the repository and every file of the site.

        Args:
            arguments (PublishSiteArguments): The site folder.

        Returns:
            _CheckedSite: The site, ready to publish.

        Raises:
            tool.ApprovalRefusedError: The site cannot be published.
        """
        self._requirement.require_past(
            self._research_analyst_name, 'publish', 'publish the site'
        )
        folder = Path(arguments.site_folder).expanduser().resolve()
        if not folder.is_relative_to(self._project_directory):
            raise tool.ApprovalRefusedError(
                f'{arguments.site_folder} is not inside your project folder {self._project_directory}'
            )
        if not (folder / 'index.html').is_file():
            raise tool.ApprovalRefusedError(f'{folder} has no index.html')
        title, description = self._website.page_summary(folder)
        if not title:
            raise tool.ApprovalRefusedError(
                'index.html has no <title>; the home page lists the study by it.'
            )
        del description
        file_count, total_bytes = self._check_files(folder)
        repository = await self._public_repository()
        try:
            study_name = self._website.study_name(repository)
        except website_module.WebsiteError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        return _CheckedSite(
            folder, repository, study_name, file_count, total_bytes, title
        )

    def _check_files(self, folder: Path) -> tuple[int, int]:
        """Checks every file in the site for links, credential files, secrets and size.

        Args:
            folder (Path): The site folder.

        Returns:
            tuple[int, int]: A tuple (file_count, total_bytes) for the whole site.

        Raises:
            tool.ApprovalRefusedError: A check failed; the message lists what was found.
        """
        problems = []
        relative_paths = []
        total_bytes = 0
        for path in sorted(folder.rglob('*')):
            relative = path.relative_to(folder).as_posix()
            if path.is_symlink():
                problems.append(
                    f'{relative} is a link; publish real files only.'
                )
                continue
            if not path.is_file():
                continue
            relative_paths.append(relative)
            total_bytes += path.stat().st_size
            if path.suffix.lower() in _TEXT_SUFFIXES:
                text = path.read_text(encoding='utf-8', errors='replace')
                problems.extend(self._scanner.scan_text(text, relative))
        problems.extend(self._scanner.scan_file_names(relative_paths))
        if len(relative_paths) > MAXIMUM_SITE_FILES:
            problems.append(
                f'The site has {len(relative_paths)} files; the most allowed is {MAXIMUM_SITE_FILES}.'
            )
        if total_bytes > MAXIMUM_SITE_BYTES:
            problems.append(
                f'The site is {self._size_words(total_bytes)}; the most allowed is {self._size_words(MAXIMUM_SITE_BYTES)}. Keep the snapshot small, as the companion-site skill says.'
            )
        if problems:
            raise tool.ApprovalRefusedError(
                'The site cannot be published: ' + '; '.join(problems)
            )
        return len(relative_paths), total_bytes

    async def _public_repository(self) -> str:
        """Finds the study's repository and checks that it is public.

        Returns:
            str: The repository's name.

        Raises:
            tool.ApprovalRefusedError: There is no repository, it is private, or gh failed.
        """
        try:
            repository = await self._client.origin_repository(
                self._project_directory
            )
            if repository is None:
                raise tool.ApprovalRefusedError(
                    'Your study has no GitHub repository yet; create it with github_create_repository first.'
                )
            if await self._client.visibility(repository) != 'public':
                raise tool.ApprovalRefusedError(
                    "The page links to the study's code, so make the repository public with github_make_public first."
                )
        except github_client_module.GitHubError as error:
            raise tool.ApprovalRefusedError(str(error)) from error
        return repository

    def _discard(self, staged: Path | None) -> None:
        """Removes a staged copy after a failed publish.

        Args:
            staged (Path | None): The staged copy, or None when nothing was staged.
        """
        if staged is not None:
            self._website.discard(staged)

    def _size_words(self, byte_count: int) -> str:
        """Writes a size for a person to read.

        Args:
            byte_count (int): A size in bytes.

        Returns:
            str: Such as "812 KB" or "3.4 MB".
        """
        if byte_count < 1024 * 1024:
            return f'{max(1, round(byte_count / 1024))} KB'
        return f'{byte_count / (1024 * 1024):.1f} MB'
