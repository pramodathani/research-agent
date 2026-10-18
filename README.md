# research-agent

research-agent is an always-on harness of AI research analysts. Each analyst studies a piece of published quantitative-finance research, works out what has to change for Indian markets, and recreates the study with tested Python code, using the `tradingmachine` library and UBI for Indian market data. It is meant to replace running Claude Code by hand for paper-reproduction work such as the Jegadeesh and Titman (1993) momentum study in `~/Projects/research`. The analysts think with Claude through the Max subscription, with DeepSeek when Claude is unavailable, and with Gemma and Qwen on Ollama. research-agent does not trade.

It started on 18 October 2026 as a copy of trading-agent with the trading taken out. The phases of its plan are described in the [research-agent plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc).

## Where it stands

research-agent is at Phase 0 of the plan: a working research gateway with one analyst, `general`, for questions and planning. The table below lists what is in place today.

| Part | State today |
|---|---|
| The gateway | The systemd user service `research-agent.service`, serving <http://127.0.0.1:8140> |
| Analysts | One, `general` |
| House rules | `workspace/shared/ResearchRules.md` |
| Starter subagents | `paper_reader`, `literature_scout` and `data_scout`, in `workspace/shared/agents/` |
| Web search | research-agent's own SearXNG on port 5001, from this repository's `docker-compose.yml` |
| Telegram and phone notifications | Switched off until research-agent has its own Telegram bot and Firebase app |

## Using it

The table below says where to find each way of reaching the analysts and their instructions.

| What | Where |
|---|---|
| Web page | <http://127.0.0.1:8140>, with the token from `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env` |
| Terminal program | `bin/research-agent` with no subcommand |
| The documentation site | `.venv/bin/mkdocs serve -a 127.0.0.1:8150`, then <http://127.0.0.1:8150/research-agent/> |
| Telegram, once research-agent has its own bot | See `docs/telegram_setup.md` |
| Your instructions to the analysts | `workspace/shared/Agents.md`, `User.md`, `ResearchRules.md`, and each analyst's `Persona.md`, editable on the Files page |

## Commands

The table below lists the commands for everyday tasks.

| Task | Command |
|---|---|
| Start the search server | `docker compose up -d` |
| Is everything in place? | `bin/research-agent doctor` |
| Run the gateway by hand | `bin/research-agent serve` (the service normally runs it) |
| The service | `systemctl --user status research-agent`, `restart`, `stop`; log with `journalctl --user -u research-agent -f` |
| Install the service on a new machine | `systemctl --user link $PWD/deploy/research-agent.service && systemctl --user enable --now research-agent` |
| Message an analyst from a terminal | `bin/research-agent send --analyst general "Summarise what Jegadeesh and Titman (1993) tested."` |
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
├── src/research_agent/       the gateway, analysts, backends, tools, scheduling, channels
├── frontend/                 the web page (React and Vite), served from frontend/dist, and the Android app
├── workspace/                your files and the analysts' memory, journals and sessions
├── deploy/                   the systemd unit and SearXNG's settings
├── docker-compose.yml        research-agent's own SearXNG, on port 5001
├── docs/                     the documentation site
└── tests/
```

The reasoning behind each source file is in `.claude/notes/`, one note per file.
