"""Tests for running several Research Analysts: personas, routines and prompts."""

from pathlib import Path

from research_agent.agent import prompt_builder
from research_agent.scheduling import built_in_jobs
from research_agent.workspace import workspace_layout


class TestResearchAnalysts:
    """Each Research Analyst gets its own persona, routine and view of the others."""

    def test_new_research_analysts_get_the_general_persona(
        self, tmp_path: Path
    ) -> None:
        """A Research Analyst with no persona template of its own gets the general template.

        Args:
            tmp_path (Path): A scratch folder.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path)
        layout.create_missing(
            [
                'momentum',
                'main',
            ]
        )
        assert layout.is_template(layout.persona_file('momentum'))
        assert layout.is_template(layout.persona_file('main'))

    def test_scheduled_checks_become_built_in_jobs(self) -> None:
        """Two check times make two jobs named by their time."""
        jobs = built_in_jobs.BuiltInJobs().jobs(
            None, '23:30', ['09:05', '15:05']
        )
        checks = [job for job in jobs if job.job_id.startswith('check-')]
        assert [job.job_id for job in checks] == [
            'check-0905',
            'check-1505',
        ]
        assert checks[0].schedule == '5 9 * * *'
        assert checks[0].text.startswith('[Scheduled check at 09:05]')

    def test_prompt_names_the_other_research_analysts(
        self, tmp_path: Path
    ) -> None:
        """A Research Analyst's prompt names the others and says their folders are theirs.

        Args:
            tmp_path (Path): A scratch folder.
        """
        layout = workspace_layout.WorkspaceLayout(tmp_path)
        layout.create_missing(
            [
                'momentum',
            ]
        )
        text = (
            prompt_builder.PromptBuilder(
                layout,
                'momentum',
                other_research_analysts=lambda: [
                    'low_volatility',
                    'value',
                ],
            )
            .build()
            .text
        )
        assert (
            'Other Research Analysts work beside you on their own projects: low_volatility, value.'
            in text
        )
        assert '===== ResearchRules.md =====' in text
