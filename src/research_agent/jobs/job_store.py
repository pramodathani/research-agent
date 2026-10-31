"""Keeps the record of one Research Analyst's long-running jobs.

  research_analysts/<research_analyst>/jobs/jobs.json   one record per job: its command, its systemd unit, when it started and how it ended

The record lives outside the sandbox, so the Research Analyst's own commands cannot change it; the job's output and exit status are written in the scratch folder, where the job itself can write them.

Typical usage example:

  store = JobStore(Path('workspace/research_analysts/momentum/jobs'))
  store.add(record)
  for record in store.running():
      ...
"""

import dataclasses
import json
import os
from pathlib import Path
from typing import Any, Self

RUNNING = 'running'
FINISHED = 'finished'
STOPPED = 'stopped'
LOST = 'lost'


@dataclasses.dataclass(frozen=True)
class JobRecord:
    """One long-running job.

    Attributes:
        job_id: A short identifier.
        name: A name for people, such as "Download bhavcopies".
        command: The shell command, run in the Research Analyst's sandbox from its project folder.
        unit: The systemd user unit that runs it.
        started_at: When it started, as an ISO 8601 string.
        state: "running", "finished", "stopped" (by the Research Analyst or user) or "lost" (it ended without leaving an exit status).
        exit_status: The command's exit status once finished, or None.
        finished_at: When it was found to have ended, as an ISO 8601 string, or an empty string.
        reported: Whether the Research Analyst has been told that it ended.
    """

    job_id: str
    name: str
    command: str
    unit: str
    started_at: str
    state: str = RUNNING
    exit_status: int | None = None
    finished_at: str = ''
    reported: bool = False

    @classmethod
    def from_json_dictionary(cls, data: dict[str, Any]) -> Self:
        """Reads a record written by to_json_dictionary.

        Args:
            data (dict[str, Any]): The saved fields.

        Returns:
            JobRecord: The record.

        Raises:
            TypeError: A field is missing or unknown.
        """
        return cls(**data)

    def to_json_dictionary(self) -> dict[str, Any]:
        """Converts the record to a dictionary that json.dumps can write.

        Returns:
            dict[str, Any]: The fields.
        """
        return dataclasses.asdict(self)

    def describe(self) -> str:
        """The job in one line, for lists.

        Returns:
            str: Such as "a1b2c3d4 Download bhavcopies: running since 2026-10-18T18:30:00+05:30".
        """
        if self.state == RUNNING:
            return f'{self.job_id} {self.name}: running since {self.started_at}'
        if self.state == FINISHED:
            return f'{self.job_id} {self.name}: finished with exit status {self.exit_status} at {self.finished_at}'
        return f'{self.job_id} {self.name}: {self.state} at {self.finished_at}'


class JobStore:
    """One Research Analyst's job records."""

    def __init__(self, directory: Path):
        """Describes the store without touching the disk.

        Args:
            directory (Path): The Research Analyst's jobs folder.
        """
        self.directory = directory
        self._file = directory / 'jobs.json'

    def records(self) -> list[JobRecord]:
        """Every job, oldest first.

        Returns:
            list[JobRecord]: The records; empty when there are none yet.
        """
        if not self._file.is_file():
            return []
        data = json.loads(self._file.read_text(encoding='utf-8'))
        records = []
        for entry in data:
            records.append(JobRecord.from_json_dictionary(entry))
        return records

    def running(self) -> list[JobRecord]:
        """The jobs still running.

        Returns:
            list[JobRecord]: The records.
        """
        running = []
        for record in self.records():
            if record.state == RUNNING:
                running.append(record)
        return running

    def find(self, job_id: str) -> JobRecord | None:
        """One job.

        Args:
            job_id (str): The job's id.

        Returns:
            JobRecord | None: The record, or None when there is no such job.
        """
        for record in self.records():
            if record.job_id == job_id:
                return record
        return None

    def add(self, record: JobRecord) -> None:
        """Adds a new job.

        Args:
            record (JobRecord): The job.
        """
        records = self.records()
        records.append(record)
        self._write(records)

    def replace(self, record: JobRecord) -> None:
        """Saves a changed job over its old record.

        Args:
            record (JobRecord): The job, with the same id as before.
        """
        records = []
        for existing in self.records():
            if existing.job_id == record.job_id:
                records.append(record)
            else:
                records.append(existing)
        self._write(records)

    def _write(self, records: list[JobRecord]) -> None:
        """Writes every record, replacing the file in one step.

        Args:
            records (list[JobRecord]): The records.
        """
        self.directory.mkdir(parents=True, exist_ok=True)
        data = []
        for record in records:
            data.append(record.to_json_dictionary())
        temporary = self._file.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(data, indent=2), encoding='utf-8')
        os.replace(temporary, self._file)
