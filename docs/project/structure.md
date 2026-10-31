# Repository structure

The tree below shows the top level of the repository and what each part holds.

```text
research-agent/
├── bin/research-agent          the command; with no subcommand, the terminal program
├── src/research_agent/         the gateway and everything it runs
├── frontend/                  the web page: React 19, TypeScript, Vite 8
│   └── android/               the Android app around it (Capacitor 8)
├── workspace/                 your files and the research_analysts' memory, journals and sessions
│   ├── shared/tradingmachine_gaps.md   the shared register of what tradingmachine lacks; ignored by git
│   └── projects/              one project folder per research_analyst, for its study's own repository; ignored by git
├── deploy/                    the systemd unit, and SearXNG's settings
├── docker-compose.yml         research-agent's own SearXNG, on port 5001
├── docs/                      this site's pages
├── scripts/                   the API reference generator for this site
├── tests/                     the pytest suite
├── research_agent.toml         the settings
├── mcp_servers.json           the MCP servers
├── mkdocs.yml                 this site's configuration
└── .claude/notes/             one note per source file, with the reasoning behind it
```

## The source packages

The table below lists the packages under `src/research_agent/` and what each holds.

| Package | What it holds |
|---|---|
| `runtime` | The Research Analyst runtime, the base turn runner, the event bus, triggers, slash commands, the steering inbox and the turn slots that enforce `[research_analysts] maximum_running` |
| `research_analysts` | The Research Analyst store, which reads and writes each Research Analyst's `research_analyst.toml` and creates a new Research Analyst's folder and `Persona.md`; the Research Analyst registry, which builds, runs, creates, retires and restores Research Analysts while the gateway runs; and the ten project stages with the stage keeper, which moves projects, keeps their history and sets each stage's model |
| `agent` | The agent loop and its turn runner, the conversation, the prompt builder, context compression, the context-usage breakdown and the loop guard |
| `backends` | The Ollama, OpenAI-compatible, DeepSeek and Claude Code backends, and the model router |
| `tools` | The 61 tools, the tool-call executor, the bash sandbox, the file rules, the file walker shared by the search tools, the browser session and the address guard |
| `market_data` | The market data reader, the one place research-agent's own code reads UBI, through tradingmachine's client built from `tradingmachine_environment_file`, one request at a time; and the table file, which writes a pandas table as Parquet or CSV by the file's ending. The export tools use both |
| `jobs` | The Research Analysts' long jobs: the job runner, which starts and stops them as systemd user units, the job store, which keeps each Research Analyst's `jobs/jobs.json`, and the job watcher, which wakes a Research Analyst when a job ends |
| `requests` | The Research Analysts' questions, plans and permission requests, the permission gate, the standing permissions and the expiry watcher |
| `attachments` | The attachment store, the readers for PDF, Word, Excel and text, and the picture preparer |
| `memory` | Sessions, the session keeper, session search and checkpoints |
| `skills` | The skill library, writer, usage tracker, curator and importer |
| `subagents` | Subagent definitions, the runner and their toolbox |
| `extensions` | MCP, packages, hooks, the injection scanner and apps |
| `knowledge` | The full-text knowledge base |
| `scheduling` | Cron jobs and the scheduler, built-in jobs and command jobs |
| `journal` | The journal (`trade_journal.py`, a name kept from trading-agent), the journal reader, the usage tracker and the secret redactor |
| `channels` | Telegram: the API wrapper, pairing, commands, request buttons and notifications |
| `devices` | The Android app's notifications: the registered phones, the Firebase sender and the push channel |
| `gateway` | The FastAPI application, the access guard and the route groups |
| `configuration` | `research_agent.toml` and `.env` |
| `doctor` | The doctor and its checks |
| `client` | The subcommands that are not `serve`, and the client behind `send` and `-p` |
| `terminal` | The terminal program: the gateway client, the event stream, the chat transcript, the chat screen with its side panel and request dock, and one screen per page |
| `workspace` | The workspace layout, the templates (Agents.md, User.md, ResearchRules.md, Persona.md, Memory.md, the first-run interview, the four starter subagents, the six starter skills and the starting copy of the gaps register), proposals, and the gap register, which writes the live register from its template and appends `record_gap`'s numbered rows under a lock |

`application.py` holds the `Application` class that `__main__.py` runs, and `research_analyst_builder.py` builds each Research Analyst from its record. The [API reference](../reference/research_agent/index.md) has one page per module.
