"""Checks that the Research Analysts' own databases answer and that their limited login can write to them.

Typical usage example:

  result = ResearchAnalystDatabasesCheck(configuration.research_analyst_databases, secrets).run()
"""

import httpx
import psycopg2
import pymongo
import pymongo.errors

from research_agent.configuration import agent_configuration
from research_agent.configuration import research_analyst_database_addresses
from research_agent.configuration import secrets as secrets_module
from research_agent.doctor import doctor_check

_TIMEOUT_SECONDS = 5


class ResearchAnalystDatabasesCheck(doctor_check.DoctorCheck):
    """Checks the Research Analysts' TimescaleDB, MongoDB and ChromaDB."""

    name = "Research Analysts' databases"

    def __init__(
        self,
        configuration: agent_configuration.ResearchAnalystDatabasesConfiguration,
        secrets: secrets_module.Secrets,
    ):
        """Creates the check.

        Args:
            configuration (agent_configuration.ResearchAnalystDatabasesConfiguration): The [research_analyst_databases] section.
            secrets (secrets_module.Secrets): The secrets holding the writer's passwords.
        """
        self._configuration = configuration
        self._addresses = research_analyst_database_addresses.ResearchAnalystDatabaseAddresses(
            configuration,
            secrets,
        )

    def run(self) -> doctor_check.CheckResult:
        """Logs in to each database as the writer and asks whether it may write.

        Returns:
            doctor_check.CheckResult: OK with each database's details, failed naming the databases that did not answer or refused the writer, and OK with a note when the section is switched off.
        """
        if not self._configuration.enabled:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.OK,
                "The Research Analysts' databases are switched off in research_agent.toml.",
            )
        missing = self._addresses.missing_passwords()
        if missing:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.FAILED,
                f'{" and ".join(missing)} not set in .env, so the sandboxes get no database addresses.',
            )
        problems = []
        details = []
        for checker in (
            self._check_timescaledb,
            self._check_mongodb,
            self._check_chromadb,
        ):
            working, detail = checker()
            details.append(detail)
            if not working:
                problems.append(detail)
        if problems:
            return doctor_check.CheckResult(
                doctor_check.CheckStatus.FAILED,
                f'{"; ".join(problems)}. Start them with docker compose up -d --wait.',
            )
        return doctor_check.CheckResult(
            doctor_check.CheckStatus.OK,
            f'{"; ".join(details)}.',
        )

    def _check_timescaledb(self) -> tuple[bool, str]:
        """Logs in to TimescaleDB as the writer and asks for the extension and the right to create tables.

        Returns:
            tuple[bool, str]: Whether it works, and a sentence saying what was found.
        """
        try:
            connection = psycopg2.connect(
                self._addresses.timescaledb_url(),
                connect_timeout=_TIMEOUT_SECONDS,
            )
        except psycopg2.Error as error:
            return False, f'TimescaleDB refused the writer ({error})'.replace(
                '\n', ' '
            )
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT extversion FROM pg_extension WHERE extname = 'timescaledb'"
                )
                row = cursor.fetchone()
                cursor.execute(
                    'SELECT has_database_privilege(current_user, current_database(), %s)',
                    ('CREATE',),
                )
                may_create = cursor.fetchone()[0]
        except psycopg2.Error as error:
            return False, f'TimescaleDB failed a query ({error})'
        finally:
            connection.close()
        if row is None:
            return (
                False,
                'TimescaleDB answered but the timescaledb extension is missing',
            )
        if not may_create:
            return (
                False,
                'TimescaleDB answered but the writer may not create schemas',
            )
        return True, f'TimescaleDB {row[0]}, the writer may create schemas'

    def _check_mongodb(self) -> tuple[bool, str]:
        """Logs in to MongoDB as the writer and asks which roles it holds.

        Returns:
            tuple[bool, str]: Whether it works, and a sentence saying what was found.
        """
        database_name = self._configuration.database_name
        client = pymongo.MongoClient(
            self._addresses.mongodb_url(),
            serverSelectionTimeoutMS=_TIMEOUT_SECONDS * 1000,
        )
        try:
            status = client[database_name].command('connectionStatus')
            version = client.server_info()['version']
        except pymongo.errors.PyMongoError as error:
            return False, f'MongoDB refused the writer ({error})'
        finally:
            client.close()
        roles = []
        for role in status['authInfo']['authenticatedUserRoles']:
            roles.append(f'{role["role"]}@{role["db"]}')
        if f'readWrite@{database_name}' not in roles:
            return (
                False,
                f'MongoDB answered but the writer lacks readWrite on {database_name}',
            )
        return (
            True,
            f'MongoDB {version}, the writer has {", ".join(sorted(roles))}',
        )

    def _check_chromadb(self) -> tuple[bool, str]:
        """Asks ChromaDB for its heartbeat.

        Returns:
            tuple[bool, str]: Whether it works, and a sentence saying what was found.
        """
        address = f'{self._addresses.chromadb_url()}/api/v2/heartbeat'
        try:
            response = httpx.get(address, timeout=_TIMEOUT_SECONDS)
        except httpx.HTTPError as error:
            return False, f'ChromaDB did not answer ({error})'
        if response.status_code != 200:
            return False, f'ChromaDB answered {response.status_code}'
        return True, 'ChromaDB answered its heartbeat'
