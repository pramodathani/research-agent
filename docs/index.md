---
hide:
  - navigation
---

# research-agent

<div class="hero" markdown>

<p class="lead"><code>research-agent</code> is an always-on harness of AI <strong>Research Analysts</strong>. Each Research Analyst studies a piece of published quantitative-finance research, such as a paper from JSTOR, SSRN or arXiv, works out what has to change for Indian markets, and recreates the study with tested Python code. It is meant to replace running Claude Code by hand for this kind of work, as was done for the Jegadeesh and Titman (1993) momentum study before research-agent existed. The Research Analysts think with Claude through the Max subscription, with DeepSeek when Claude is unavailable, and with Gemma and Qwen on this machine, and they read Indian market data through <a href="https://pramodathani.github.io/tradingmachine/">tradingmachine</a> and the <a href="https://pramodathani.github.io/unified_broker_interface/">Unified Broker Interface</a> (UBI). research-agent does not trade.</p>

</div>

<figure class="diagram">
--8<-- "docs/assets/diagrams/research_analysts.svg"
<figcaption>The orange dots are your request reaching the general Research Analyst, the tasks it hands to its starter subagents, and the code it runs in its sandbox. The blue dots are the subagents' reports, the code's results and the Research Analyst's answer coming back to you.</figcaption>
</figure>

## Where it stands

research-agent started on 18 October 2026 as a copy of the trading-agent harness, with everything to do with trading taken out. The phases of its plan are described in the [research-agent plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc). It has finished all seven phases. Phase 1 made Research Analysts something you create for each research project while the gateway runs, from the web page, the terminal, Telegram or the API; the Research Analyst introduces itself and waits for your go-ahead, and the general Research Analyst stays for questions and planning. Phase 2 gave each Research Analyst what writing a study needs: a writable project folder, commits under your name, long jobs that outlive the gateway, code search, and pictures of its own charts and pages, as [The workbench](agent/workbench.md) describes. Phase 3 gave each Research Analyst tools for the first steps of a study: reading and searching papers, Indian market data from UBI through exports to Parquet or CSV files, and a shared register of what tradingmachine lacks, as [Research tools](agent/research-tools.md) describes. Phase 4 added a shared backtesting engine, first the brahmagupta project and since 29 October 2026 data-and-analytics' `data_and_analytics.backtesting` package, with Indian trading costs that reproduces the Jegadeesh and Titman India study's results, the `run_backtest` tool and the `backtest_reviewer` subagent, as [Backtesting](agent/backtesting.md) describes. Phase 5 gave every project ten stages with three approval gates, a Projects page, Opus for planning stages and Sonnet for coding stages, and the first starter skills, as [Projects and stages](research_analysts/projects.md) describes. Phase 6 added the ways a study leaves the machine: site previews, GitHub publishing, the trading-agent hand-off and test orders, each outward action approved by you every time, and a monthly upkeep job, as [Publishing, hand-off and test orders](research_analysts/publishing.md) describes. Phase 7, the pilot, ran on 18 and 19 October 2026: one Research Analyst redid Jegadeesh and Titman (1993) from the PDF and another recreated a new paper, Frazzini and Pedersen's Betting Against Beta (2014), each through to a published study and a trading-agent hand-off. On 31 October 2026 the user deleted the pilots and their studies, so research-agent now starts with only the general Research Analyst and no research projects. The same day brought four changes: every agent is called a Research Analyst, in the code as well as the text; the Research Analysts got their own databases; study repositories are named `Research-Paper-<Title>`; and a paper that can be traded gets a strategy brief for trading-agent, while one that cannot skips the Hand-off stage. The table below summarises what that means today.

| Part | State today |
|---|---|
| The gateway | Runs as the systemd user service `research-agent.service` on <http://127.0.0.1:8140> |
| Research Analysts | Only `general` today, plus one per research project that you create; each is kept in `workspace/research_analysts/<name>/research_analyst.toml`, can be retired and restored, and sleeps after 30 idle minutes, as [The Research Analysts](research_analysts/index.md#creating-a-research-analyst) describes |
| Project folders | `workspace/projects/<name>/`, one per Research Analyst, where its study's own git repository lives; the Research Analysts' commits carry the author named in `[workbench]` |
| Projects | Ten stages from Intake to Upkeep, with gates at the India plan, publishing and the hand-off; the Research Analyst finishes a stage with `complete_stage`, a gate becomes a card for you to approve, and the Projects page shows where each project stands; a paper that cannot become a trading or investment strategy skips Hand-off |
| Long jobs | Downloads, backtest grids and preview servers run as systemd user units that survive a gateway restart and wake the Research Analyst when they end |
| Papers | `read_paper` reads a PDF with page numbers, `view_paper_page` shows a page as a picture, and `search_papers` searches arXiv, Semantic Scholar, Google Scholar, Europe PMC and OpenAIRE |
| Market data | `export_instruments` and `export_prices` for saving a whole segment to a file, such as every NSE share's 2026 daily candles in 24 seconds |
| Gaps in tradingmachine | `workspace/shared/tradingmachine_gaps.md`, started from the Jegadeesh and Titman study's 22 gaps, which the Research Analysts add to with `record_gap` |
| House rules | `workspace/shared/ResearchRules.md`: sources, adapting to India, data, costs, statistics, code and publishing |
| Backtesting | The `data_and_analytics.backtesting` package of `~/Projects/data-and-analytics`, installed with `--no-deps`; `run_backtest` runs it in the Research Analyst's sandbox and writes `result.json`, `periods.csv` and `report.md` |
| Starter subagents | `paper_reader`, `literature_scout`, `data_scout` and `backtest_reviewer` |
| Starter skills | `study-template`, `nse-market-data`, `companion-site`, `author-identity`, `trading-agent-handoff` and `research-analyst-databases`, each standing on its own without an example study |
| Outputs | Site previews on the Projects page; GitHub repositories under `pramodathani` named `Research-Paper-<Title>`, private until the Publish gate; hand-off packages with a strategy brief in Markdown and HTML, installed into trading-agent after the Hand-off gate; test orders dry-run freely and sent only on your approval within Rs 2,000 an order and Rs 5,000 a day |
| Web search | Its own SearXNG on port 5001, started with `docker compose up -d` |
| Databases | The Research Analysts' own TimescaleDB, MongoDB and ChromaDB on ports 5005, 5003 and 5004, for each study's data, findings and results, as [The Research Analysts' databases](agent/databases.md) describes |
| Telegram and phone notifications | Switched on: Telegram uses research-agent's own bot, @pramod_research_agent_bot, set up as [Setting up Telegram](telegram_setup.md) explains, and notifications reach the Android app through research-agent's own entry in the existing Firebase project, as [The Android app](using/android-app.md#2-firebase-for-notifications) explains |

## How to use it

The steps below take you from a running machine to a first conversation with the Research Analyst.

1. Start the search server, if it is not running yet, with `docker compose up -d` in the project folder.
2. Check the machine with `bin/research-agent doctor`.
3. Make sure the service is running with `systemctl --user status research-agent`. To run the gateway by hand instead, use `bin/research-agent serve`.
4. Open <http://127.0.0.1:8140> and paste the access token, which is the value of `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env`.
5. Talk to the Research Analyst in **Chat**, or from a terminal with `bin/research-agent send --research-analyst general "..."`.

These are the doctor's real results on 18 October 2026, after Phase 4:

```console
$ bin/research-agent doctor
[ ok ] Python version: Python 3.14.4.
[ ok ] Gateway access token: Set (43 characters).
[ ok ] Backend gemma (Ollama): gemma4:31b is installed at http://127.0.0.1:11434.
[ ok ] Backend qwen (Ollama): qwen3.8:27b is installed at http://127.0.0.1:11434.
[ ok ] Backend claude (Claude Code): 2.1.301 (Claude Code) at ~/Projects/research-agent/.venv/lib/python3.14/site-packages/claude_agent_sdk/_bundled/claude; the subscription token is set.
[ ok ] Backend claude_sonnet (Claude Code): 2.1.301 (Claude Code) at ~/Projects/research-agent/.venv/lib/python3.14/site-packages/claude_agent_sdk/_bundled/claude; the subscription token is set.
[ ok ] Backend deepseek (DeepSeek): The key in DEEPSEEK_API_KEY works and deepseek-v4-pro is available.
[ ok ] Web search (SearXNG): SearXNG at http://127.0.0.1:5001 returned 20 results.
[ ok ] Backtesting engine: data_and_analytics.backtesting from data-and-analytics 0.1.0 is installed.
[ ok ] Telegram: Telegram knows the bot as @pramod_research_agent_bot; chats must be paired before it obeys them.
[ ok ] Prompt-injection scan of instructions and skills: Nothing suspicious in 5 files.
[ ok ] MCP servers (mcp_servers.json): 1 configured: tradingmachine (stdio). Run `research-agent mcp list` to connect to them.
[ ok ] bwrap sandbox: A test sandbox started and exited cleanly.
[ ok ] Google Chrome: Google Chrome 153.0.8010.36
[ ok ] Telegram pairing: Alerts go to Pramod.
[ ok ] Service: research-agent.service is enabled and running; it restarts after a crash and starts at boot.

0 failed, 0 warnings.
```

## Start here

The site is split into tabs along the top. The cards below say what each tab covers.

<div class="grid cards" markdown>

-   :material-rocket-launch:{ .lg .middle } **Get started**

    ---

    Install it, fill in `research_agent.toml` and `.env`, run the doctor, and start the service.

    [:octicons-arrow-right-24: Installation](get-started/index.md)

-   :material-monitor-dashboard:{ .lg .middle } **Using it**

    ---

    The web page, the terminal program, talking to a Research Analyst, answering its questions, steering and stopping a turn, and every command.

    [:octicons-arrow-right-24: The web page](using/index.md)

-   :material-book-open-variant:{ .lg .middle } **The Research Analysts**

    ---

    What a Research Analyst is, the general Research Analyst, and the files that instruct every Research Analyst, including ResearchRules.md.

    [:octicons-arrow-right-24: The Research Analysts](research_analysts/index.md)

-   :material-brain:{ .lg .middle } **The agent**

    ---

    Models and fallback, the 50 tools, the workbench, the research tools, memory and compression, skills, subagents, scheduling and extensions.

    [:octicons-arrow-right-24: How a Research Analyst thinks](agent/index.md)

-   :material-layers-triple:{ .lg .middle } **Architecture**

    ---

    The gateway and its parts, the HTTP API, the security model and the reasons behind the design.

    [:octicons-arrow-right-24: How it fits together](architecture/index.md)

-   :material-folder-cog:{ .lg .middle } **Project**

    ---

    The repository's layout, the tests, and how this site is built.

    [:octicons-arrow-right-24: Working on it](project/index.md)

</div>

## What it does, in one table

The table below lists the questions a newcomer usually asks first, with a short answer and the page that explains more.

| You want to know | The short answer | Read |
|---|---|---|
| What does a Research Analyst do? | It reads a paper, surveys the work around it, finds Indian data, plans the adaptation with you, and writes and tests the code. | [The Research Analysts](research_analysts/index.md) |
| Does it ever ask me? | Yes, when a decision is yours, such as approving the plan for adapting a study. It asks with a question or a plan, and never waits for the answer. | [Questions, plans and permissions](using/questions-and-permissions.md) |
| Does it trade? | No. ResearchRules.md says real orders are placed only for testing and only after you approve each one, and research-agent has no order tools. | [Your files](research_analysts/your-files.md) |
| Which models does it use? | Claude through your Max subscription, never the API; then DeepSeek V4 Pro, then Qwen and Gemma on Ollama when Claude is unavailable. | [Models](agent/models.md) |
| How do I talk to it? | The web page at <http://127.0.0.1:8140>, the terminal program `bin/research-agent`, or `bin/research-agent -p` from a script. | [Using it](using/index.md) |
| What can it change? | Its own project folder, notes, memory, skills and scratch folder. It only proposes changes to your files. | [Your files](research_analysts/your-files.md) |
| Does it keep running? | Yes. It is a systemd user service that restarts after a crash and resumes every conversation. | [The service](get-started/service.md) |

## A first taste

The command below asks the general Research Analyst for its state. `/status` is answered by code without a model, so it works even when every model is down. This is its real output on 18 October 2026:

```console
$ bin/research-agent -p /status
ResearchAnalyst: general
State: idle, paused: no, triggers waiting: 0
Session: 2026-10-18-2, 1 exchange(s) so far
Models, in the order they will be tried:
1. claude: ready (answered last)
2. deepseek: ready
3. qwen: ready
4. gemma: ready
```

A research question goes the same way, for example `bin/research-agent send --research-analyst general "Which NSE bhavcopy archives would a momentum study from 2000 onwards need?"`.
