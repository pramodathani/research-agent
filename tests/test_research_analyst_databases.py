"""Tests for the Research Analysts' database addresses, their sandbox variables and their doctor check."""

import socket

from research_agent.configuration import agent_configuration
from research_agent.configuration import research_analyst_database_addresses
from research_agent.doctor import doctor_check
from research_agent.doctor.checks import research_analyst_databases_check
from research_agent.tools import bash_sandbox


class _FakeSecrets:
    """Secrets that answer from a dictionary instead of the environment and .env.

    Attributes:
        values: The secret values by variable name.
    """

    def __init__(self, values: dict[str, str]):
        """Keeps the values.

        Args:
            values (dict[str, str]): The secret values by variable name.
        """
        self.values = values

    def named(self, variable: str) -> str:
        """Reads one value.

        Args:
            variable (str): The variable's name.

        Returns:
            str: The value, or an empty string when it is not set.
        """
        return self.values.get(variable, '')

    @classmethod
    def with_both_passwords(cls) -> _FakeSecrets:
        """Secrets holding both writer's passwords, one with characters a URL must escape.

        Returns:
            _FakeSecrets: The secrets.
        """
        return cls(
            {
                'RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD': 'p@ss/word:1',
                'RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD': 'mongo-secret',
            }
        )


class _ClosedPorts:
    """Three local ports that nothing listens on."""

    def ports(self) -> list[int]:
        """Asks the system for free ports, then releases them.

        Returns:
            list[int]: Three port numbers that nothing listens on.
        """
        numbers = []
        for _ in range(3):
            with socket.socket() as listener:
                listener.bind(('127.0.0.1', 0))
                numbers.append(listener.getsockname()[1])
        return numbers


class TestResearchAnalystDatabaseAddresses:
    """The addresses built from [research_analyst_databases] and .env."""

    def test_sandbox_environment_holds_the_three_addresses(self) -> None:
        """With both passwords set, the sandbox gets three addresses, with the passwords escaped."""
        addresses = research_analyst_database_addresses.ResearchAnalystDatabaseAddresses(
            agent_configuration.ResearchAnalystDatabasesConfiguration(),
            _FakeSecrets.with_both_passwords(),
        )

        environment = addresses.sandbox_environment()

        assert environment == {
            'RESEARCH_ANALYST_TIMESCALEDB_URL': 'postgresql://research_analyst_writer:p%40ss%2Fword%3A1@127.0.0.1:5005/research_analysts',
            'RESEARCH_ANALYST_MONGODB_URL': 'mongodb://research_analyst_writer:mongo-secret@127.0.0.1:5003/research_analysts?authSource=research_analysts',
            'RESEARCH_ANALYST_CHROMADB_URL': 'http://127.0.0.1:5004',
        }

    def test_a_missing_password_gives_no_addresses(self) -> None:
        """Without the MongoDB password, the sandbox gets nothing and the missing name is reported."""
        addresses = research_analyst_database_addresses.ResearchAnalystDatabaseAddresses(
            agent_configuration.ResearchAnalystDatabasesConfiguration(),
            _FakeSecrets(
                {
                    'RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD': 'secret',
                }
            ),
        )

        assert addresses.sandbox_environment() == {}
        assert addresses.missing_passwords() == [
            'RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD',
        ]

    def test_switched_off_gives_no_addresses(self) -> None:
        """With the section switched off, the sandbox gets nothing even though both passwords are set."""
        addresses = research_analyst_database_addresses.ResearchAnalystDatabaseAddresses(
            agent_configuration.ResearchAnalystDatabasesConfiguration(
                enabled=False
            ),
            _FakeSecrets.with_both_passwords(),
        )

        assert addresses.sandbox_environment() == {}


class TestBashSandboxEnvironment:
    """The variables a sandbox starts with."""

    def test_passed_variables_join_and_override_the_fixed_ones(
        self,
        tmp_path,
        monkeypatch,
    ) -> None:
        """A passed variable that is set is added, and wins over a fixed one of the same name.

        Args:
            tmp_path (Path): A temporary folder from pytest.
            monkeypatch (pytest.MonkeyPatch): Sets the gateway's environment.
        """
        monkeypatch.setenv('SHARED_NAME', 'from the gateway')
        monkeypatch.delenv('UNSET_NAME', raising=False)
        sandbox = bash_sandbox.BashSandbox(
            tmp_path,
            [],
            [
                'SHARED_NAME',
                'UNSET_NAME',
            ],
            fixed_environment={
                'SHARED_NAME': 'fixed',
                'RESEARCH_ANALYST_CHROMADB_URL': 'http://127.0.0.1:5004',
            },
        )

        assert sandbox.environment() == {
            'SHARED_NAME': 'from the gateway',
            'RESEARCH_ANALYST_CHROMADB_URL': 'http://127.0.0.1:5004',
        }


class TestResearchAnalystDatabasesCheck:
    """The doctor's check of the Research Analysts' databases."""

    def test_switched_off_is_ok(self) -> None:
        """A switched-off section passes with a note."""
        check = research_analyst_databases_check.ResearchAnalystDatabasesCheck(
            agent_configuration.ResearchAnalystDatabasesConfiguration(
                enabled=False
            ),
            _FakeSecrets({}),
        )

        result = check.run()

        assert result.status == doctor_check.CheckStatus.OK
        assert 'switched off' in result.message

    def test_missing_passwords_fail_naming_them(self) -> None:
        """Missing passwords fail the check, naming both variables."""
        check = research_analyst_databases_check.ResearchAnalystDatabasesCheck(
            agent_configuration.ResearchAnalystDatabasesConfiguration(),
            _FakeSecrets({}),
        )

        result = check.run()

        assert result.status == doctor_check.CheckStatus.FAILED
        assert 'RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD' in result.message
        assert 'RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD' in result.message

    def test_databases_that_do_not_answer_fail_naming_each(self) -> None:
        """Ports nothing listens on fail the check, naming all three databases."""
        timescaledb_port, mongodb_port, chromadb_port = _ClosedPorts().ports()
        check = research_analyst_databases_check.ResearchAnalystDatabasesCheck(
            agent_configuration.ResearchAnalystDatabasesConfiguration(
                timescaledb_port=timescaledb_port,
                mongodb_port=mongodb_port,
                chromadb_port=chromadb_port,
            ),
            _FakeSecrets.with_both_passwords(),
        )

        result = check.run()

        assert result.status == doctor_check.CheckStatus.FAILED
        assert 'TimescaleDB' in result.message
        assert 'MongoDB' in result.message
        assert 'ChromaDB' in result.message
