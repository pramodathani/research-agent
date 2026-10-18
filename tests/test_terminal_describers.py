"""Tests for the terminal's formatter, tool describer and event describer."""

from research_agent.terminal import event_describer
from research_agent.terminal import formatter
from research_agent.terminal import tool_describer


class TestFormatter:
    """Tests for Indian digit grouping, token counts and durations."""

    def test_numbers_use_indian_grouping(self) -> None:
        """Lakhs and crores are grouped in twos after the first three digits."""
        numbers = formatter.Formatter()

        assert numbers.grouped(123456.7) == '1,23,456.70'
        assert numbers.grouped(12345678.0) == '1,23,45,678.00'
        assert numbers.grouped(999.0) == '999.00'
        assert numbers.grouped(-1500.0, 0) == '-1,500'

    def test_token_counts_and_durations(self) -> None:
        """Token counts shorten to k and M, and durations read like Claude Code's."""
        numbers = formatter.Formatter()

        assert numbers.token_count(850) == '850'
        assert numbers.token_count(12345) == '12.3k'
        assert numbers.token_count(1000000) == '1M'
        assert numbers.elapsed_text(12) == '12s'
        assert numbers.elapsed_text(137) == '2m 17s'

    def test_india_clock_time(self) -> None:
        """A UTC timestamp is shown as an India clock time."""
        assert (
            formatter.Formatter().time('2026-10-19T04:30:05+00:00')
            == '10:00:05'
        )


class TestToolDescriber:
    """Tests for the words used for tool calls."""

    def test_activity_strips_the_mcp_prefix(self) -> None:
        """A tool served over MCP is described by its own name."""
        describer = tool_describer.ToolDescriber()

        assert (
            describer.activity('mcp__research_agent__web_search')
            == 'Searching the web'
        )
        assert describer.activity('mystery') == 'Using mystery'

    def test_detail_takes_the_most_telling_argument(self) -> None:
        """The query of a search is its detail."""
        describer = tool_describer.ToolDescriber()

        assert describer.detail('{"query": "transformers"}') == 'transformers'
        assert describer.detail('not json') == ''

    def test_summary_counts_kinds_and_failures(self) -> None:
        """Several calls are summed up in one sentence, with failures counted."""
        describer = tool_describer.ToolDescriber()

        summary = describer.summary(
            [
                (
                    'web_search',
                    False,
                ),
                (
                    'web_search',
                    False,
                ),
                (
                    'bash_run',
                    True,
                ),
            ]
        )

        assert summary == 'Made 2 searches, ran a command (1 failed)'


class TestEventDescriber:
    """Tests for the words used for events."""

    def test_scheduled_job_names_the_job(self) -> None:
        """A scheduled job that fired is named, and a missed run says it is catching up."""
        description = event_describer.EventDescriber().describe(
            {
                'kind': 'cron_fired',
                'payload': {
                    'name': 'Morning reading',
                    'catching_up': True,
                },
            }
        )

        assert description.title == 'Scheduled job: Morning reading'
        assert description.detail == 'catching up a missed run'
        assert description.tone == 'normal'

    def test_trading_kinds_are_no_longer_described(self) -> None:
        """A kind from the trading harness falls back to its name in words."""
        description = event_describer.EventDescriber().describe(
            {
                'kind': 'kill_switch',
                'payload': {},
            }
        )

        assert description.title == 'kill switch'

    def test_unknown_kind(self) -> None:
        """An unknown kind is named in words, with its payload as detail."""
        description = event_describer.EventDescriber().describe(
            {
                'kind': 'something_new',
                'payload': {
                    'a': 1,
                },
            }
        )

        assert description.title == 'something new'
        assert '"a": 1' in description.detail
