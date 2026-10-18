"""What the gateway's API routes can reach: the parts of each analyst, and the parts every analyst shares.

The analyst builder fills these in as it builds the analysts, and the application hands them to the route groups. Each route group takes only the parts it uses, so it can be tested with stand-ins for the rest.

Typical usage example:

  parts = builder.analyst_parts('main')
  parts.sessions.exchanges(session_id)
"""

import dataclasses

from research_agent.attachments import attachment_store
from research_agent.extensions import installed_packages
from research_agent.memory import checkpoints
from research_agent.memory import session_store
from research_agent.scheduling import cron_job
from research_agent.scheduling import cron_job_store
from research_agent.skills import skill_library
from research_agent.subagents import subagent_library
from research_agent.tools import tool_registry
from research_agent.workspace import proposal_store
from research_agent.workspace import workspace_layout


@dataclasses.dataclass
class AnalystParts:
    """One analyst's stores and tools.

    Attributes:
        sessions: Its sessions, exchanges and daily summaries.
        jobs: Its scheduled jobs and their runs.
        built_in_jobs: Its heartbeat, rollover and scheduled checks.
        skills: Its usable and hidden skills.
        checkpoints: The snapshots of its own files.
        tools: Its tools, which the API lists.
    """

    sessions: session_store.SessionStore
    jobs: cron_job_store.CronJobStore
    built_in_jobs: list[cron_job.CronJob]
    skills: skill_library.SkillLibrary
    checkpoints: checkpoints.Checkpoints
    tools: tool_registry.ToolRegistry


@dataclasses.dataclass
class SharedParts:
    """The parts every analyst shares.

    Attributes:
        layout: Where the workspace's files are.
        proposals: The analysts' proposed changes to the user's files.
        subagents: The subagent definitions.
        packages: The installed packages.
        attachments: The files the user sends with messages.
    """

    layout: workspace_layout.WorkspaceLayout
    proposals: proposal_store.ProposalStore
    subagents: subagent_library.SubagentLibrary
    packages: installed_packages.InstalledPackages
    attachments: attachment_store.AttachmentStore
