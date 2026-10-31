"""The shape of research_agent.toml, checked when it is read.

Each class describes one table of the file. Pydantic checks every value against its type and range, so a typing mistake in the file is reported by name when the program starts.

Typical usage example:

  configuration = AgentConfiguration.model_validate(parsed_toml)
  port = configuration.gateway.port
"""

from pathlib import Path
from typing import Annotated, Literal

import pydantic


class GatewayConfiguration(pydantic.BaseModel):
    """Where the gateway's web server listens.

    Attributes:
        host: The address to listen on. 127.0.0.1 keeps the gateway reachable from this machine only.
        port: The TCP port to listen on.
        frontend_directory: The built web page, served at every address that is not part of the API.
        allowed_origins: The other web origins whose pages may call the API, such as "https://localhost" for the Android app; empty allows none.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    host: str = '127.0.0.1'
    port: int = pydantic.Field(default=8140, gt=0, lt=65536)
    frontend_directory: Path = Path('frontend/dist')
    allowed_origins: list[str] = []


_CLOCK_PATTERN = r'^([01][0-9]|2[0-3]):[0-5][0-9]$'
RESEARCH_ANALYST_NAME_PATTERN = r'^[a-z][a-z0-9_-]{0,199}$'


class ResearchAnalystConfiguration(pydantic.BaseModel):
    """One Research Analyst, which is one independent agent working on one project, as kept in its research_analyst.toml.

    Attributes:
        name: The Research Analyst's name, used in folder names and the web interface: lower-case letters, digits, hyphens and underscores, starting with a letter.
        project: What the Research Analyst works on, in a sentence or two.
        source: The paper, link or title the project starts from, or an empty string.
        created_at: When the Research Analyst was created, as an ISO 8601 string, or an empty string for one made before records kept it.
        retired: Whether the Research Analyst has been retired; a retired Research Analyst keeps its files but does not run.
        backend_order: The backends the Research Analyst may use, most preferred first, by their names in [backends].
        heartbeat_minutes: Minutes between heartbeats, or None for no heartbeat; each heartbeat is a model turn.
        rollover_time: The India time each day, as HH:MM, when the Research Analyst's session rolls over with a summary.
        scheduled_checks: India times each day, as HH:MM, when the Research Analyst is woken to do what its Persona.md says for that time of day.
        stage: The project's stage, by its short name in project_stages, or None for a Research Analyst without a project of its own, such as general.
        stage_started_at: When the project entered its stage, as an ISO 8601 string, or an empty string.
        tradeable: Whether the paper can become a trading or investment strategy, as the Research Analyst decided at the Adapt to India stage, or None before it decided; a project that is not tradeable skips the Hand-off stage.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    name: str = pydantic.Field(pattern=RESEARCH_ANALYST_NAME_PATTERN)
    project: str = ''
    source: str = ''
    created_at: str = ''
    retired: bool = False
    backend_order: list[str] = []
    heartbeat_minutes: int | None = pydantic.Field(default=None, ge=1, le=240)
    rollover_time: str = pydantic.Field(
        default='23:30',
        pattern=_CLOCK_PATTERN,
    )
    scheduled_checks: list[
        Annotated[
            str,
            pydantic.StringConstraints(pattern=_CLOCK_PATTERN),
        ]
    ] = []
    stage: str | None = None
    stage_started_at: str = ''
    tradeable: bool | None = None


class ResearchAnalystsConfiguration(pydantic.BaseModel):
    """How Research Analysts are made and run; the Research Analysts themselves are kept in workspace/research_analysts/<name>/research_analyst.toml.

    Attributes:
        backend_order: The backends a new Research Analyst may use, most preferred first.
        heartbeat_minutes: A new Research Analyst's minutes between heartbeats, or None for no heartbeat.
        rollover_time: A new Research Analyst's daily rollover time in India time, as HH:MM.
        first_research_analyst: The Research Analyst created when the workspace has none.
        sleep_after_minutes: How long a Research Analyst may sit idle before it stops its model processes, or 0 to keep them running; it wakes on its next trigger.
        maximum_running: The most Research Analysts that may run a model turn at the same time, or None for no limit.
        planning_model: The model for planning stages, such as reading and adapting to India, or None for each backend's configured model.
        coding_model: The model for coding stages, such as data and building, or None for each backend's configured model.
        upkeep_schedule: The cron expression, in India time, of the monthly refresh a project gets when it reaches the Upkeep stage.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    backend_order: list[str] = []
    heartbeat_minutes: int | None = pydantic.Field(default=None, ge=1, le=240)
    rollover_time: str = pydantic.Field(
        default='23:30',
        pattern=_CLOCK_PATTERN,
    )
    first_research_analyst: str = pydantic.Field(
        default='general',
        pattern=RESEARCH_ANALYST_NAME_PATTERN,
    )
    sleep_after_minutes: int = pydantic.Field(default=30, ge=0)
    maximum_running: int | None = pydantic.Field(default=None, ge=1)
    planning_model: str | None = None
    coding_model: str | None = None
    upkeep_schedule: str = '0 9 2 * *'


class AgentLoopConfiguration(pydantic.BaseModel):
    """Limits that keep one turn of the agent loop under control.

    Attributes:
        maximum_rounds: The most model calls one turn may make before it is stopped.
        maximum_identical_tool_calls: How many times one tool may be called with the same arguments in a turn.
        tool_timeout_seconds: How long one tool call may run before it is stopped.
        compression_threshold: The share of a model's context window at which, before the next turn, the Research Analyst saves what matters and its conversation is compressed into a summary.
        emergency_compression_threshold: The higher share at which a conversation is compressed in the middle of a long turn, without the memory flush.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    maximum_rounds: int = pydantic.Field(default=20, gt=0)
    maximum_identical_tool_calls: int = pydantic.Field(default=3, gt=0)
    tool_timeout_seconds: float = pydantic.Field(default=60.0, gt=0)
    compression_threshold: float = pydantic.Field(default=0.70, gt=0, lt=1)
    emergency_compression_threshold: float = pydantic.Field(
        default=0.85, gt=0, lt=1
    )

    @pydantic.model_validator(mode='after')
    def _require_emergency_above_normal(self) -> AgentLoopConfiguration:
        """Checks that mid-turn compression only happens above the normal threshold.

        Returns:
            AgentLoopConfiguration: This configuration, unchanged.

        Raises:
            ValueError: The emergency threshold is not above the normal one.
        """
        if self.emergency_compression_threshold <= self.compression_threshold:
            raise ValueError(
                'emergency_compression_threshold must be above compression_threshold'
            )
        return self


_DEFAULT_HIDDEN_PATHS = [
    '~/.claude',
    '~/.claude.json',
    '~/.config/anthropic',
    '~/.config/gh',
    '~/.config/data-and-analytics',
    '~/.config/research-agent',
    '~/.config/trading-agent',
    '~/.config/moksha',
    '~/.config/moksha-linux',
    '~/.git-credentials',
    '~/.cache/git',
    '~/.ssh',
    '~/.gnupg',
    '~/.docker',
    '~/.hermes',
    '~/.ollama',
    '~/Projects/*/.env',
    '~/Projects/unified_broker_interface',
    '/var/run/docker.sock',
    '/run/docker.sock',
    '/run/user',
    '~/.local/state/research-agent',
]


class SandboxConfiguration(pydantic.BaseModel):
    """How the bash terminal's sandbox is built.

    Attributes:
        command_timeout_seconds: How long one bash command may run before the session is restarted.
        maximum_output_characters: How much of a command's output is returned to the model.
        hidden_paths: Files and folders replaced by empty ones inside the sandbox, so their contents cannot be read. "~" and "*" are expanded.
        passed_environment: Names of environment variables passed from the gateway into the sandbox, which otherwise starts with an empty environment. A skill that needs a variable is shown only when it is passed here.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    command_timeout_seconds: float = pydantic.Field(default=120.0, gt=0)
    maximum_output_characters: int = pydantic.Field(default=20000, gt=0)
    hidden_paths: list[str] = _DEFAULT_HIDDEN_PATHS
    passed_environment: list[str] = []


class WebConfiguration(pydantic.BaseModel):
    """Where web search goes and how pages are fetched.

    Attributes:
        searxng_base_url: The local SearXNG server started by docker-compose.yml.
        search_result_limit: The most results one search returns.
        fetch_timeout_seconds: How long fetching one page may take.
        maximum_page_characters: How much of a page's text is returned to the model.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    searxng_base_url: str = 'http://127.0.0.1:5001'
    search_result_limit: int = pydantic.Field(default=8, gt=0, le=30)
    fetch_timeout_seconds: float = pydantic.Field(default=20.0, gt=0)
    maximum_page_characters: int = pydantic.Field(default=15000, gt=0)


class WorkbenchConfiguration(pydantic.BaseModel):
    """How Research Analysts work in their project folders.

    Attributes:
        git_author_name: The name on the commits Research Analysts make in their studies, or an empty string to leave it to each repository.
        git_author_email: The email on those commits, or an empty string.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    git_author_name: str = ''
    git_author_email: str = ''


class SkillsConfiguration(pydantic.BaseModel):
    """How the Research Analysts' skills are kept.

    Attributes:
        archive_after_days: How many days a Research Analyst's own skill may go unused before the daily curator archives it.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    archive_after_days: int = pydantic.Field(default=30, gt=0)


class BrowserConfiguration(pydantic.BaseModel):
    """How each Research Analyst's Chrome browser runs.

    Attributes:
        headless: Whether Chrome runs without a window. Turn it off to watch a Research Analyst browse.
        navigation_timeout_seconds: How long opening or changing a page may take.
        maximum_elements: The most clickable elements one snapshot lists.
        maximum_text_characters: How much of a page's visible text one snapshot returns.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    headless: bool = True
    navigation_timeout_seconds: float = pydantic.Field(default=30.0, gt=0)
    maximum_elements: int = pydantic.Field(default=150, gt=0)
    maximum_text_characters: int = pydantic.Field(default=8000, gt=0)


class BackendConfiguration(pydantic.BaseModel):
    """One model backend that a Research Analyst can use.

    Attributes:
        kind: How the model is reached: "ollama", "openai_compatible", "deepseek" or "claude_code".
        base_url: The server address, needed by the ollama, openai_compatible and deepseek kinds.
        model: The model name the server knows the model by.
        context_window: How many tokens of context the model is given.
        thinking: Whether the model reasons before answering, for models that support it.
        effort: How hard Claude thinks ("low", "medium", "high", "xhigh" or "max") for the claude_code kind, or None for Claude Code's default.
        api_key_variable: The environment variable, or .env entry, holding this backend's API key, such as "DEEPSEEK_API_KEY"; None uses RESEARCH_AGENT_OPENAI_API_KEY.
        vision: Whether the model can read pictures; when False, pictures are left out of what it is sent and it is told so.
        other_models: Other models of the same provider that the chat page's model menu offers for this backend, such as "claude-haiku-5-5".
        rupees_per_million_prompt_tokens: The price of a million prompt tokens, for /usage to show costs, or None.
        rupees_per_million_completion_tokens: The price of a million completion tokens, or None.
        usd_per_million_cache_hit_tokens: For the deepseek kind, the peak-hour price of a million prompt tokens read from the cache, or None.
        usd_per_million_cache_miss_tokens: For the deepseek kind, the peak-hour price of a million other prompt tokens, or None.
        usd_per_million_completion_tokens: For the deepseek kind, the peak-hour price of a million completion tokens, or None.
        peak_hours_utc: The peak-price periods on weekdays, such as "01:00-04:00", in UTC; outside them the off-peak factor applies.
        off_peak_price_factor: What off-peak prices are as a share of peak prices, such as 0.5.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    kind: Literal['ollama', 'openai_compatible', 'deepseek', 'claude_code']
    base_url: str | None = None
    model: str
    context_window: int = pydantic.Field(gt=0)
    thinking: bool = True
    effort: Literal['low', 'medium', 'high', 'xhigh', 'max'] | None = None
    api_key_variable: str | None = None
    vision: bool = True
    other_models: list[str] = []
    usd_per_million_cache_hit_tokens: float | None = pydantic.Field(
        default=None, ge=0
    )
    usd_per_million_cache_miss_tokens: float | None = pydantic.Field(
        default=None, ge=0
    )
    usd_per_million_completion_tokens: float | None = pydantic.Field(
        default=None, ge=0
    )
    peak_hours_utc: list[str] = []
    off_peak_price_factor: float = pydantic.Field(default=1.0, gt=0, le=1)
    rupees_per_million_prompt_tokens: float | None = pydantic.Field(
        default=None, ge=0
    )
    rupees_per_million_completion_tokens: float | None = pydantic.Field(
        default=None, ge=0
    )

    @pydantic.model_validator(mode='after')
    def _require_base_url_for_servers(self) -> BackendConfiguration:
        """Checks that a backend reached over HTTP has an address.

        Returns:
            BackendConfiguration: This configuration, unchanged.

        Raises:
            ValueError: The kind needs a base_url and none was given.
        """
        if self.kind != 'claude_code' and self.base_url is None:
            raise ValueError(f'base_url is required for kind={self.kind!r}')
        return self


TELEGRAM_NOTIFICATIONS = (
    'model_switches',
    'job_results',
    'research_analyst_reports',
    'messages',
    'errors',
    'daily_summaries',
)

PUSH_NOTIFICATIONS = (
    'model_switches',
    'job_results',
    'research_analyst_reports',
    'messages',
    'errors',
    'requests',
)


class ResearchAnalystDatabasesConfiguration(pydantic.BaseModel):
    """The Research Analysts' own TimescaleDB, MongoDB and ChromaDB, which their code may write to.

    The writer's passwords are not kept here but in .env, as RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD and RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD.

    Attributes:
        enabled: Whether every sandbox is given the addresses of the three databases.
        host: The address the three containers listen on.
        timescaledb_port: TimescaleDB's port on that address.
        mongodb_port: MongoDB's port on that address.
        chromadb_port: ChromaDB's port on that address.
        database_name: The TimescaleDB database and the MongoDB database the writer owns.
        writer_username: The limited login the Research Analysts' code connects as, in both TimescaleDB and MongoDB.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    enabled: bool = True
    host: str = '127.0.0.1'
    timescaledb_port: int = pydantic.Field(default=5005, gt=0, lt=65536)
    mongodb_port: int = pydantic.Field(default=5003, gt=0, lt=65536)
    chromadb_port: int = pydantic.Field(default=5004, gt=0, lt=65536)
    database_name: str = pydantic.Field(
        default='research_analysts',
        pattern=r'^[a-z][a-z0-9_]*$',
    )
    writer_username: str = pydantic.Field(
        default='research_analyst_writer',
        pattern=r'^[a-z][a-z0-9_]*$',
    )


class ApprovalConfiguration(pydantic.BaseModel):
    """Which of the Research Analysts' actions wait for the user's permission.

    Attributes:
        tools: The tools whose every call by a Research Analyst or subagent waits for the user's permission; empty for none.
        expiry_minutes: How long a permission request stays open before it lapses and the action is not run.
        publishing_expiry_minutes: How long a request to publish to GitHub or install into trading-agent stays open, longer than expiry_minutes because nothing in it goes stale in minutes, as an order's price does.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    tools: list[str] = []
    expiry_minutes: int = pydantic.Field(default=5, ge=1, le=1440)
    publishing_expiry_minutes: int = pydantic.Field(default=60, ge=1, le=1440)


class PublishingConfiguration(pydantic.BaseModel):
    """How finished studies leave the machine: GitHub repositories and the hand-off to trading-agent.

    Attributes:
        github_owner: The GitHub account study repositories are created under.
        github_command: The gh program, which the gateway runs with the user's own login; the token never enters a sandbox.
        trading_agent_command: The trading-agent program whose `packages install` installs a hand-off package, or None when there is no trading-agent on this machine.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    github_owner: str = pydantic.Field(
        default='pramodathani',
        pattern=r'^[A-Za-z0-9-]{1,39}$',
    )
    github_command: str = 'gh'
    trading_agent_command: Path | None = None

    @pydantic.field_validator('trading_agent_command')
    @classmethod
    def _expand_home(cls, command: Path | None) -> Path | None:
        """Expands a leading ~ to the user's home folder.

        Args:
            command (Path | None): The program as written in the settings.

        Returns:
            Path | None: The program with ~ expanded, or None when none is set.
        """
        if command is None:
            return None
        return command.expanduser()


class WebsiteLink(pydantic.BaseModel):
    """One of the author's profiles, linked from the website's home page.

    Attributes:
        name: The label shown on the link, such as "GitHub".
        address: The profile's https address.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    name: str = pydantic.Field(min_length=1, max_length=40)
    address: str = pydantic.Field(pattern=r'^https://[^\s"<>]+$')


class WebsiteConfiguration(pydantic.BaseModel):
    """The user's own website, where published studies are served from this machine.

    Attributes:
        domain: The domain the website answers on; each study is served at https://<domain>/papers/<study>/.
        title: The heading of the website's home page, which lists every published study.
        author: The name shown in the home page's top bar.
        profile_links: The author's profiles, such as GitHub and ORCID, linked from the home page in this order.
        state_directory: The web server's private files: its certificates, the visitor log and the visitor report. It is hidden from the sandbox, because the log holds visitors' addresses.
        local_address: The address on the home network that the web server listens on and the router forwards ports 80 and 443 to, used to check the website from this machine.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    domain: str = pydantic.Field(
        default='tradingmachine.co.in',
        pattern=r'^[a-z0-9]+([.-][a-z0-9]+)*\.[a-z]{2,}$',
    )
    title: str = 'Research papers'
    author: str = 'Pramod Athani'
    profile_links: list[WebsiteLink] = []
    state_directory: Path = pydantic.Field(
        default=Path('~/.local/state/research-agent/website'),
        validate_default=True,
    )
    local_address: str = '192.168.1.2'

    @pydantic.field_validator('state_directory')
    @classmethod
    def _expand_home(cls, directory: Path) -> Path:
        """Expands a leading ~ to the user's home folder.

        Args:
            directory (Path): The folder as written in the settings.

        Returns:
            Path: The folder with ~ expanded.
        """
        return directory.expanduser()

    @property
    def address(self) -> str:
        """The website's home page address, such as https://tradingmachine.co.in/."""
        return f'https://{self.domain}/'

    @property
    def visitor_report_file(self) -> Path:
        """The visitor report that GoAccess writes and the gateway serves."""
        return self.state_directory / 'visitors' / 'report' / 'index.html'


class TestOrderConfiguration(pydantic.BaseModel):
    """The limits on the real test orders a Research Analyst may place, each only after the user approves it.

    Attributes:
        maximum_order_value: The most one order may be worth, in rupees, valued at its limit price or else the last price.
        maximum_daily_value: The most all real test orders on one India day may be worth together, in rupees.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    maximum_order_value: float = pydantic.Field(default=2000.0, gt=0)
    maximum_daily_value: float = pydantic.Field(default=5000.0, gt=0)


class TelegramConfiguration(pydantic.BaseModel):
    """The Telegram channel.

    Attributes:
        enabled: Whether the gateway talks to Telegram; it also needs RESEARCH_AGENT_TELEGRAM_BOT_TOKEN in .env.
        default_research_analyst: The Research Analyst a paired chat talks to until it chooses another with /research_analyst.
        notifications: What is pushed to every paired chat without being asked: model_switches, job_results, research_analyst_reports, messages, errors and daily_summaries.
        poll_seconds: How long one long-poll request to Telegram waits for new messages before asking again.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    enabled: bool = False
    default_research_analyst: str = pydantic.Field(
        default='general',
        pattern=RESEARCH_ANALYST_NAME_PATTERN,
    )
    notifications: list[str] = list(TELEGRAM_NOTIFICATIONS)
    poll_seconds: int = pydantic.Field(default=30, ge=1, le=50)

    @pydantic.field_validator('notifications')
    @classmethod
    def _require_known_notifications(
        cls, notifications: list[str]
    ) -> list[str]:
        """Checks that every notification name is known.

        Args:
            notifications (list[str]): The names.

        Returns:
            list[str]: The names, unchanged.

        Raises:
            ValueError: A name is not one of TELEGRAM_NOTIFICATIONS.
        """
        for name in notifications:
            if name not in TELEGRAM_NOTIFICATIONS:
                raise ValueError(
                    f'Unknown Telegram notification {name!r}; known ones are {", ".join(TELEGRAM_NOTIFICATIONS)}'
                )
        return notifications


class PushConfiguration(pydantic.BaseModel):
    """Push notifications to the Android app through Firebase Cloud Messaging.

    Attributes:
        enabled: Whether the gateway sends notifications; it also needs RESEARCH_AGENT_FIREBASE_SERVICE_ACCOUNT_FILE in .env.
        notifications: What is pushed to every registered phone: model_switches, job_results, research_analyst_reports, messages, errors and requests (permissions, questions and plans waiting for the user).
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    enabled: bool = False
    notifications: list[str] = list(PUSH_NOTIFICATIONS)

    @pydantic.field_validator('notifications')
    @classmethod
    def _require_known_notifications(
        cls, notifications: list[str]
    ) -> list[str]:
        """Checks that every notification name is known.

        Args:
            notifications (list[str]): The names.

        Returns:
            list[str]: The names, unchanged.

        Raises:
            ValueError: A name is not one of PUSH_NOTIFICATIONS.
        """
        for name in notifications:
            if name not in PUSH_NOTIFICATIONS:
                raise ValueError(
                    f'Unknown push notification {name!r}; known ones are {", ".join(PUSH_NOTIFICATIONS)}'
                )
        return notifications


class AgentConfiguration(pydantic.BaseModel):
    """Everything in research_agent.toml.

    Attributes:
        workspace_directory: The folder holding the Research Analysts' files, memory and journals.
        tradingmachine_environment_file: The .env file that tradingmachine reads its UBI and database settings from, whose secrets are masked in the journal, or None.
        mcp_servers_file: The JSON file listing the MCP servers every Research Analyst can use.
        gateway: Where the web server listens.
        research_analysts: How Research Analysts are made and run.
        backends: The model backends, keyed by the name Research Analysts refer to them by.
        agent: The limits of the agent loop.
        sandbox: How the bash terminal's sandbox is built.
        web: Where web search goes and how pages are fetched.
        browser: How each Research Analyst's Chrome browser runs.
        skills: How the Research Analysts' skills are kept.
        workbench: How Research Analysts work in their project folders.
        telegram: The Telegram channel.
        push: Push notifications to the Android app.
        approvals: Which actions wait for the user's permission.
        publishing: GitHub and the hand-off to trading-agent.
        website: The user's own website, where published studies are served.
        test_orders: The limits on real test orders.
        research_analyst_databases: The Research Analysts' own TimescaleDB, MongoDB and ChromaDB.
    """

    model_config = pydantic.ConfigDict(extra='forbid')

    workspace_directory: Path = Path('workspace')
    tradingmachine_environment_file: Path | None = None
    mcp_servers_file: Path = Path('mcp_servers.json')
    gateway: GatewayConfiguration = GatewayConfiguration()
    research_analysts: ResearchAnalystsConfiguration = (
        ResearchAnalystsConfiguration()
    )
    backends: dict[str, BackendConfiguration] = {}
    agent: AgentLoopConfiguration = AgentLoopConfiguration()
    sandbox: SandboxConfiguration = SandboxConfiguration()
    web: WebConfiguration = WebConfiguration()
    browser: BrowserConfiguration = BrowserConfiguration()
    skills: SkillsConfiguration = SkillsConfiguration()
    workbench: WorkbenchConfiguration = WorkbenchConfiguration()
    telegram: TelegramConfiguration = TelegramConfiguration()
    push: PushConfiguration = PushConfiguration()
    approvals: ApprovalConfiguration = ApprovalConfiguration()
    publishing: PublishingConfiguration = PublishingConfiguration()
    website: WebsiteConfiguration = WebsiteConfiguration()
    test_orders: TestOrderConfiguration = TestOrderConfiguration()
    research_analyst_databases: ResearchAnalystDatabasesConfiguration = (
        ResearchAnalystDatabasesConfiguration()
    )

    @pydantic.field_validator('tradingmachine_environment_file')
    @classmethod
    def _expand_home(cls, environment_file: Path | None) -> Path | None:
        """Expands a leading ~ to the user's home folder.

        Args:
            environment_file (Path | None): tradingmachine's .env as written in the settings.

        Returns:
            Path | None: The file with ~ expanded, or None when none is set.
        """
        if environment_file is None:
            return None
        return environment_file.expanduser()

    @pydantic.model_validator(mode='after')
    def _require_known_backends(self) -> AgentConfiguration:
        """Checks that every backend in [research_analysts] backend_order is defined in [backends].

        Returns:
            AgentConfiguration: This configuration, unchanged.

        Raises:
            ValueError: The order names a backend that does not exist.
        """
        for backend_name in self.research_analysts.backend_order:
            if backend_name not in self.backends:
                raise ValueError(
                    f'[research_analysts] backend_order names unknown backend {backend_name!r}'
                )
        return self
