# research-agent

[![Watch the video](https://img.youtube.com/vi/nxBrwmvDFls/hqdefault.jpg)](https://www.youtube.com/watch?v=nxBrwmvDFls)

research-agent is an always-on harness of AI Research Analysts. Each Research Analyst studies a piece of published quantitative-finance research, works out what has to change for Indian markets, and recreates the study with tested Python code, using the `tradingmachine` library and UBI for Indian market data. It is meant to replace running Claude Code by hand for paper-reproduction work such as the Jegadeesh and Titman (1993) momentum study the user first recreated that way. The Research Analysts think with Claude through the Max subscription, with DeepSeek when Claude is unavailable, and with Gemma and Qwen on Ollama. research-agent does not trade.

It started on 18 October 2026 as a copy of trading-agent with the trading taken out. The phases of its plan are described in the [research-agent plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc).

## Where it stands

research-agent has finished all seven phases of the plan. Phase 1 made Research Analysts something you create for each research project while the gateway runs; each introduces itself and waits for your go-ahead, and the general Research Analyst stays for questions and planning. Phase 2 gave each Research Analyst a writable project folder for its study, commits under your name, long jobs that outlive the gateway, code search, and pictures of its own charts and pages. Phase 3 gave the Research Analysts tools for reading and searching papers, Indian market data from UBI through exports to files, and a shared register of what tradingmachine lacks. Phase 4 added a shared backtesting engine, the `run_backtest` tool and the `backtest_reviewer` subagent; since 29 October 2026 the engine is the `data_and_analytics.backtesting` package of `~/Projects/data-and-analytics`. Phase 5 gave every project ten stages with three approval gates, and four starter skills. Phase 6 added site previews, GitHub publishing, the trading-agent hand-off and test orders, each outward action approved by you every time. Phase 7, the pilot, ran on 18 and 19 October 2026: one Research Analyst redid Jegadeesh and Titman (1993) from the PDF and another recreated a new paper, Frazzini and Pedersen's Betting Against Beta (2014), each through to a published study and a trading-agent hand-off. On 31 October 2026 the user deleted the pilots and their studies, so research-agent now starts with only the general Research Analyst and no research projects. The same day brought four changes: every agent is called a Research Analyst, in the code as well as the text; the Research Analysts got their own databases; study repositories are named `Research-Paper-<Title>`; and a paper that can be traded gets a strategy brief for trading-agent, while one that cannot skips the Hand-off stage. The table below lists what is in place today.

| Part | State today |
|---|---|
| The gateway | The systemd user service `research-agent.service`, serving <http://127.0.0.1:8140> |
| Research Analysts | Only `general` today, plus one per project that you create from the web page's Research Analysts page, `bin/research-agent research-analysts new`, Telegram's `/create` or `POST /api/research-analysts`; each is kept in `workspace/research_analysts/<name>/research_analyst.toml`, can be retired and restored, and sleeps after 30 idle minutes |
| Project folders | `workspace/projects/<name>/`, one per Research Analyst, where its study's own git repository lives; git ignores the folder, and the Research Analysts' commits are authored by `[workbench]` in `research_agent.toml` |
| Long jobs | `job_start` runs a download, backtest grid or preview server as a systemd user unit that survives a gateway restart, is stopped after a day, and wakes the Research Analyst when it ends; `systemctl --user list-units 'research-agent-job-*'` lists the running ones |
| Papers | `read_paper`, `view_paper_page` and `search_papers`; reading needs `pdftotext` and `pdftoppm` from `poppler-utils` |
| Market data | `export_instruments` and `export_prices` save UBI data as Parquet or CSV, using `tradingmachine_environment_file`; the tradingmachine MCP server was removed on 29 October 2026, when its project was deleted |
| Gaps in tradingmachine | `workspace/shared/tradingmachine_gaps.md`, written from a template the first time the gateway starts and ignored by git; Research Analysts add rows with `record_gap` |
| House rules | `workspace/shared/ResearchRules.md` |
| Projects | Ten stages from Intake to Upkeep, with gates at the India plan, publishing and the hand-off, shown on the Projects page; a paper that cannot become a trading or investment strategy skips the Hand-off stage |
| Backtesting | The `data_and_analytics.backtesting` package of `~/Projects/data-and-analytics`, installed with `--no-deps`; `run_backtest` runs it in the Research Analyst's sandbox |
| Starter subagents | `paper_reader`, `literature_scout`, `data_scout` and `backtest_reviewer`, in `workspace/shared/agents/` |
| Starter skills | `study-template`, `nse-market-data`, `companion-site`, `author-identity`, `trading-agent-handoff` and `research-analyst-databases`, each standing on its own without an example study |
| Outputs | Site previews; GitHub repositories named `Research-Paper-<Title>`, private until the Publish gate; trading-agent hand-off packages with a strategy brief in Markdown and HTML; and test orders, each sent only on your approval |
| Web search | research-agent's own SearXNG on port 5001, from this repository's `docker-compose.yml` |
| The Research Analysts' databases | Their own TimescaleDB, MongoDB and ChromaDB on ports 5005, 5003 and 5004, from this repository's `docker-compose.yml`, for each study's data, findings and results; every sandbox gets their addresses, logging in as `research_analyst_writer`, and the `research-analyst-databases` skill says which to use for what (`docs/agent/databases.md`) |
| Telegram and phone notifications | Switched on: Telegram uses research-agent's own bot, @pramod_research_agent_bot (`docs/telegram_setup.md`), and notifications reach the Android app through research-agent's own entry in the existing Firebase project (`docs/using/android-app.md`) |

## Using it

The table below says where to find each way of reaching the Research Analysts and their instructions.

| What | Where |
|---|---|
| Web page | <http://127.0.0.1:8140>, with the token from `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env` |
| Terminal program | `bin/research-agent` with no subcommand |
| The documentation site | `.venv/bin/mkdocs serve -a 127.0.0.1:8150`, then <http://127.0.0.1:8150/research-agent/> |
| Telegram | @pramod_research_agent_bot, once your chat is paired; see `docs/telegram_setup.md` |
| Your instructions to the Research Analysts | `workspace/shared/Agents.md`, `User.md`, `ResearchRules.md`, and each Research Analyst's `Persona.md`, editable on the Files page |

## Commands

The table below lists the commands for everyday tasks.

| Task | Command |
|---|---|
| Start the search server | `docker compose up -d` |
| Is everything in place? | `bin/research-agent doctor` |
| Run the gateway by hand | `bin/research-agent serve` (the service normally runs it) |
| The service | `systemctl --user status research-agent`, `restart`, `stop`; log with `journalctl --user -u research-agent -f` |
| Install the service on a new machine | `systemctl --user link $PWD/deploy/research-agent.service && systemctl --user enable --now research-agent` |
| Create, list, retire and restore Research Analysts | `bin/research-agent research-analysts new momentum --project "Recreate Jegadeesh and Titman (1993) momentum for NSE shares"`, `research-analysts list`, `research-analysts retire NAME`, `research-analysts restore NAME` |
| Message a Research Analyst from a terminal | `bin/research-agent send --research-analyst general "Summarise what Jegadeesh and Titman (1993) tested."` |
| Proposals, checkpoints, skills | `bin/research-agent proposals list`, `checkpoints list`, `skills list` |
| Packages and their apps | `bin/research-agent packages install <folder>`, `apps list` |
| Telegram pairing | `bin/research-agent pairing list`, `approve <code>`, `revoke <chat id>` |
| Tests | `.venv/bin/pytest` |
| Lint and format | `.venv/bin/ruff check . && .venv/bin/ruff format --check .` |
| Build the web page | `source ~/.nvm/nvm.sh && cd frontend && npm run build` |

## Layout

The tree below shows the top level of the repository.

```text
research-agent/
├── bin/research-agent        the command
├── src/research_agent/       the gateway, research_analysts, backends, tools, scheduling, channels
├── frontend/                 the web page (React and Vite), served from frontend/dist, and the Android app
├── workspace/                your files and the research_analysts' memory, journals and sessions; of the research_analysts' folders, git tracks only general's
│   ├── shared/               your files, and the gaps register tradingmachine_gaps.md, which git ignores
│   └── projects/             one project folder per research_analyst, holding its study's own repository; ignored by git
├── deploy/                   the systemd unit and SearXNG's settings
├── docker-compose.yml        research-agent's own SearXNG, on port 5001
├── docs/                     the documentation site
└── tests/
```

The reasoning behind each source file is in `.claude/notes/`, one note per file.
