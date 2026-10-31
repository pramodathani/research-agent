"""Tests for reading and checking research_agent.toml."""

from pathlib import Path

import pytest

from research_agent.configuration import configuration_loader

_VALID_CONFIGURATION = '\n'.join(
    [
        '[research_analysts]',
        'backend_order = ["gemma"]',
        '',
        '[backends.gemma]',
        'kind = "ollama"',
        'base_url = "http://127.0.0.1:11434"',
        'model = "gemma4:31b"',
        'context_window = 32768',
    ]
)


class TestConfigurationLoader:
    """Tests for ConfigurationLoader."""

    def _write(self, directory: Path, text: str) -> Path:
        """Writes a configuration file into a temporary directory.

        Args:
            directory (Path): The temporary directory.
            text (str): The file's contents.

        Returns:
            Path: The written file.
        """
        path = directory / 'research_agent.toml'
        path.write_text(text, encoding='utf-8')
        return path

    def test_load_valid_file_fills_defaults(self, tmp_path: Path) -> None:
        """A valid file loads, and unset values take their defaults.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        path = self._write(tmp_path, _VALID_CONFIGURATION)

        configuration = configuration_loader.ConfigurationLoader(path).load()

        assert configuration.tradingmachine_environment_file is None
        assert configuration.research_analysts.rollover_time == '23:30'
        assert configuration.research_analysts.sleep_after_minutes == 30
        assert configuration.research_analysts.maximum_running is None
        assert (
            configuration.research_analysts.first_research_analyst == 'general'
        )
        assert configuration.telegram.default_research_analyst == 'general'
        assert configuration.gateway.host == '127.0.0.1'
        assert configuration.backends['gemma'].context_window == 32768

    def test_load_expands_home_in_paths(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A leading ~ in tradingmachine's .env and trading-agent's program becomes the home folder.

        Args:
            tmp_path (Path): A temporary directory from pytest.
            monkeypatch (pytest.MonkeyPatch): Sets HOME for the test.
        """
        monkeypatch.setenv('HOME', str(tmp_path / 'home'))
        path = self._write(
            tmp_path,
            '\n'.join(
                [
                    'tradingmachine_environment_file = "~/tradingmachine/.env"',
                    _VALID_CONFIGURATION,
                    '',
                    '[publishing]',
                    'trading_agent_command = "~/trading-agent/bin/trading-agent"',
                ]
            ),
        )

        configuration = configuration_loader.ConfigurationLoader(path).load()

        assert configuration.tradingmachine_environment_file == (
            tmp_path / 'home' / 'tradingmachine' / '.env'
        )
        assert configuration.publishing.trading_agent_command == (
            tmp_path / 'home' / 'trading-agent' / 'bin' / 'trading-agent'
        )

    def test_load_missing_file_raises(self, tmp_path: Path) -> None:
        """A missing file raises ConfigurationError naming the file.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        loader = configuration_loader.ConfigurationLoader(
            tmp_path / 'absent.toml'
        )

        with pytest.raises(
            configuration_loader.ConfigurationError, match='not found'
        ):
            loader.load()

    def test_load_bad_toml_raises(self, tmp_path: Path) -> None:
        """A file that is not TOML raises ConfigurationError.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        path = self._write(tmp_path, 'this is = = not toml')

        with pytest.raises(
            configuration_loader.ConfigurationError, match='not valid TOML'
        ):
            configuration_loader.ConfigurationLoader(path).load()

    def test_research_analysts_listed_in_the_file_are_refused(
        self, tmp_path: Path
    ) -> None:
        """A [[research_analysts]] list, as research_agent.toml held before Research Analysts moved to their own folders, is rejected.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        text = _VALID_CONFIGURATION.replace(
            '[research_analysts]\nbackend_order = ["gemma"]',
            '[[research_analysts]]\nname = "main"',
        )
        path = self._write(tmp_path, text)

        with pytest.raises(configuration_loader.ConfigurationError):
            configuration_loader.ConfigurationLoader(path).load()

    def test_load_server_backend_without_base_url_raises(
        self,
        tmp_path: Path,
    ) -> None:
        """An Ollama backend without base_url is rejected.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        text = _VALID_CONFIGURATION.replace(
            'base_url = "http://127.0.0.1:11434"\n',
            '',
        )
        path = self._write(tmp_path, text)

        with pytest.raises(
            configuration_loader.ConfigurationError,
            match='base_url is required',
        ):
            configuration_loader.ConfigurationLoader(path).load()

    def test_load_unknown_key_raises(self, tmp_path: Path) -> None:
        """A misspelt key is rejected rather than silently ignored.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        text = 'workspace_directry = "workspace"\n' + _VALID_CONFIGURATION
        path = self._write(tmp_path, text)

        with pytest.raises(
            configuration_loader.ConfigurationError, match='workspace_directry'
        ):
            configuration_loader.ConfigurationLoader(path).load()

    def test_load_research_analyst_with_unknown_backend_raises(
        self, tmp_path: Path
    ) -> None:
        """A default backend order that names a backend missing from [backends] is rejected.

        Args:
            tmp_path (Path): A temporary directory from pytest.
        """
        text = _VALID_CONFIGURATION.replace(
            'backend_order = ["gemma"]',
            'backend_order = ["missing"]',
        )
        path = self._write(tmp_path, text)

        with pytest.raises(
            configuration_loader.ConfigurationError,
            match='unknown backend',
        ):
            configuration_loader.ConfigurationLoader(path).load()
