"""The addresses the Research Analysts' code uses to reach their own databases.

The gateway builds them from [research_analyst_databases] and the writer's passwords in .env, and puts them into every sandbox as three environment variables. The passwords never appear in a file the sandbox can read.

Typical usage example:

  addresses = ResearchAnalystDatabaseAddresses(configuration.research_analyst_databases, secrets)
  environment = addresses.sandbox_environment()
"""

from urllib import parse

from research_agent.configuration import agent_configuration
from research_agent.configuration import secrets as secrets_module

TIMESCALEDB_URL_VARIABLE = 'RESEARCH_ANALYST_TIMESCALEDB_URL'
MONGODB_URL_VARIABLE = 'RESEARCH_ANALYST_MONGODB_URL'
CHROMADB_URL_VARIABLE = 'RESEARCH_ANALYST_CHROMADB_URL'
TIMESCALEDB_PASSWORD_VARIABLE = 'RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD'
MONGODB_PASSWORD_VARIABLE = 'RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD'


class ResearchAnalystDatabaseAddresses:
    """The connection addresses of the Research Analysts' TimescaleDB, MongoDB and ChromaDB."""

    def __init__(
        self,
        configuration: agent_configuration.ResearchAnalystDatabasesConfiguration,
        secrets: secrets_module.Secrets,
    ):
        """Reads the writer's passwords once.

        Args:
            configuration (agent_configuration.ResearchAnalystDatabasesConfiguration): The [research_analyst_databases] section.
            secrets (secrets_module.Secrets): The secrets, which read the passwords from the environment or .env.
        """
        self._configuration = configuration
        self._timescaledb_password = secrets.named(
            TIMESCALEDB_PASSWORD_VARIABLE
        )
        self._mongodb_password = secrets.named(MONGODB_PASSWORD_VARIABLE)

    def missing_passwords(self) -> list[str]:
        """The names of the writer's password variables that are not set.

        Returns:
            list[str]: The missing variables' names, in a fixed order; empty when both are set.
        """
        missing = []
        if not self._timescaledb_password:
            missing.append(TIMESCALEDB_PASSWORD_VARIABLE)
        if not self._mongodb_password:
            missing.append(MONGODB_PASSWORD_VARIABLE)
        return missing

    def timescaledb_url(self) -> str:
        """TimescaleDB's address, logging in as the writer.

        Returns:
            str: Such as "postgresql://research_analyst_writer:...@127.0.0.1:5005/research_analysts".
        """
        configuration = self._configuration
        password = parse.quote(self._timescaledb_password, safe='')
        return (
            f'postgresql://{configuration.writer_username}:{password}'
            f'@{configuration.host}:{configuration.timescaledb_port}'
            f'/{configuration.database_name}'
        )

    def mongodb_url(self) -> str:
        """MongoDB's address, logging in as the writer, whose account lives in the writer's own database.

        Returns:
            str: Such as "mongodb://research_analyst_writer:...@127.0.0.1:5003/research_analysts?authSource=research_analysts".
        """
        configuration = self._configuration
        password = parse.quote(self._mongodb_password, safe='')
        return (
            f'mongodb://{configuration.writer_username}:{password}'
            f'@{configuration.host}:{configuration.mongodb_port}'
            f'/{configuration.database_name}'
            f'?authSource={configuration.database_name}'
        )

    def chromadb_url(self) -> str:
        """ChromaDB's address, which needs no login.

        Returns:
            str: Such as "http://127.0.0.1:5004".
        """
        configuration = self._configuration
        return f'http://{configuration.host}:{configuration.chromadb_port}'

    def sandbox_environment(self) -> dict[str, str]:
        """The variables every sandbox is given, so the Research Analysts' code can connect.

        Returns:
            dict[str, str]: The three addresses by variable name; empty when the section is switched off or a password is missing.
        """
        if not self._configuration.enabled:
            return {}
        if self.missing_passwords():
            return {}
        return {
            TIMESCALEDB_URL_VARIABLE: self.timescaledb_url(),
            MONGODB_URL_VARIABLE: self.mongodb_url(),
            CHROMADB_URL_VARIABLE: self.chromadb_url(),
        }
