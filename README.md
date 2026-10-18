# research-agent

An always-on, multi-analyst AI research agent on the `tradingmachine` library and UBI. Four analysts (general, intraday, scalper and positional) each run their own agent with their own persona, models, schedule and memory, and every order from every analyst goes through one risk engine that enforces the hard limits in `workspace/shared/TradingRules.md`. Models are Claude through the Max subscription, and Gemma and Qwen on Ollama, with automatic fallback.

## Using it

| What | Where |
|---|---|
| Web page | <http://127.0.0.1:8140>, with the token from `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env` |
| Telegram | See `docs/telegram_setup.md` |
| Going live | See `docs/going_live.md` |
| The documentation site | `.venv/bin/mkdocs serve -a 127.0.0.1:8150`, then <http://127.0.0.1:8150/research-agent/> |
| Your instructions to the analysts | `workspace/shared/Agents.md`, `User.md`, `TradingRules.md`, and each analyst's `Persona.md`, editable on the Files page |

## Commands

| Task | Command |
|---|---|
| Is everything in place? | `bin/research-agent doctor` |
| Ready to trade live? | `bin/research-agent preflight` |
| Run the gateway by hand | `bin/research-agent serve` (the service normally runs it) |
| The service | `systemctl --user status research-agent`, `restart`, `stop`; log with `journalctl --user -u research-agent -f` |
| Install the service on a new machine | `systemctl --user link $PWD/deploy/research-agent.service && systemctl --user enable --now research-agent` |
| Message an analyst from a terminal | `bin/research-agent send --analyst intraday "What is your plan?"` |
| Proposals, checkpoints, skills | `bin/research-agent proposals list`, `checkpoints list`, `skills list` |
| Packages and their apps | `bin/research-agent packages install <folder>`, `apps list` |
| Telegram pairing | `bin/research-agent pairing list`, `approve <code>`, `revoke <chat id>` |
| Tests | `.venv/bin/pytest` |
| Lint and format | `.venv/bin/ruff check . && .venv/bin/ruff format --check .` |
| Build the web page | `source ~/.nvm/nvm.sh && cd frontend && npm run build` |

## Layout

```text
research-agent/
├── bin/research-agent        the command
├── src/research_agent/       the gateway, analysts, backends, tools, risk engine, scheduling, channels
├── frontend/                the web page (React and Vite), served from frontend/dist
├── workspace/               your files and the analysts' memory, journals and sessions
├── packages/                package sources, such as packages/sridhara
├── deploy/                  the systemd unit and SearXNG
├── docs/                    the Telegram and going-live guides
└── tests/
```

The reasoning behind each source file is in `.claude/notes/`, one note per file.
