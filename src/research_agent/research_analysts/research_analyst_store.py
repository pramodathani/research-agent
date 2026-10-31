"""Keeps each Research Analyst's record in its own folder, and creates new Research Analysts.

  workspace/research_analysts/<name>/
    research_analyst.toml   the project, source, models, schedule and whether the Research Analyst is retired
    Persona.md     the project as instructions, written when the Research Analyst is created

Records are TOML so the user can read and edit them by hand. Python's standard library reads TOML but cannot write it, and the records hold only plain values, so the store writes them itself.

Typical usage example:

  store = ResearchAnalystStore(layout, configuration.research_analysts)
  record = store.create(NewResearchAnalyst(name='momentum', project='Jegadeesh and Titman (1993) on NSE shares'))
  for record in store.active():
      ...
"""

import dataclasses
import datetime
import json
import re
import tomllib
import zoneinfo

import pydantic

from research_agent.configuration import agent_configuration
from research_agent.research_analysts import project_stages
from research_agent.workspace import workspace_layout

_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')
_FIRST_RESEARCH_ANALYST_PROJECT = 'None of its own. This is the general Research Analyst, for trying research-agent out, answering research questions, and planning new projects before each gets a Research Analyst of its own.'


class ResearchAnalystStoreError(ValueError):
    """A Research Analyst cannot be created or changed as asked."""


@dataclasses.dataclass(frozen=True)
class NewResearchAnalyst:
    """What the user gives when creating a Research Analyst.

    Attributes:
        name: The Research Analyst's name.
        project: What the Research Analyst will work on.
        source: The paper, link or title the project starts from, or an empty string.
        instructions: Anything else the Research Analyst should know or do, or an empty string.
        backend_order: The backends to use, most preferred first, or an empty list for the defaults.
    """

    name: str
    project: str
    source: str = ''
    instructions: str = ''
    backend_order: tuple[str, ...] = ()


class ResearchAnalystStore:
    """The Research Analysts' records in one workspace."""

    def __init__(
        self,
        layout: workspace_layout.WorkspaceLayout,
        defaults: agent_configuration.ResearchAnalystsConfiguration,
        backend_names: tuple[str, ...] = (),
    ):
        """Describes the store without touching the disk.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where the Research Analysts' folders are.
            defaults (agent_configuration.ResearchAnalystsConfiguration): The settings a new Research Analyst gets.
            backend_names (tuple[str, ...]): The backends defined in [backends], which a new Research Analyst's backend order may name; empty skips that check.
        """
        self._layout = layout
        self._defaults = defaults
        self._backend_names = backend_names

    def records(self) -> list[agent_configuration.ResearchAnalystConfiguration]:
        """Every Research Analyst's record, retired ones included, oldest first.

        Returns:
            list[agent_configuration.ResearchAnalystConfiguration]: The records, ordered by creation time and then by name.

        Raises:
            ResearchAnalystStoreError: A record cannot be read or does not match its folder.
        """
        directory = self._layout.research_analysts_directory
        if not directory.is_dir():
            return []
        records = []
        for folder in sorted(directory.iterdir()):
            record_file = self._layout.research_analyst_file(folder.name)
            if record_file.is_file():
                records.append(self._read(folder.name))
        records.sort(key=lambda record: (record.created_at, record.name))
        return records

    def active(self) -> list[agent_configuration.ResearchAnalystConfiguration]:
        """The records of the Research Analysts that are not retired, oldest first.

        Returns:
            list[agent_configuration.ResearchAnalystConfiguration]: The records.

        Raises:
            ResearchAnalystStoreError: A record cannot be read.
        """
        active = []
        for record in self.records():
            if not record.retired:
                active.append(record)
        return active

    def find(
        self, name: str
    ) -> agent_configuration.ResearchAnalystConfiguration | None:
        """One Research Analyst's record.

        Args:
            name (str): The Research Analyst's name.

        Returns:
            agent_configuration.ResearchAnalystConfiguration | None: The record, or None when there is no such Research Analyst.

        Raises:
            ResearchAnalystStoreError: The record cannot be read.
        """
        if not self._layout.research_analyst_file(name).is_file():
            return None
        return self._read(name)

    def create(
        self, request: NewResearchAnalyst
    ) -> agent_configuration.ResearchAnalystConfiguration:
        """Creates a Research Analyst's folder, record and Persona.md.

        A project Research Analyst starts in the first project stage; the first Research Analyst, general, has no project and no stage.

        Args:
            request (NewResearchAnalyst): The new Research Analyst.

        Returns:
            agent_configuration.ResearchAnalystConfiguration: The record written.

        Raises:
            ResearchAnalystStoreError: The name is invalid or taken, the project is empty, or a backend is unknown.
        """
        if not re.fullmatch(
            agent_configuration.RESEARCH_ANALYST_NAME_PATTERN, request.name
        ):
            raise ResearchAnalystStoreError(
                f'{request.name!r} is not a valid Research Analyst name; use lower-case letters, digits, hyphens and underscores, starting with a letter, at most 200 characters'
            )
        if self._layout.research_analyst_directory(request.name).exists():
            raise ResearchAnalystStoreError(
                f'A Research Analyst named {request.name!r} already exists'
            )
        if not request.project.strip():
            raise ResearchAnalystStoreError(
                'A new Research Analyst needs a project'
            )
        backend_order = list(request.backend_order) or list(
            self._defaults.backend_order
        )
        for backend_name in backend_order:
            if self._backend_names and backend_name not in self._backend_names:
                raise ResearchAnalystStoreError(
                    f'Unknown backend {backend_name!r}'
                )
        created_at = datetime.datetime.now(_INDIA).isoformat(timespec='seconds')
        stage = None
        if request.name != self._defaults.first_research_analyst:
            stage = project_stages.ProjectStages().first().name
        record = agent_configuration.ResearchAnalystConfiguration(
            name=request.name,
            project=request.project.strip(),
            source=request.source.strip(),
            created_at=created_at,
            backend_order=backend_order,
            heartbeat_minutes=self._defaults.heartbeat_minutes,
            rollover_time=self._defaults.rollover_time,
            stage=stage,
            stage_started_at=created_at if stage is not None else '',
        )
        self._layout.research_analyst_directory(request.name).mkdir(
            parents=True
        )
        self.save(record)
        self._layout.persona_file(request.name).write_text(
            self.persona_text(request), encoding='utf-8'
        )
        return record

    def ensure_first(
        self,
    ) -> agent_configuration.ResearchAnalystConfiguration | None:
        """Creates the first Research Analyst when the workspace has none.

        A Research Analyst folder made before records existed, such as general with only its Persona.md, gets a record and keeps its persona.

        Returns:
            agent_configuration.ResearchAnalystConfiguration | None: The record created, or None when a Research Analyst already existed.

        Raises:
            ResearchAnalystStoreError: A record cannot be read.
        """
        if self.records():
            return None
        name = self._defaults.first_research_analyst
        if not self._layout.research_analyst_directory(name).exists():
            return self.create(
                NewResearchAnalyst(
                    name=name, project=_FIRST_RESEARCH_ANALYST_PROJECT
                )
            )
        record = agent_configuration.ResearchAnalystConfiguration(
            name=name,
            project=_FIRST_RESEARCH_ANALYST_PROJECT,
            backend_order=list(self._defaults.backend_order),
            heartbeat_minutes=self._defaults.heartbeat_minutes,
            rollover_time=self._defaults.rollover_time,
        )
        self.save(record)
        return record

    def set_retired(
        self, name: str, retired: bool
    ) -> agent_configuration.ResearchAnalystConfiguration:
        """Retires a Research Analyst or brings it back.

        Args:
            name (str): The Research Analyst.
            retired (bool): True to retire, False to bring back.

        Returns:
            agent_configuration.ResearchAnalystConfiguration: The changed record.

        Raises:
            ResearchAnalystStoreError: There is no such Research Analyst.
        """
        record = self.find(name)
        if record is None:
            raise ResearchAnalystStoreError(
                f'No Research Analyst named {name!r}'
            )
        changed = record.model_copy(
            update={
                'retired': retired,
            }
        )
        self.save(changed)
        return changed

    def save(
        self, record: agent_configuration.ResearchAnalystConfiguration
    ) -> None:
        """Writes one record to its research_analyst.toml, replacing the old one in one step.

        Args:
            record (agent_configuration.ResearchAnalystConfiguration): The record.
        """
        target = self._layout.research_analyst_file(record.name)
        temporary = target.with_suffix('.toml.tmp')
        temporary.write_text(self.record_text(record), encoding='utf-8')
        temporary.replace(target)

    def record_text(
        self, record: agent_configuration.ResearchAnalystConfiguration
    ) -> str:
        """Writes a record as TOML.

        Args:
            record (agent_configuration.ResearchAnalystConfiguration): The record.

        Returns:
            str: The file's text: one key per line, in the model's field order, with unset optional values left out.
        """
        lines = []
        for key, value in record.model_dump().items():
            if value is None:
                continue
            lines.append(f'{key} = {self._toml_value(value)}')
        return '\n'.join(lines) + '\n'

    def persona_text(self, request: NewResearchAnalyst) -> str:
        """Writes the Persona.md of a new Research Analyst from what the user gave.

        Args:
            request (NewResearchAnalyst): The new Research Analyst.

        Returns:
            str: The persona.
        """
        source = request.source.strip() or 'none given yet'
        instructions = request.instructions.strip() or 'none'
        return '\n'.join(
            [
                "# Persona.md: this Research Analyst's project",
                '',
                f'- Project: {request.project.strip()}',
                f'- Source: {source}',
                '- What the user wants from it: the project recreated for Indian markets, end to end, as ResearchRules.md describes.',
                f'- Special instructions: {instructions}',
                "- What this Research Analyst must never do: start work that belongs to another Research Analyst's project.",
                '',
            ]
        )

    def _read(
        self, name: str
    ) -> agent_configuration.ResearchAnalystConfiguration:
        """Reads and checks one record.

        Args:
            name (str): The Research Analyst's folder name.

        Returns:
            agent_configuration.ResearchAnalystConfiguration: The record.

        Raises:
            ResearchAnalystStoreError: The file is not valid TOML, does not fit the record's shape, or names another Research Analyst.
        """
        record_file = self._layout.research_analyst_file(name)
        try:
            data = tomllib.loads(record_file.read_text(encoding='utf-8'))
            record = (
                agent_configuration.ResearchAnalystConfiguration.model_validate(
                    data
                )
            )
        except (tomllib.TOMLDecodeError, pydantic.ValidationError) as error:
            raise ResearchAnalystStoreError(
                f'{record_file} cannot be read: {error}'
            ) from error
        if record.name != name:
            raise ResearchAnalystStoreError(
                f'{record_file} names the Research Analyst {record.name!r}, not its folder {name!r}'
            )
        return record

    def _toml_value(self, value: object) -> str:
        """Writes one plain value as TOML.

        Args:
            value (object): A string, number, bool or list of strings.

        Returns:
            str: The value in TOML.

        Raises:
            TypeError: The value is of a kind records never hold.
        """
        if isinstance(value, bool):
            return 'true' if value else 'false'
        if isinstance(value, int):
            return str(value)
        if isinstance(value, str):
            return json.dumps(value, ensure_ascii=False)
        if isinstance(value, list):
            items = []
            for item in value:
                items.append(self._toml_value(item))
            return '[' + ', '.join(items) + ']'
        raise TypeError(f'Records hold no value like {value!r}')
