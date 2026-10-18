# Configuration

research-agent reads two files from the project folder. `research_agent.toml` holds the settings and can be committed to git. `.env` holds the secrets and never leaves this machine. A typing mistake in either is reported by name when the program starts, because every value is checked against its type and range.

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

## research_agent.toml

### The top level

These settings stand at the top of the file, before any table.

| Setting | Default | Meaning |
|---|---|---|
| `workspace_directory` | `"workspace"` | Your files and the analysts' memory, journals and sessions |
| `tradingmachine_environment_file` | none | tradingmachine's `.env`; when it is given, the secrets in it are masked in the journal and the live stream like research-agent's own. This machine names `/home/pramod/Projects/tradingmachine/.env` |
| `mcp_servers_file` | `"mcp_servers.json"` | The MCP servers every analyst can use |

### [gateway]

These settings choose where the gateway listens and which pages may call it.

| Setting | Default | Meaning |
|---|---|---|
| `host` | `"127.0.0.1"` | The address to listen on; 127.0.0.1 keeps it reachable from this machine only |
| `port` | `8140` | The port of the web page, the API and the event stream |
| `frontend_directory` | `"frontend/dist"` | The built web page |
| `allowed_origins` | `[]` | Other web origins whose pages may call the API; `["https://localhost"]` on this machine lets the [Android app](../using/android-app.md) call it |

### [[analysts]]

One table per analyst. This machine has one analyst, `general`, described in the [analysts section](../analysts/index.md).

| Setting | Default | Meaning |
|---|---|---|
| `name` | required | Used in folder names, the API and the web page; lower-case letters, digits and underscores |
| `enabled` | `true` | Whether the analyst starts with the gateway |
| `backend_order` | `[]` | The models the analyst may use, most preferred first; empty means commands only |
| `heartbeat_minutes` | none | Minutes between heartbeats, from 1 to 240; each heartbeat is a model turn, so it is off unless set |
| `rollover_time` | `"23:30"` | The India time each day when the session is summarised and a new one starts |
| `scheduled_checks` | `[]` | India times each day when the analyst is woken to do what its Persona.md says for that time |

### [backends.<name>]

One table per model an analyst can use. [Models](../agent/models.md) shows the five on this machine.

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
| `compression_threshold` | `0.7` | The share of the context window at which, before the next turn, the analyst saves what matters and its conversation is summarised |
| `emergency_compression_threshold` | `0.85` | The share at which a conversation is compressed in the middle of a long turn |

### [sandbox]

These settings shape the analysts' bash sandbox.

| Setting | Default | Meaning |
|---|---|---|
| `command_timeout_seconds` | `120` | How long one bash command may run |
| `maximum_output_characters` | `20000` | How much of a command's output the model sees |
| `hidden_paths` | the credential folders, every `.env` under `~/Projects`, UBI's folder and Docker's socket | Replaced by empty ones inside the sandbox |
| `passed_environment` | `[]` | Environment variables passed into the sandbox, which otherwise starts empty |

### [web], [browser], [skills]

These settings tune web search, the browser and the skill curator.

| Setting | Default | Meaning |
|---|---|---|
| `web.searxng_base_url` | `"http://127.0.0.1:5001"` | The local search server |
| `web.search_result_limit` | `8` | The most results one search returns |
| `web.fetch_timeout_seconds` | `20` | How long fetching one page may take |
| `web.maximum_page_characters` | `15000` | How much of a page the model sees |
| `browser.headless` | `true` | Turn it off to watch an analyst browse |
| `browser.navigation_timeout_seconds` | `30` | How long opening a page may take |
| `browser.maximum_elements` | `150` | The most clickable elements in one snapshot |
| `browser.maximum_text_characters` | `8000` | How much visible text one snapshot returns |
| `skills.archive_after_days` | `30` | Days an analyst's own skill may go unused before the curator archives it |

### [telegram]

These settings control the Telegram channel, which is switched off on this machine.

| Setting | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Whether the gateway talks to Telegram; it also needs `RESEARCH_AGENT_TELEGRAM_BOT_TOKEN`. `false` on this machine until research-agent has its own bot |
| `default_analyst` | the first analyst | The analyst a paired chat talks to at first; `"general"` on this machine |
| `notifications` | all six kinds | What is pushed to your phone; see [Telegram](../telegram_setup.md#7-choose-what-is-pushed-to-you) |
| `poll_seconds` | `30` | How long one request to Telegram waits for a message |

### [push]

These settings are for notifications to the [Android app](../using/android-app.md#notifications).

| Setting | Default | Meaning |
|---|---|---|
| `enabled` | `false` | Whether the gateway sends notifications through Firebase; it also needs `RESEARCH_AGENT_FIREBASE_SERVICE_ACCOUNT_FILE`. `false` on this machine until research-agent has its own Firebase app |
| `notifications` | all six kinds | What is pushed to every registered phone: Telegram's kinds without `daily_summaries`, plus `requests` |

### [approvals]

These settings choose which of the analysts' actions wait for your permission, as [Questions, plans and permissions](../using/questions-and-permissions.md#permission-prompts) explains.

| Setting | Default | Meaning |
|---|---|---|
| `tools` | `[]` | The tools whose every call by an analyst or a subagent waits for your permission; empty on this machine |
| `expiry_minutes` | `5` | How long a permission request stays open before it lapses and the action is not run, from 1 to 1440 |

The house rules for research are not here. They live in `workspace/shared/ResearchRules.md`, described in [Your files](../analysts/your-files.md), so the analysts read them as part of their instructions.
