# Installation

research-agent is a Python 3.14 project with a React web page. The table below lists what it needs on the machine, and what each piece is for.

| Needed | What for | Check |
|---|---|---|
| Python 3.14 | The gateway and the Research Analysts | `python3.14 --version` |
| The `data-and-analytics` project beside this one | The shared backtesting engine, its `data_and_analytics.backtesting` package | `ls ../data-and-analytics` |
| UBI on 127.0.0.1:8080 and the `tradingmachine` project beside this one | Indian market data for the studies | UBI's own documentation |
| Ollama with `gemma4:31b` and `qwen3.8:27b` | The local models | `ollama list` |
| Claude Code and a Max subscription | The Claude backend | `claude --version` |
| `bwrap` (bubblewrap) | The Research Analysts' bash sandbox | `bwrap --version` |
| Google Chrome | The Research Analysts' browser | `google-chrome --version` |
| Node.js through nvm | Building the web page | `source ~/.nvm/nvm.sh && node --version` |
| Docker | The local SearXNG search server | `docker compose ps` |

## The Python environment

From the project folder, create the virtual environment and install the project with its development and documentation extras:

```bash
python3.14 -m venv .venv
.venv/bin/pip install -e ../tradingmachine
.venv/bin/pip install -e ../data-and-analytics --no-deps
.venv/bin/pip install -e ".[development,docs]"
```

`--no-deps` installs only data-and-analytics itself: its backtesting package needs numpy, pandas and statsmodels, which research-agent already has, and its other dependencies are for its own gateway.

The browser tools drive the installed Google Chrome through Playwright, so Playwright downloads no browser of its own.

## The Claude token

Claude is used through your Max subscription, never through the API. Create a one-year subscription token once, and keep it in `.env` as `RESEARCH_AGENT_CLAUDE_CODE_OAUTH_TOKEN`:

```bash
claude setup-token
```

!!! danger "Never set ANTHROPIC_API_KEY"
    If `ANTHROPIC_API_KEY` is set, Claude Code bills the API instead of your subscription. The Claude backend removes it from the environment of every Claude Code process it starts, and the doctor fails if it is set.

## The DeepSeek key

DeepSeek is the second model of every Research Analyst, after Claude. It is paid per token, so it needs an API key from the DeepSeek platform, kept in `.env`:

```text
DEEPSEEK_API_KEY=sk-...
```

Without the key, the Research Analysts skip DeepSeek and fall back from Claude straight to Qwen.

## Web search

The `web_search` tool asks a local SearXNG server. research-agent runs its own instance, beside trading-agent's, and the project's `docker-compose.yml` starts it on port 5001. The server needs `RESEARCH_AGENT_SEARXNG_SECRET` in `.env` first, and then it is started from the project folder:

```bash
docker compose up -d
```

## The web page

The gateway serves the built page from `frontend/dist`, so build it once after installing and again after changing it:

```bash
source ~/.nvm/nvm.sh && cd frontend && npm install && npm run build
```

Next, fill in the [configuration](configuration.md).
