"""Where every file in the agent's workspace lives, and creating the missing ones from templates.

The workspace has a shared part that belongs to the user, and one folder per Research Analyst:

  workspace/
    shared/   Agents.md  User.md  ResearchRules.md
    shared/skills/installed/   the user's imported skills
    shared/knowledge/   the user's documents, searched with search_knowledge
    shared/agents/   the user's subagent definitions, starting with three starters
    shared/hooks/<event>/   the user's hook scripts
    shared/packages/<package>/   installed packages
    website/public/   the user's own website, written only by publish_site
    research_analysts/<research_analyst>/   Persona.md  Memory.md  notes/  sessions/  skills/  proposals/  requests/  scratch/  uploads/
    .checkpoints/<research_analyst>.git   snapshots of each Research Analyst's own files

Typical usage example:

  layout = WorkspaceLayout(Path('workspace'))
  layout.create_missing(['main'])
  text = layout.research_rules_file.read_text()
"""

import importlib.resources
import importlib.resources.abc
from collections.abc import Sequence
from pathlib import Path

SHARED_FILE_NAMES = (
    'Agents.md',
    'User.md',
    'ResearchRules.md',
)
RESEARCH_ANALYST_FILE_NAMES = (
    'Persona.md',
    'Memory.md',
)
USER_OWNED_FILE_NAMES = (
    'Agents.md',
    'User.md',
    'ResearchRules.md',
    'Persona.md',
)
TEMPLATE_STATUS_LINE = 'Status: template, not filled in yet.'


class WorkspaceLayout:
    """The paths of one workspace.

    Attributes:
        root: The workspace folder.
        shared_directory: The folder of the files every Research Analyst shares.
        agents_file: The operating manual every Research Analyst follows.
        user_file: What the agent knows about the user.
        research_rules_file: The house rules for data, costs, statistics and publishing.
    """

    def __init__(self, root: Path):
        """Describes a workspace without touching the disk.

        Args:
            root (Path): The workspace folder.
        """
        self.root = root
        self.shared_directory = root / 'shared'
        self.agents_file = self.shared_directory / 'Agents.md'
        self.user_file = self.shared_directory / 'User.md'
        self.research_rules_file = self.shared_directory / 'ResearchRules.md'

    def research_analyst_directory(self, research_analyst_name: str) -> Path:
        """The folder that belongs to one Research Analyst.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's folder.
        """
        return self.root / 'research_analysts' / research_analyst_name

    @property
    def research_analysts_directory(self) -> Path:
        """The folder holding one folder per Research Analyst."""
        return self.root / 'research_analysts'

    @property
    def gaps_file(self) -> Path:
        """The shared register of what tradingmachine lacks, which Research Analysts add to with record_gap."""
        return self.shared_directory / 'tradingmachine_gaps.md'

    @property
    def projects_directory(self) -> Path:
        """The folder holding one project folder per Research Analyst, where each study's own repository lives."""
        return self.root / 'projects'

    @property
    def website_directory(self) -> Path:
        """The user's own website: public/ is what the web server serves, and the rest is publish_site's bookkeeping."""
        return self.root / 'website'

    def project_directory(self, research_analyst_name: str) -> Path:
        """The Research Analyst's project folder: the study's code, tests, data and results.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The folder, workspace/projects/<name>.
        """
        return self.projects_directory / research_analyst_name

    def research_analyst_file(self, research_analyst_name: str) -> Path:
        """The Research Analyst's record: its project, source, models, schedule and whether it is retired.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's research_analyst.toml.
        """
        return (
            self.research_analyst_directory(research_analyst_name)
            / 'research_analyst.toml'
        )

    def persona_file(self, research_analyst_name: str) -> Path:
        """The Research Analyst's persona, which belongs to the user.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's Persona.md.
        """
        return (
            self.research_analyst_directory(research_analyst_name)
            / 'Persona.md'
        )

    def memory_file(self, research_analyst_name: str) -> Path:
        """The Research Analyst's lasting lessons, which the Research Analyst itself maintains.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's Memory.md.
        """
        return (
            self.research_analyst_directory(research_analyst_name) / 'Memory.md'
        )

    @property
    def agents_directory(self) -> Path:
        """The user's subagent definitions, one Markdown file each."""
        return self.shared_directory / 'agents'

    @property
    def hooks_directory(self) -> Path:
        """The user's hook scripts, one folder per event."""
        return self.shared_directory / 'hooks'

    @property
    def packages_directory(self) -> Path:
        """The installed packages, one folder each."""
        return self.shared_directory / 'packages'

    @property
    def knowledge_directory(self) -> Path:
        """The user's documents that every Research Analyst can search."""
        return self.shared_directory / 'knowledge'

    @property
    def knowledge_index_file(self) -> Path:
        """The SQLite full-text index of the knowledge folder."""
        return self.shared_directory / 'knowledge.db'

    @property
    def installed_skills_directory(self) -> Path:
        """The user's imported skills, shared by every Research Analyst and read-only to them."""
        return self.shared_directory / 'skills' / 'installed'

    def agent_skills_directory(self, research_analyst_name: str) -> Path:
        """The skills the Research Analyst wrote for itself.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's skills/agent folder.
        """
        return (
            self.research_analyst_directory(research_analyst_name)
            / 'skills'
            / 'agent'
        )

    def skill_usage_file(self, research_analyst_name: str) -> Path:
        """The record of each time the Research Analyst loaded a skill.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's skills/usage.jsonl.
        """
        return (
            self.research_analyst_directory(research_analyst_name)
            / 'skills'
            / 'usage.jsonl'
        )

    def skill_ledger_file(self, research_analyst_name: str) -> Path:
        """The record of every change to the Research Analyst's own skills.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's skills/ledger.jsonl.
        """
        return (
            self.research_analyst_directory(research_analyst_name)
            / 'skills'
            / 'ledger.jsonl'
        )

    def notes_directory(self, research_analyst_name: str) -> Path:
        """Where the Research Analyst records its daily improvement notes.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's notes folder.
        """
        return self.research_analyst_directory(research_analyst_name) / 'notes'

    @property
    def telegram_pairing_file(self) -> Path:
        """The Telegram chats allowed to command the Research Analysts, and the pairing codes waiting for approval."""
        return self.shared_directory / 'telegram_pairing.json'

    @property
    def phone_devices_file(self) -> Path:
        """The phones running the Android app that receive push notifications."""
        return self.shared_directory / 'phone_devices.json'

    def cron_directory(self, research_analyst_name: str) -> Path:
        """Where the Research Analyst's scheduled jobs and their run record are kept.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's cron folder.
        """
        return self.research_analyst_directory(research_analyst_name) / 'cron'

    def sessions_directory(self, research_analyst_name: str) -> Path:
        """Where the Research Analyst's session logs, session state and daily summaries are kept.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's sessions folder.
        """
        return (
            self.research_analyst_directory(research_analyst_name) / 'sessions'
        )

    def checkpoint_repository(self, research_analyst_name: str) -> Path:
        """The git directory holding snapshots of the Research Analyst's own files.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The repository, such as workspace/.checkpoints/main.git.
        """
        return self.root / '.checkpoints' / f'{research_analyst_name}.git'

    def proposals_directory(self, research_analyst_name: str) -> Path:
        """Where the Research Analyst's proposed changes to the user's files wait.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's proposals folder.
        """
        return (
            self.research_analyst_directory(research_analyst_name) / 'proposals'
        )

    def requests_directory(self, research_analyst_name: str) -> Path:
        """Where the Research Analyst's questions, plans and permission requests to the user are kept.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's requests folder.
        """
        return (
            self.research_analyst_directory(research_analyst_name) / 'requests'
        )

    def scratch_directory(self, research_analyst_name: str) -> Path:
        """The Research Analyst's working folder for temporary files.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's scratch folder.
        """
        return (
            self.research_analyst_directory(research_analyst_name) / 'scratch'
        )

    def uploads_directory(self, research_analyst_name: str) -> Path:
        """The Research Analyst's folder of files the user sent with messages.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            Path: The Research Analyst's uploads folder.
        """
        return (
            self.research_analyst_directory(research_analyst_name) / 'uploads'
        )

    def user_owned_file(
        self, research_analyst_name: str, file_name: str
    ) -> Path:
        """Finds one of the user's files by name.

        Args:
            research_analyst_name (str): The Research Analyst whose Persona.md is meant, for that file name.
            file_name (str): One of USER_OWNED_FILE_NAMES.

        Returns:
            Path: The file's path.

        Raises:
            ValueError: The name is not one of the user's files.
        """
        if file_name == 'Persona.md':
            return self.persona_file(research_analyst_name)
        if file_name in SHARED_FILE_NAMES:
            return self.shared_directory / file_name
        raise ValueError(f'Not one of the user files: {file_name!r}')

    def create_missing(
        self, research_analyst_names: Sequence[str]
    ) -> list[Path]:
        """Creates the folders, and writes each missing file from its template.

        Existing files are never overwritten. A Research Analyst with its own persona template under templates/personas gets that as its starter Persona.md; other Research Analysts get the general template. The starter subagents are written only when the agents folder does not exist yet, and the starter skills only when the installed skills folder does not, so one the user deleted stays deleted.

        Args:
            research_analyst_names (Sequence[str]): The Research Analysts to prepare.

        Returns:
            list[Path]: The files that were created.
        """
        created = []
        self.shared_directory.mkdir(parents=True, exist_ok=True)
        self.knowledge_directory.mkdir(parents=True, exist_ok=True)
        for file_name in SHARED_FILE_NAMES:
            target = self.shared_directory / file_name
            if self._write_template_if_missing(target, file_name):
                created.append(target)
        if not self.agents_directory.exists():
            created.extend(self._write_starter_agents())
        if not self.installed_skills_directory.exists():
            created.extend(self._write_starter_skills())
        for research_analyst_name in research_analyst_names:
            self.proposals_directory(research_analyst_name).mkdir(
                parents=True, exist_ok=True
            )
            self.scratch_directory(research_analyst_name).mkdir(
                parents=True, exist_ok=True
            )
            self.notes_directory(research_analyst_name).mkdir(
                parents=True, exist_ok=True
            )
            for file_name in RESEARCH_ANALYST_FILE_NAMES:
                target = (
                    self.research_analyst_directory(research_analyst_name)
                    / file_name
                )
                template_name = file_name
                if file_name == 'Persona.md' and self._has_persona_template(
                    research_analyst_name
                ):
                    template_name = f'personas/{research_analyst_name}.md'
                if self._write_template_if_missing(target, template_name):
                    created.append(target)
        return created

    def _has_persona_template(self, research_analyst_name: str) -> bool:
        """Says whether a starter Research Analyst has its own persona template.

        Args:
            research_analyst_name (str): The Research Analyst's name.

        Returns:
            bool: True when templates/personas holds a file named after the Research Analyst.
        """
        templates = (
            importlib.resources.files('research_agent.workspace') / 'templates'
        )
        return (
            templates / 'personas' / f'{research_analyst_name}.md'
        ).is_file()

    def _write_starter_agents(self) -> list[Path]:
        """Copies the starter subagent definitions into the new agents folder.

        Returns:
            list[Path]: The files written.
        """
        templates = (
            importlib.resources.files('research_agent.workspace')
            / 'templates'
            / 'agents'
        )
        self.agents_directory.mkdir(parents=True)
        written = []
        for template in sorted(templates.iterdir(), key=lambda item: item.name):
            if not template.name.endswith('.md'):
                continue
            target = self.agents_directory / template.name
            target.write_text(
                template.read_text(encoding='utf-8'), encoding='utf-8'
            )
            written.append(target)
        return written

    def _write_starter_skills(self) -> list[Path]:
        """Copies the starter skills, each a folder with its SKILL.md and any other files, into the new installed skills folder.

        Returns:
            list[Path]: The files written.
        """
        templates = (
            importlib.resources.files('research_agent.workspace')
            / 'templates'
            / 'skills'
        )
        self.installed_skills_directory.mkdir(parents=True)
        written = []
        for skill_folder in sorted(
            templates.iterdir(), key=lambda item: item.name
        ):
            if skill_folder.is_dir():
                written.extend(
                    self._copy_template_folder(
                        skill_folder,
                        self.installed_skills_directory / skill_folder.name,
                    )
                )
        return written

    def _copy_template_folder(
        self,
        source: importlib.resources.abc.Traversable,
        target: Path,
    ) -> list[Path]:
        """Copies one template folder and everything in it.

        Args:
            source (importlib.resources.abc.Traversable): The folder among the templates.
            target (Path): Where it goes.

        Returns:
            list[Path]: The files written.
        """
        target.mkdir(parents=True, exist_ok=True)
        written = []
        for item in sorted(source.iterdir(), key=lambda entry: entry.name):
            if item.name == '__pycache__':
                continue
            destination = target / item.name
            if item.is_dir():
                written.extend(self._copy_template_folder(item, destination))
            else:
                destination.write_bytes(item.read_bytes())
                written.append(destination)
        return written

    def template_text(self, template_name: str) -> str:
        """Reads one of the templates shipped with the package.

        Args:
            template_name (str): The template's file name, such as "Agents.md".

        Returns:
            str: The template's text.
        """
        templates = (
            importlib.resources.files('research_agent.workspace') / 'templates'
        )
        resource = templates
        for part in template_name.split('/'):
            resource = resource / part
        return resource.read_text(encoding='utf-8')

    def is_template(self, path: Path) -> bool:
        """Says whether a file is still an unfilled template.

        Args:
            path (Path): The file.

        Returns:
            bool: True when the file is missing or still holds the template's status line.
        """
        if not path.is_file():
            return True
        return TEMPLATE_STATUS_LINE in path.read_text(encoding='utf-8')

    def _write_template_if_missing(
        self, target: Path, template_name: str
    ) -> bool:
        """Writes a template to a path that does not exist yet.

        Args:
            target (Path): Where the file belongs.
            template_name (str): The template to copy.

        Returns:
            bool: True when the file was written.
        """
        if target.exists():
            return False
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.template_text(template_name), encoding='utf-8')
        return True
