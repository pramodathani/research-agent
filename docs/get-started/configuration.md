# Configuration

research-agent reads two files from the project folder. `research_agent.toml` holds the settings and can be committed to git. `.env` holds the secrets and never leaves this machine. A third file, `mcp_servers.json`, names the MCP servers the Research Analysts can use, as [the end of this page](#mcp_serversjson) describes. A typing mistake in any of them is reported by name when the program starts, because every value is checked against its type and range.

## Secrets in .env

Each secret can also be given as an environment variable of the same name, which then takes precedence over `.env`. A backend's own key, such as `DEEPSEEK_API_KEY`, is read by exactly the name its `api_key_variable` gives, without the `RESEARCH_AGENT_` prefix.

| Variable | What it is | Needed |
|---|---|---|
| `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` | The token every web page and API request must show | Yes |
| `RESEARCH_AGENT_CLAUDE_CODE_OAUTH_TOKEN` | The Max subscription token from `claude setup-token` | For Claude |
| `RESEARCH_AGENT_OPENAI_API_KEY` | A key for OpenAI-compatible servers that need one | No |
| `DEEPSEEK_API_KEY` | DeepSeek's API key, named by `api_key_variable` in `[backends.deepseek]`; without it, DeepSeek is skipped | For DeepSeek |
| `RESEARCH_AGENT_WEBHOOK_TOKEN` | The token incoming webhooks must show; empty switches webhooks off | No |
| `RESEARCH_AGENT_TELEGRAM_BOT_TOKEN` | The bot token from BotFather | For Telegram |
| `RESEARCH_AGENT_FIREBASE_SERVICE_ACCOUNT_FILE` | The path of the Firebase service-account key that lets the gateway send notifications to the Android app; keep the file outside the repository | For app notifications |
| `RESEARCH_AGENT_SEARXNG_SECRET` | SearXNG's own secret, read by docker-compose | For web search |
| `RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD` | The password of `research_analyst_writer` in the Research Analysts' TimescaleDB, put into every sandbox inside `RESEARCH_ANALYST_TIMESCALEDB_URL` | For the Research Analysts' databases |
| `RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD` | The password of `research_analyst_writer` in the Research Analysts' MongoDB, put into every sandbox inside `RESEARCH_ANALYST_MONGODB_URL` | For the Research Analysts' databases |
| `RESEARCH_ANALYST_TIMESCALEDB_ADMIN_PASSWORD`, `RESEARCH_ANALYST_MONGODB_ADMIN_PASSWORD` | The administrator passwords, read only by docker-compose when it creates the two databases | For the Research Analysts' databases |

## research_agent.toml

### The top level

These settings stand at the top of the file, before any table.

| Setting | Default | Meaning |
|---|---|---|
| `workspace_directory` | `"workspace"` | Your files and the Research Analysts' memory, journals and sessions |
| `tradingmachine_environment_file` | none | tradingmachine's `.env`, which holds UBI's address and credentials. The secrets in it are masked in the journal and the live stream like research-agent's own, and the export tools build their UBI client from it; without it, `export_instruments` and `export_prices` answer that market data is not available. This machine names `~/Projects/tradingmachine/.env`; a leading `~` stands for your home folder. |
| `mcp_servers_file` | `"mcp_servers.json"` | The MCP servers every Research Analyst can use, as [described below](#mcp_serversjson) |

### [gateway]

These settings choose where the gateway listens and which pages may call it.

| Setting | Default | Meaning |
|---|---|---|
| `host` | `"127.0.0.1"` | The address to listen on; 127.0.0.1 keeps it reachable from this machine only |
| `port` | `8140` | The port of the web page, the API and the event stream |
| `frontend_directory` | `"frontend/dist"` | The built web page |
| `allowed_origins` | `[]` | Other web origins whose pages may call the API; `["https://localhost"]` on this machine lets the [Android app](../using/android-app.md) call it |

### [research_analysts]

This table holds the defaults for Research Analysts and the settings that decide how they run. The Research Analysts themselves are not listed here: each one has its own record, `workspace/research_analysts/<name>/research_analyst.toml`, which the gateway writes when you create the Research Analyst, as [Creating a Research Analyst](../research_analysts/index.md#creating-a-research-analyst) describes. Changing a default therefore affects only Research Analysts created afterwards.

| Setting | Default | Meaning |
|---|---|---|
| `backend_order` | `[]` | The models a new Research Analyst may use, most preferred first; `["claude", "deepseek", "qwen", "gemma"]` on this machine |
| `heartbeat_minutes` | none | A new Research Analyst's minutes between heartbeats, from 1 to 240; each heartbeat is a model turn, so it is off unless set |
| `rollover_time` | `"23:30"` | A new Research Analyst's India time each day when its session is summarised and a new one starts |
| `first_research_analyst` | `"general"` | The Research Analyst created when the workspace has none |
| `sleep_after_minutes` | `30` | How long a Research Analyst may sit idle before it stops its model processes and shows as sleeping; its next message or scheduled job wakes it and resumes the same conversation. `0` keeps every Research Analyst awake. |
| `maximum_running` | none | The most Research Analysts that may run a model turn at the same time; a turn beyond the limit waits, and its Research Analyst shows as waiting. Unset means no limit |
| `planning_model` | none | The model for a project's planning stages, given to each backend that offers it; unset keeps each backend's configured model, as [Projects and stages](../research_analysts/projects.md#models-per-stage) explains |
| `coding_model` | none | The model for a project's coding stages; this machine sets `claude-sonnet-5-5` |
| `upkeep_schedule` | `0 9 2 * *` | When the monthly upkeep job runs for a project in the Upkeep stage, as a cron expression in India time; the default is 09:00 on the 2nd of each month |

### The Research Analyst record, research_analyst.toml

Each Research Analyst's own settings live in `workspace/research_analysts/<name>/research_analyst.toml`. The gateway writes this file when the Research Analyst is created, retired or restored, and you can also edit it by hand; the gateway reads it when it starts. The table below lists its keys.

| Key | Meaning |
|---|---|
| `name` | The Research Analyst's name, which must match its folder: lower-case letters, digits, hyphens and underscores, starting with a letter, at most 200 characters |
| `project` | What the Research Analyst works on, in a sentence or two |
| `source` | The paper, link or title the project starts from, or an empty string |
| `created_at` | When the Research Analyst was created, in India time; empty for general, which existed before records did |
| `retired` | Whether the Research Analyst is retired; a retired Research Analyst keeps its files but does not run |
| `backend_order` | The models the Research Analyst may use, most preferred first; empty means commands only |
| `heartbeat_minutes` | Minutes between heartbeats, from 1 to 240, or left out for none |
| `rollover_time` | The India time each day when the session is summarised and a new one starts |
| `scheduled_checks` | India times each day when the Research Analyst is woken to do what its Persona.md says for that time |
| `stage` | The project's stage by its short name, such as `adapt`; left out for general, which has no project |
| `stage_started_at` | When the project entered its stage, in India time |
| `tradeable` | Whether the paper can become a trading or investment strategy, as the Research Analyst decided at the Adapt to India stage; `false` makes the project skip Hand-off, and it is left out until the Research Analyst decides |

The record of general on this machine is shown below.

```toml
name = "general"
project = "None of its own. This is the general research_analyst, for trying research-agent out, answering research questions, and planning new projects before each gets an research_analyst of its own."
source = ""
created_at = ""
retired = false
backend_order = ["claude", "deepseek", "qwen", "gemma"]
rollover_time = "23:30"
scheduled_checks = []
```

### [backends.<name>]

One table per model a Research Analyst can use. [Models](../agent/models.md) shows the five on this machine.

| Setting | Default | Meaning |
|---|---|---|
| `kind` | required | `"claude_code"`, `"deepseek"`, `"ollama"` or `"openai_compatible"` |
| `base_url` | none | The server's address, needed by every kind except claude_code |
| `model` | required | The model's name on its server, such as `"opus"` or `"deepseek-v4-pro"` |
| `context_window` | required | How many tokens of context the model is given |
| `thinking` | `true` | Whether the model reasons before answering, where it can |
| `effort` | Claude Code's default | For claude_code, how hard Claude thinks: `"low"`, `"medium"`, `"high"`, `"xhigh"` or `"max"` |
| `api_key_variable` | `RESEARCH_AGENT_OPENAI_API_KEY` | The `.env` entry holding this backend's key, such as `"DEEPSEEK_API_KEY"` |
| `vision` | `true` | Whether the model can read pictures; when false, pictures are left out and the model is told so |
| `other_models` | `[]` | Other models of the same provider that the chat page's model menu offers, such as `"claude-haiku-5-5"` |
| `rupees_per_million_prompt_tokens`, `rupees_per_million_completion_tokens` | none | Prices, so `/usage` can show costs |
| `usd_per_million_cache_hit_tokens`, `usd_per_million_cache_miss_tokens`, `usd_per_million_completion_tokens` | none | For deepseek, the peak-hour prices in dollars, split by whether DeepSeek's cache held the prompt |
| `peak_hours_utc` | `[]` | For deepseek, the weekday periods charged at peak prices, such as `"01:00-04:00"`, in UTC |
| `off_peak_price_factor` | `1.0` | For deepseek, what off-peak prices are as a share of peak prices, such as `0.5` |

### [agent]

These settings limit each turn and choose when a conversation is compressed.

| Setting | Default | Meaning |
|---|---|---|
| `maximum_rounds` | `20` | The most model calls in one turn |
| `maximum_identical_tool_calls` | `3` | How often one tool may be called with the same arguments in a turn |
| `tool_timeout_seconds` | `60` | How long one tool call may run |
| `compression_threshold` | `0.7` | The share of the context window at which, before the next turn, the Research Analyst saves what matters and its conversation is summarised |
| `emergency_compression_threshold` | `0.85` | The share at which a conversation is compressed in the middle of a long turn |

### [sandbox]

These settings shape the Research Analysts' bash sandbox.

| Setting | Default | Meaning |
|---|---|---|
| `command_timeout_seconds` | `120` | How long one bash command may run |
| `maximum_output_characters` | `20000` | How much of a command's output the model sees |
| `hidden_paths` | the credential folders, the projects' key folders under `~/.config` (research-agent's, data-and-analytics', trading-agent's, moksha's and moksha-linux's), every `.env` under `~/Projects`, UBI's folder and Docker's socket | Replaced by empty ones inside the sandbox |
| `passed_environment` | `[]` | Environment variables passed into the sandbox, which otherwise starts empty |

### [workbench]

These settings name the author of the commits Research Analysts make in their project folders. Inside the sandbox `HOME` is the Research Analyst's scratch folder, so git cannot read your own `~/.gitconfig`; the gateway passes these values into every sandbox and every long job as `GIT_AUTHOR_NAME`, `GIT_COMMITTER_NAME`, `GIT_AUTHOR_EMAIL` and `GIT_COMMITTER_EMAIL`. When both are set, the Research Analysts' instructions also say that a plain `git commit` already uses them. [The workbench](../agent/workbench.md#the-git-author) explains more.

| Setting | Default | Meaning |
|---|---|---|
| `git_author_name` | `""` | The name on the Research Analysts' commits; `"Pramod Athani"` on this machine. Empty sets nothing, and leaves the author to each repository |
| `git_author_email` | `""` | The email on those commits; `"pramod.athani@gmail.com"` on this machine |

A variable of the same name listed in `[sandbox] passed_environment` takes precedence over these values.

### [web], [browser], [skills]

These settings tune web search, the browser and the skill curator.

| Setting | Default | Meaning |
|---|---|---|
| `web.searxng_base_url` | `"http://127.0.0.1:5001"` | The local search server |
| `web.search_result_limit` | `8` | The most results one search returns |
| `web.fetch_timeout_seconds` | `20` | How long fetching one page may take |
| `web.maximum_page_characters` | `15000` | How much of a page the model sees |
| `browser.headless` | `true` | Turn it off to watch a Research Analyst browse |
| `browser.navigation_timeout_seconds` | `30` | How long opening a page may take |
| `browser.maximum_elements` | `150` | The most clickable elements in one snapshot |
| `browser.maximum_text_characters` | `8000` | How much visible text one snapshot returns |
| `skills.archive_after_days` | `30` | Days a Research Analyst's own skill may go unused before the curator archives it |

### [telegram]

These settings control the Telegram channel, which is switched on on this machine.

| Setting | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Whether the gateway talks to Telegram; it also needs `RESEARCH_AGENT_TELEGRAM_BOT_TOKEN`. `true` on this machine, with research-agent's own bot |
| `default_research_analyst` | `"general"` | The Research Analyst a paired chat talks to until it chooses another with `/research_analyst`, or creates one with `/create` |
| `notifications` | all six kinds | What is pushed to your phone; see [Telegram](../telegram_setup.md#7-choose-what-is-pushed-to-you) |
| `poll_seconds` | `30` | How long one request to Telegram waits for a message |

### [push]

These settings are for notifications to the [Android app](../using/android-app.md#notifications).

| Setting | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Whether the gateway sends notifications through Firebase; it also needs `RESEARCH_AGENT_FIREBASE_SERVICE_ACCOUNT_FILE`. `true` on this machine, where research-agent is a second Android app in the existing Firebase project |
| `notifications` | all six kinds | What is pushed to every registered phone: Telegram's kinds without `daily_summaries`, plus `requests` |

### [publishing]

These settings say where finished studies go, as [Publishing, hand-off and test orders](../research_analysts/publishing.md) explains.

| Setting | Default | Meaning |
|---|---|---|
| `github_owner` | `pramodathani` | The GitHub account study repositories are created under |
| `github_command` | `gh` | The gh program, run by the gateway with your own login |
| `trading_agent_command` | none | trading-agent's program, whose `packages install` installs a hand-off package; this machine names `~/Projects/trading-agent/bin/trading-agent`; a leading `~` stands for your home folder |

### [website]

These settings describe your own website, where published studies are served from this machine, as [Your website](../research_analysts/website.md) explains.

| Setting | Default | Meaning |
|---|---|---|
| `domain` | `tradingmachine.co.in` | The domain the website answers on; each study is at `https://<domain>/papers/<study>/` |
| `title` | `Research papers` | The heading of the home page that lists every study |
| `author` | `Pramod Athani` | The name in the home page's top bar |
| `profile_links` | none | Your profiles, each a `[[website.profile_links]]` table with a `name` and an `https://` `address`, shown as links under the heading in the order written; this machine lists GitHub, LinkedIn, ORCID and SSRN |
| `state_directory` | `~/.local/state/research-agent/website` | The web server's certificates, the visitor log and the visitor report, hidden from the sandbox |
| `local_address` | `192.168.1.2` | The home network address the web server listens on, and that the router forwards ports 80 and 443 to |

`docker-compose.yml` reads the domain and the address from `RESEARCH_AGENT_WEBSITE_DOMAIN` and `RESEARCH_AGENT_WEBSITE_ADDRESS` in `.env` when they are set, and otherwise uses the same defaults, so change both places together.

### [test_orders]

These settings limit the real test orders the Research Analysts may place, each only after you approve it.

| Setting | Default | Meaning |
|---|---|---|
| `maximum_order_value` | `2000` | The most one order may be worth, in rupees, at its limit price or else the last price |
| `maximum_daily_value` | `5000` | The most all real test orders on one India day may be worth together, in rupees |

### [research_analyst_databases]

These settings say where the Research Analysts' own TimescaleDB, MongoDB and ChromaDB listen, as [The Research Analysts' databases](../agent/databases.md) describes. The writer's passwords are in `.env`, not here.

| Setting | Default | Meaning |
|---|---|---|
| `enabled` | `true` | Whether every sandbox is given the three database addresses |
| `host` | `"127.0.0.1"` | The address the three containers listen on |
| `timescaledb_port` | `5005` | TimescaleDB's port |
| `mongodb_port` | `5003` | MongoDB's port |
| `chromadb_port` | `5004` | ChromaDB's port |
| `database_name` | `"research_analysts"` | The TimescaleDB database and the MongoDB database the writer owns; it must match `docker-compose.yml` |
| `writer_username` | `"research_analyst_writer"` | The limited login the Research Analysts' code connects as; it must match `docker-compose.yml` |

### [approvals]

These settings choose which of the Research Analysts' actions wait for your permission, as [Questions, plans and permissions](../using/questions-and-permissions.md#permission-prompts) explains.

| Setting | Default | Meaning |
|---|---|---|
| `tools` | `[]` | The tools whose every call by a Research Analyst or a subagent waits for your permission; empty on this machine |
| `expiry_minutes` | `5` | How long a permission request stays open before it lapses and the action is not run, from 1 to 1440 |
| `publishing_expiry_minutes` | `60` | How long a request from the GitHub tools or `install_into_trading_agent` stays open; a real test order keeps `expiry_minutes`, because its price goes stale |

The house rules for research are not here. They live in `workspace/shared/ResearchRules.md`, described in [Your files](../research_analysts/your-files.md), so the Research Analysts read them as part of their instructions.

## mcp_servers.json

This file names the MCP servers every Research Analyst can use, in the `"mcpServers"` format of Claude Code and Claude Desktop, as [Extensions](../agent/extensions.md#mcp-servers) explains. The table below lists the keys of one server's entry.

| Key | Meaning |
|---|---|
| `type` | `"stdio"` for a program the gateway starts, or `"http"` for a server at an address |
| `command`, `args`, `cwd` | For stdio, the program, its arguments and the folder to start it in |
| `env` | For stdio, the environment variables it gets besides a few safe ones such as `PATH` and `HOME`; `${NAME}` is replaced from the gateway's environment |
| `url`, `headers` | For http, the endpoint and the headers sent with every request |
| `disabled_tools` | Tools of the server that the Research Analysts are not given, such as the tradingmachine server's `get_portfolio` and `get_order_book`; this key is research-agent's own and is not part of Claude Code's format |

On this machine the file names one server, tradingmachine, whose entry [Extensions](../agent/extensions.md#the-tradingmachine-server) shows.
