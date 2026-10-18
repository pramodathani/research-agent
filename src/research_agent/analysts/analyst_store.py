"""Keeps each analyst's record in its own folder, and creates new analysts.

  workspace/analysts/<name>/
    analyst.toml   the project, source, models, schedule and whether the analyst is retired
    Persona.md     the project as instructions, written when the analyst is created

Records are TOML so the user can read and edit them by hand. Python's standard library reads TOML but cannot write it, and the records hold only plain values, so the store writes them itself.

Typical usage example:

  store = AnalystStore(layout, configuration.analysts)
  record = store.create(NewAnalyst(name='momentum', project='Jegadeesh and Titman (1993) on NSE shares'))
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

from research_agent.analysts import project_stages
from research_agent.configuration import agent_configuration
from research_agent.workspace import workspace_layout

_INDIA = zoneinfo.ZoneInfo('Asia/Kolkata')
_FIRST_ANALYST_PROJECT = 'None of its own. This is the general analyst, for trying research-agent out, answering research questions, and planning new projects before each gets an analyst of its own.'


class AnalystStoreError(ValueError):
    """An analyst cannot be created or changed as asked."""


@dataclasses.dataclass(frozen=True)
class NewAnalyst:
    """What the user gives when creating an analyst.

    Attributes:
        name: The analyst's name.
        project: What the analyst will work on.
        source: The paper, link or title the project starts from, or an empty string.
        instructions: Anything else the analyst should know or do, or an empty string.
        backend_order: The backends to use, most preferred first, or an empty list for the defaults.
    """

    name: str
    project: str
    source: str = ''
    instructions: str = ''
    backend_order: tuple[str, ...] = ()


class AnalystStore:
    """The analysts' records in one workspace."""

    def __init__(
        self,
        layout: workspace_layout.WorkspaceLayout,
        defaults: agent_configuration.AnalystsConfiguration,
        backend_names: tuple[str, ...] = (),
    ):
        """Describes the store without touching the disk.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where the analysts' folders are.
            defaults (agent_configuration.AnalystsConfiguration): The settings a new analyst gets.
            backend_names (tuple[str, ...]): The backends defined in [backends], which a new analyst's backend order may name; empty skips that check.
        """
        self._layout = layout
        self._defaults = defaults
        self._backend_names = backend_names

    def records(self) -> list[agent_configuration.AnalystConfiguration]:
        """Every analyst's record, retired ones included, oldest first.

        Returns:
            list[agent_configuration.AnalystConfiguration]: The records, ordered by creation time and then by name.

        Raises:
            AnalystStoreError: A record cannot be read or does not match its folder.
        """
        directory = self._layout.analysts_directory
        if not directory.is_dir():
            return []
        records = []
        for folder in sorted(directory.iterdir()):
            record_file = self._layout.analyst_file(folder.name)
            if record_file.is_file():
                records.append(self._read(folder.name))
        records.sort(key=lambda record: (record.created_at, record.name))
        return records

    def active(self) -> list[agent_configuration.AnalystConfiguration]:
        """The records of the analysts that are not retired, oldest first.

        Returns:
            list[agent_configuration.AnalystConfiguration]: The records.

        Raises:
            AnalystStoreError: A record cannot be read.
        """
        active = []
        for record in self.records():
            if not record.retired:
                active.append(record)
        return active

    def find(
        self, name: str
    ) -> agent_configuration.AnalystConfiguration | None:
        """One analyst's record.

        Args:
            name (str): The analyst's name.

        Returns:
            agent_configuration.AnalystConfiguration | None: The record, or None when there is no such analyst.

        Raises:
            AnalystStoreError: The record cannot be read.
        """
        if not self._layout.analyst_file(name).is_file():
            return None
        return self._read(name)

    def create(
        self, request: NewAnalyst
    ) -> agent_configuration.AnalystConfiguration:
        """Creates an analyst's folder, record and Persona.md.

        A project analyst starts in the first project stage; the first analyst, general, has no project and no stage.

        Args:
            request (NewAnalyst): The new analyst.

        Returns:
            agent_configuration.AnalystConfiguration: The record written.

        Raises:
            AnalystStoreError: The name is invalid or taken, the project is empty, or a backend is unknown.
        """
        if not re.fullmatch(
            agent_configuration.ANALYST_NAME_PATTERN, request.name
        ):
            raise AnalystStoreError(
                f'{request.name!r} is not a valid analyst name; use lower-case letters, digits, hyphens and underscores, starting with a letter, at most 40 characters'
            )
        if self._layout.analyst_directory(request.name).exists():
            raise AnalystStoreError(
                f'An analyst named {request.name!r} already exists'
            )
        if not request.project.strip():
            raise AnalystStoreError('A new analyst needs a project')
        backend_order = list(request.backend_order) or list(
            self._defaults.backend_order
        )
        for backend_name in backend_order:
            if self._backend_names and backend_name not in self._backend_names:
                raise AnalystStoreError(f'Unknown backend {backend_name!r}')
        created_at = datetime.datetime.now(_INDIA).isoformat(timespec='seconds')
        stage = None
        if request.name != self._defaults.first_analyst:
            stage = project_stages.ProjectStages().first().name
        record = agent_configuration.AnalystConfiguration(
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
        self._layout.analyst_directory(request.name).mkdir(parents=True)
        self.save(record)
        self._layout.persona_file(request.name).write_text(
            self.persona_text(request), encoding='utf-8'
        )
        return record

    def ensure_first(self) -> agent_configuration.AnalystConfiguration | None:
        """Creates the first analyst when the workspace has none.

        An analyst folder made before records existed, such as general with only its Persona.md, gets a record and keeps its persona.

        Returns:
            agent_configuration.AnalystConfiguration | None: The record created, or None when an analyst already existed.

        Raises:
            AnalystStoreError: A record cannot be read.
        """
        if self.records():
            return None
        name = self._defaults.first_analyst
        if not self._layout.analyst_directory(name).exists():
            return self.create(
                NewAnalyst(name=name, project=_FIRST_ANALYST_PROJECT)
            )
        record = agent_configuration.AnalystConfiguration(
            name=name,
            project=_FIRST_ANALYST_PROJECT,
            backend_order=list(self._defaults.backend_order),
            heartbeat_minutes=self._defaults.heartbeat_minutes,
            rollover_time=self._defaults.rollover_time,
        )
        self.save(record)
        return record

    def set_retired(
        self, name: str, retired: bool
    ) -> agent_configuration.AnalystConfiguration:
        """Retires an analyst or brings it back.

        Args:
            name (str): The analyst.
            retired (bool): True to retire, False to bring back.

        Returns:
            agent_configuration.AnalystConfiguration: The changed record.

        Raises:
            AnalystStoreError: There is no such analyst.
        """
        record = self.find(name)
        if record is None:
            raise AnalystStoreError(f'No analyst named {name!r}')
        changed = record.model_copy(
            update={
                'retired': retired,
            }
        )
        self.save(changed)
        return changed

    def save(self, record: agent_configuration.AnalystConfiguration) -> None:
        """Writes one record to its analyst.toml, replacing the old one in one step.

        Args:
            record (agent_configuration.AnalystConfiguration): The record.
        """
        target = self._layout.analyst_file(record.name)
        temporary = target.with_suffix('.toml.tmp')
        temporary.write_text(self.record_text(record), encoding='utf-8')
        temporary.replace(target)

    def record_text(
        self, record: agent_configuration.AnalystConfiguration
    ) -> str:
        """Writes a record as TOML.

        Args:
            record (agent_configuration.AnalystConfiguration): The record.

        Returns:
            str: The file's text: one key per line, in the model's field order, with unset optional values left out.
        """
        lines = []
        for key, value in record.model_dump().items():
            if value is None:
                continue
            lines.append(f'{key} = {self._toml_value(value)}')
        return '\n'.join(lines) + '\n'

    def persona_text(self, request: NewAnalyst) -> str:
        """Writes the Persona.md of a new analyst from what the user gave.

        Args:
            request (NewAnalyst): The new analyst.

        Returns:
            str: The persona.
        """
        source = request.source.strip() or 'none given yet'
        instructions = request.instructions.strip() or 'none'
        return '\n'.join(
            [
                "# Persona.md: this analyst's project",
                '',
                f'- Project: {request.project.strip()}',
                f'- Source: {source}',
                '- What the user wants from it: the project recreated for Indian markets, end to end, as ResearchRules.md describes.',
                f'- Special instructions: {instructions}',
                "- What this analyst must never do: start work that belongs to another analyst's project.",
                '',
            ]
        )

    def _read(self, name: str) -> agent_configuration.AnalystConfiguration:
        """Reads and checks one record.

        Args:
            name (str): The analyst's folder name.

        Returns:
            agent_configuration.AnalystConfiguration: The record.

        Raises:
            AnalystStoreError: The file is not valid TOML, does not fit the record's shape, or names another analyst.
        """
        record_file = self._layout.analyst_file(name)
        try:
            data = tomllib.loads(record_file.read_text(encoding='utf-8'))
            record = agent_configuration.AnalystConfiguration.model_validate(
                data
            )
        except (tomllib.TOMLDecodeError, pydantic.ValidationError) as error:
            raise AnalystStoreError(
                f'{record_file} cannot be read: {error}'
            ) from error
        if record.name != name:
            raise AnalystStoreError(
                f'{record_file} names the analyst {record.name!r}, not its folder {name!r}'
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
