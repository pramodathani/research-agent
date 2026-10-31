"""The user's own website: one folder per published study, and a home page listing them all.

The web server, Caddy in docker-compose.yml, serves website/public/ at the website's domain. Only publish_site writes there, after the user approves it, and every study gets the address https://<domain>/papers/<study>/. A new version is copied beside the old one and then swapped in with a rename, so a visitor never sees half a site.

  website/
    public/index.html  public/style.css   the home page
    public/papers/<study>/   each study's site
    staging/   copies being prepared
    papers.json   each study's title, summary, repository and dates

Typical usage example:

  website = PublishedWebsite(layout.website_directory, configuration.website)
  staged = website.stage('momentum-india', site_folder)
  address = website.install('momentum-india', staged, repository_url, 'momentum')
"""

import datetime
import html
import html.parser
import importlib.resources
import json
import re
import shutil
import string
from pathlib import Path

from research_agent.configuration import agent_configuration

_INDIA = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
_STUDY_NAME = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')
_REPOSITORY_PREFIX = 'Research-Paper-'
REGISTER_FILE_NAME = 'papers.json'


class WebsiteError(ValueError):
    """A study's site cannot be installed on the website."""


class _PageSummaryReader(html.parser.HTMLParser):
    """Reads a page's title and its description meta tag.

    Attributes:
        title: The text of the page's <title>, or an empty string.
        description: The content of <meta name="description">, or an empty string.
    """

    def __init__(self):
        """Creates the reader."""
        super().__init__()
        self.title = ''
        self.description = ''
        self._in_title = False

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        """Notes the start of the title, and reads a description meta tag.

        Args:
            tag (str): The tag's name.
            attrs (list[tuple[str, str | None]]): The tag's attributes.
        """
        if tag == 'title':
            self._in_title = True
            return
        if tag != 'meta':
            return
        attributes = dict(attrs)
        if (attributes.get('name') or '').lower() == 'description':
            self.description = (attributes.get('content') or '').strip()

    def handle_endtag(self, tag: str) -> None:
        """Notes the end of the title.

        Args:
            tag (str): The tag's name.
        """
        if tag == 'title':
            self._in_title = False

    def handle_data(self, data: str) -> None:
        """Collects the title's text.

        Args:
            data (str): Text inside the current tag.
        """
        if self._in_title:
            self.title += data


class PublishedWebsite:
    """The published website's folders, its register of studies and its home page.

    Attributes:
        public_directory: The folder the web server serves.
        papers_directory: The folder holding one folder per study.
    """

    def __init__(
        self,
        directory: Path,
        website_configuration: agent_configuration.WebsiteConfiguration,
    ):
        """Describes the website without touching the disk.

        Args:
            directory (Path): The website folder, workspace/website.
            website_configuration (agent_configuration.WebsiteConfiguration): The domain, title and author.
        """
        self._directory = directory
        self._configuration = website_configuration
        self.public_directory = directory / 'public'
        self.papers_directory = self.public_directory / 'papers'
        self._staging_directory = directory / 'staging'
        self._register_file = directory / REGISTER_FILE_NAME

    @property
    def address(self) -> str:
        """The home page's address, such as https://tradingmachine.co.in/."""
        return self._configuration.address

    def study_name(self, repository_name: str) -> str:
        """The name a study is published under, made from its repository's name.

        Args:
            repository_name (str): Such as "Research-Paper-Betting-Against-Beta-India".

        Returns:
            str: Such as "betting-against-beta-india".

        Raises:
            WebsiteError: The name has characters other than letters, digits and single hyphens.
        """
        name = repository_name
        name = name.removeprefix(_REPOSITORY_PREFIX)
        name = name.lower()
        if not _STUDY_NAME.match(name):
            raise WebsiteError(
                f'Cannot make a web address from the repository name {repository_name!r}; it should be letters, digits and single hyphens.'
            )
        return name

    def paper_address(self, study_name: str) -> str:
        """The address a study is published at.

        Args:
            study_name (str): The study's name on the website.

        Returns:
            str: Such as https://tradingmachine.co.in/papers/momentum-india/.
        """
        return f'{self.address}papers/{study_name}/'

    def paper_entry(self, study_name: str) -> dict[str, str] | None:
        """What the register holds about one published study.

        Args:
            study_name (str): The study's name on the website.

        Returns:
            dict[str, str] | None: Its name, title, description, repository, research_analyst, first_published and last_published, or None when it has not been published.
        """
        for entry in self._read_register():
            if entry['name'] == study_name:
                return entry
        return None

    def published_address(self, research_analyst_name: str) -> str | None:
        """The address of the study a Research Analyst published, for the Projects page.

        Args:
            research_analyst_name (str): The Research Analyst.

        Returns:
            str | None: The study's address, or None when the Research Analyst has published nothing.
        """
        for entry in self._read_register():
            if entry.get('research_analyst') == research_analyst_name:
                return self.paper_address(entry['name'])
        return None

    def paper_count(self) -> int:
        """How many studies are published.

        Returns:
            int: The number of studies on the home page.
        """
        return len(self._read_register())

    def page_summary(self, site_folder: Path) -> tuple[str, str]:
        """Reads the title and description from a site's index.html.

        Args:
            site_folder (Path): The folder holding index.html.

        Returns:
            tuple[str, str]: A tuple (title, description), where title is the page's <title> text and description is its description meta tag, either of which may be empty.
        """
        reader = _PageSummaryReader()
        reader.feed(
            (site_folder / 'index.html').read_text(
                encoding='utf-8', errors='replace'
            )
        )
        title = ' '.join(reader.title.split())
        return title, reader.description

    def stage(self, study_name: str, site_folder: Path) -> Path:
        """Copies a study's site into the staging folder, copying links as links so that they can be checked and refused.

        Args:
            study_name (str): The study's name on the website.
            site_folder (Path): The study's site folder, holding index.html.

        Returns:
            Path: The staged copy, to check and then pass to install.

        Raises:
            WebsiteError: The study's name is not a valid address, or the folder has no index.html.
        """
        if not _STUDY_NAME.match(study_name):
            raise WebsiteError(f'Not a valid study name: {study_name!r}')
        if not (site_folder / 'index.html').is_file():
            raise WebsiteError(f'{site_folder} has no index.html')
        self._staging_directory.mkdir(parents=True, exist_ok=True)
        staged = self._staging_directory / f'{study_name}.incoming'
        self.discard(staged)
        shutil.copytree(site_folder, staged, symlinks=True)
        return staged

    def discard(self, staged: Path) -> None:
        """Removes a staged copy that will not be published.

        Args:
            staged (Path): The staged copy, which may not exist.
        """
        if staged.exists():
            shutil.rmtree(staged)

    def install(
        self,
        study_name: str,
        staged: Path,
        repository_url: str,
        research_analyst_name: str,
    ) -> str:
        """Puts a checked, staged copy on the website in place of any earlier version, and rebuilds the home page.

        Args:
            study_name (str): The study's name on the website.
            staged (Path): The copy made by stage and checked by the caller.
            repository_url (str): The study's GitHub repository, listed on the home page.
            research_analyst_name (str): The Research Analyst whose project the study is, so the Projects page can link to it.

        Returns:
            str: The study's address on the website.

        Raises:
            WebsiteError: The study's name is not a valid address.
        """
        if not _STUDY_NAME.match(study_name):
            raise WebsiteError(f'Not a valid study name: {study_name!r}')
        self.papers_directory.mkdir(parents=True, exist_ok=True)
        outgoing = self._staging_directory / f'{study_name}.outgoing'
        self.discard(outgoing)
        destination = self.papers_directory / study_name
        if destination.exists():
            destination.rename(outgoing)
        staged.rename(destination)
        self.discard(outgoing)
        title, description = self.page_summary(destination)
        self._record(
            study_name,
            title,
            description,
            repository_url,
            research_analyst_name,
        )
        self.write_home_page()
        return self.paper_address(study_name)

    def write_home_page(self) -> None:
        """Writes the home page and its stylesheet from the register."""
        self.public_directory.mkdir(parents=True, exist_ok=True)
        templates = (
            importlib.resources.files('research_agent.publishing')
            / 'website_templates'
        )
        page = string.Template(
            (templates / 'home.html').read_text(encoding='utf-8')
        )
        stylesheet = (templates / 'style.css').read_text(encoding='utf-8')
        entries = self._read_register()
        entries.sort(key=lambda entry: entry['first_published'], reverse=True)
        description = 'Reproductions of published finance research on Indian markets, each with its code, data and an interactive companion page.'
        text = page.substitute(
            title=html.escape(self._configuration.title),
            author=html.escape(self._configuration.author),
            description=html.escape(description),
            papers=self._paper_list(entries),
            profile_links=self._profile_links(),
            updated=self._day(self._now().isoformat()),
        )
        self._write_file(self.public_directory / 'style.css', stylesheet)
        self._write_file(self.public_directory / 'index.html', text)

    def _profile_links(self) -> str:
        """Builds the row of links to the author's profiles.

        Returns:
            str: The links' HTML, or an empty string when there are none.
        """
        links = self._configuration.profile_links
        if not links:
            return ''
        items = []
        for link in links:
            name = html.escape(link.name)
            address = html.escape(link.address)
            items.append(
                f'<li><a class="chip" href="{address}" rel="me noopener">{name}</a></li>'
            )
        label = html.escape(f"{self._configuration.author}'s profiles")
        return (
            f'<ul class="profile-links" aria-label="{label}">\n'
            + '\n'.join(items)
            + '\n</ul>'
        )

    def _paper_list(self, entries: list[dict[str, str]]) -> str:
        """Builds the home page's list of studies.

        Args:
            entries (list[dict[str, str]]): The register's entries, newest first.

        Returns:
            str: The list's HTML.
        """
        if not entries:
            return '<p class="empty-state">No study has been published yet.</p>'
        items = []
        for entry in entries:
            title = html.escape(entry['title'] or entry['name'])
            address = html.escape(f'papers/{entry["name"]}/')
            first = self._day(entry['first_published'])
            last = self._day(entry['last_published'])
            dates = f'Published {first}'
            if last != first:
                dates = f'{dates} · Updated {last}'
            repository = html.escape(entry['repository'])
            item = [
                '<li class="paper-card">',
                f'<h3 class="paper-title">{title}</h3>',
            ]
            if entry['description']:
                item.append(
                    f'<p class="paper-summary">{html.escape(entry["description"])}</p>'
                )
            item.append(f'<p class="paper-dates">{dates}</p>')
            item.append('<div class="paper-actions">')
            item.append(
                f'<a class="button button-filled" href="{address}">Read the paper</a>'
            )
            item.append(
                f'<a class="button button-text" href="{repository}">Code and data sources</a>'
            )
            item.append('</div>')
            item.append('</li>')
            items.append('\n'.join(item))
        return '<ul class="paper-list">\n' + '\n'.join(items) + '\n</ul>'

    def _record(
        self,
        study_name: str,
        title: str,
        description: str,
        repository_url: str,
        research_analyst_name: str,
    ) -> None:
        """Adds or updates a study in the register.

        Args:
            study_name (str): The study's name on the website.
            title (str): Its page's title.
            description (str): Its page's description.
            repository_url (str): Its GitHub repository.
            research_analyst_name (str): The Research Analyst whose project it is.
        """
        now = self._now().isoformat(timespec='seconds')
        entries = self._read_register()
        found = None
        for entry in entries:
            if entry['name'] == study_name:
                found = entry
        if found is None:
            found = {
                'name': study_name,
                'first_published': now,
            }
            entries.append(found)
        found['title'] = title
        found['description'] = description
        found['repository'] = repository_url
        found['research_analyst'] = research_analyst_name
        found['last_published'] = now
        self._directory.mkdir(parents=True, exist_ok=True)
        self._write_file(
            self._register_file, json.dumps(entries, indent=2) + '\n'
        )

    def _read_register(self) -> list[dict[str, str]]:
        """Reads the register of published studies.

        Returns:
            list[dict[str, str]]: One entry per study, empty when nothing has been published.
        """
        if not self._register_file.is_file():
            return []
        return json.loads(self._register_file.read_text(encoding='utf-8'))

    def _write_file(self, path: Path, text: str) -> None:
        """Writes a file whole, so a reader never sees half of it.

        Args:
            path (Path): The file.
            text (str): Its new text.
        """
        temporary = path.with_name(path.name + '.new')
        temporary.write_text(text, encoding='utf-8')
        temporary.replace(path)

    def _day(self, timestamp: str) -> str:
        """Formats a register timestamp as a day.

        Args:
            timestamp (str): An ISO 8601 timestamp.

        Returns:
            str: Such as "31 October 2026".
        """
        moment = datetime.datetime.fromisoformat(timestamp)
        return f'{moment.day} {moment:%B %Y}'

    def _now(self) -> datetime.datetime:
        """The time now in India.

        Returns:
            datetime.datetime: The current time.
        """
        return datetime.datetime.now(_INDIA)
