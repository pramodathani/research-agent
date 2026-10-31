"""Builds a Research Analyst's system prompt from the workspace files.

The prompt is read fresh before every turn, so an edit to a file reaches the Research Analyst on its next turn. It holds only slow-changing text, so that it stays identical between turns and the model's prompt cache keeps working; the time and the trigger go in the user message instead.

Typical usage example:

  builder = PromptBuilder(layout, 'main')
  prompt = builder.build()
  prompt.text, prompt.fingerprint
"""

import dataclasses
import hashlib
from collections.abc import Callable, Sequence
from pathlib import Path

from research_agent.extensions import mcp_client_manager
from research_agent.skills import skill_library as skill_library_module
from research_agent.subagents import subagent_library as subagent_library_module
from research_agent.workspace import workspace_layout

MAXIMUM_FILE_CHARACTERS = 20000
MAXIMUM_TOTAL_CHARACTERS = 60000


@dataclasses.dataclass(frozen=True)
class SystemPrompt:
    """One built prompt.

    Attributes:
        text: The prompt.
        fingerprint: A short hash of the text, which changes whenever the text does.
    """

    text: str
    fingerprint: str


class PromptBuilder:
    """Assembles one Research Analyst's prompt."""

    def __init__(
        self,
        layout: workspace_layout.WorkspaceLayout,
        research_analyst_name: str,
        skill_library: skill_library_module.SkillLibrary | None = None,
        mcp_manager: mcp_client_manager.McpClientManager | None = None,
        subagent_library: subagent_library_module.SubagentLibrary | None = None,
        other_research_analysts: Callable[[], Sequence[str]] | None = None,
        project_directory: Path | None = None,
        commit_author: str = '',
        project_stage: Callable[[], str] | None = None,
    ):
        """Creates the builder.

        Args:
            layout (workspace_layout.WorkspaceLayout): Where the files are.
            research_analyst_name (str): The Research Analyst the prompt is for.
            skill_library (skill_library_module.SkillLibrary | None): The Research Analyst's skills, listed as an index at the end, or None for no index.
            mcp_manager (mcp_client_manager.McpClientManager | None): The MCP connections, whose tool names are listed last, or None.
            subagent_library (subagent_library_module.SubagentLibrary | None): The subagents the Research Analyst can delegate to, listed after the skills, or None.
            other_research_analysts (Callable[[], Sequence[str]] | None): Returns the other Research Analysts' names, asked afresh for every prompt so a new Research Analyst is named at once; None names none.
            project_directory (Path | None): The Research Analyst's project folder, named in the header, or None.
            commit_author (str): The author git puts on the Research Analyst's commits, such as "Pramod Athani <pramod.athani@gmail.com>", named in the header, or an empty string.
            project_stage (Callable[[], str] | None): Gives the section describing the project's current stage, asked afresh for every prompt, or None; an empty section is left out.
        """
        self._layout = layout
        self._research_analyst_name = research_analyst_name
        self._skill_library = skill_library
        self._mcp_manager = mcp_manager
        self._subagent_library = subagent_library
        self._other_research_analysts = other_research_analysts
        self._project_directory = project_directory
        self._commit_author = commit_author
        self._project_stage = project_stage

    def build(self) -> SystemPrompt:
        """Reads the files and assembles the prompt.

        Returns:
            SystemPrompt: The prompt and its fingerprint.
        """
        sections = [
            self._header(),
            self._memory_guide(),
            self._section('Agents.md', self._layout.agents_file),
            self._section(
                'Persona.md',
                self._layout.persona_file(self._research_analyst_name),
            ),
            self._section('User.md', self._layout.user_file),
            self._section('ResearchRules.md', self._layout.research_rules_file),
            self._section(
                'Memory.md',
                self._layout.memory_file(self._research_analyst_name),
            ),
        ]
        if self._project_stage is not None:
            stage_text = self._project_stage()
            if stage_text:
                sections.insert(4, stage_text)
        if self._skill_library is not None:
            sections.append(self._skill_library.index_text())
        if self._subagent_library is not None:
            subagent_index = self._subagent_library.index_text()
            if subagent_index:
                sections.append(subagent_index)
        if self._mcp_manager is not None:
            mcp_index = self._mcp_manager.index_text()
            if mcp_index:
                sections.append(mcp_index)
        if self._layout.is_template(self._layout.user_file):
            sections.append(self._layout.template_text('FirstRunInterview.md'))
        text = '\n\n'.join(sections)
        if len(text) > MAXIMUM_TOTAL_CHARACTERS:
            text = (
                text[:MAXIMUM_TOTAL_CHARACTERS]
                + '\n\n[The workspace files were cut here because together they exceed 60,000 characters.]'
            )
        fingerprint = hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]
        return SystemPrompt(text=text, fingerprint=fingerprint)

    def _header(self) -> str:
        """States which Research Analyst this is and who else works beside it.

        Returns:
            str: The prompt's opening lines.
        """
        lines = [
            f'You are the "{self._research_analyst_name}" Research Analyst of research-agent, an AI research harness that studies published work in quantitative investing and algorithmic trading and adapts it to Indian markets.',
        ]
        if self._project_directory is not None:
            lines.append(
                f"Your project folder is {self._project_directory}. The study's code, tests, data and results go there; your bash terminal starts there, and you may write anywhere inside it. Give file tools absolute paths for files in it, because a relative path starts at your Research Analyst folder."
            )
        if self._project_directory is not None and self._commit_author:
            lines.append(
                f'git is already set to commit as {self._commit_author}, so a plain git commit is enough; do not pass the author yourself.'
            )
        other_names = []
        if self._other_research_analysts is not None:
            other_names = list(self._other_research_analysts())
        if other_names:
            lines.append(
                f'Other Research Analysts work beside you on their own projects: {", ".join(other_names)}. Their folders are theirs, not yours to change.'
            )
        return '\n'.join(
            [
                *lines,
                "After a note on how your memory works, the files below are your instructions, in this order: how every Research Analyst works, your persona, your project's stage when you have one, the user, the research rules, and your own memory. An index of your skills comes last.",
            ]
        )

    def _memory_guide(self) -> str:
        """Explains how the Research Analyst's memory works, which is part of the code rather than of any file.

        Returns:
            str: The section.
        """
        return '\n'.join(
            [
                '===== How your memory works =====',
                '- This conversation is one session. Each India day starts a fresh session, whose first message carries the summary of your previous session. After a restart you continue the same session.',
                "- When a session ends you are asked to fold the day's notes into Memory.md and to summarise the session. Memory.md is your lasting knowledge: keep it short, organised and true, and remove lessons that proved wrong.",
                "- After a turn in which you learned something worth keeping, about your research, your methods, a tool, a mistake or the user's wishes, record one to three short notes with add_note. Skip routine turns.",
                '- search_sessions finds what happened before: earlier exchanges, daily summaries, notes, and the journal of your tool calls.',
                '- Every change to Memory.md, memory/ and notes/ is snapshotted first, so the user can undo it.',
            ]
        )

    def _section(self, title: str, path: Path) -> str:
        """Reads one file as a titled section, capped in length.

        Args:
            title (str): The section's title.
            path (Path): The file.

        Returns:
            str: The section, or a note that the file is missing.
        """
        if not path.is_file():
            return f'===== {title} =====\n[missing: {path}]'
        text = path.read_text(encoding='utf-8')
        if len(text) > MAXIMUM_FILE_CHARACTERS:
            text = (
                text[:MAXIMUM_FILE_CHARACTERS]
                + f'\n[{title} was cut here because it exceeds 20,000 characters.]'
            )
        return f'===== {title} =====\n{text}'
