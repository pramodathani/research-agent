# Tools

A Research Analyst acts through tools. Each tool is a class with a JSON schema, and the same tools are offered to every model. The table below lists all 50, grouped by what they are for.

| Group | Tools |
|---|---|
| Time | `get_time` |
| Terminal | `bash_run`, `bash_background`, `bash_check`, `bash_restart` |
| Long jobs | `job_start`, `job_list`, `job_log`, `job_stop` |
| Browser | `browser_open`, `browser_snapshot`, `browser_click`, `browser_type`, `browser_screenshot`, `browser_back`, `browser_tabs` |
| The web | `web_search`, `web_fetch` |
| Files and memory | `read_file`, `write_file`, `edit_file`, `add_note`, `search_sessions`, `propose_file_change` |
| Code search | `find_files`, `search_text` |
| Papers | `read_paper`, `view_paper_page`, `search_papers` |
| Market data | `export_instruments`, `export_prices` |
| The gaps register | `record_gap` |
| Backtesting | `run_backtest` |
| Project stages | `complete_stage` |
| Publishing and hand-off | `preview_site`, `github_create_repository`, `github_push`, `github_make_public`, `github_enable_pages`, `check_handoff_package`, `install_into_trading_agent` |
| Test orders | `preview_test_order`, `place_test_order` |
| Pictures | `view_image`, `send_image`, `screenshot_page` |
| Skills | `load_skill`, `skill_create`, `skill_patch`, `skill_archive` |
| Scheduling and messages | `cron_create`, `cron_list`, `cron_delete`, `schedule_wakeup`, `send_message` |
| Asking you | `ask_user`, `present_plan` |
| Extensions | `tool_search`, `call_mcp_tool`, `delegate_task`, `search_knowledge` |

`tool_search` and `call_mcp_tool` are given only when `mcp_servers.json` names at least one server; on this machine it names the tradingmachine MCP server, so every Research Analyst has all 50. research-agent has no tools that read a broker account or place orders. The Research Analysts read Indian market data from UBI in two ways, through the tradingmachine MCP server and through the export tools, and both reach UBI from the gateway, so the sandbox still hides tradingmachine's `.env`, which holds UBI's credentials. [Research tools](research-tools.md) describes the paper tools, the market data tools and the gaps register. The full description each model reads is in the API reference, one page per tool, such as [web_fetch](../reference/research_agent/tools/web_fetch_tool.md). A tool call that runs longer than 60 seconds is stopped, except for the tools that set their own limit, such as `bash_run`, `delegate_task` and `export_prices`, the last of which may run for 30 minutes. The loop guard stops a tool called three times with the same arguments in one turn. A tool listed in `[approvals]`, which lists none on this machine, is held until you allow it, as [Questions, plans and permissions](../using/questions-and-permissions.md#permission-prompts) explains.

## The terminal

Each Research Analyst has one bash session that keeps running between commands, so the current folder and variables carry over. It runs inside **bwrap**, a sandbox: the Research Analyst's project folder, `workspace/projects/<research_analyst>/`, its `scratch/` folder and `/tmp` are the only places it may write, research-agent's own code and your files are read-only, and the folders that hold secrets appear empty. A fresh terminal starts in the project folder.

<figure class="diagram">
--8<-- "docs/assets/diagrams/bash-sandbox.svg"
<figcaption>What the Research Analyst's bash session can reach. It may write only in its project folder, its scratch folder and /tmp; research-agent's code is read-only; credential folders and every .env appear empty; the network is open so it can download papers and data.</figcaption>
</figure>

The sandbox starts with an empty environment, so no secret reaches it unless `[sandbox] passed_environment` names it. The only variables it always gets are git's author and committer, from `[workbench]` in `research_agent.toml`, so the Research Analyst's commits carry your name.

A command in the terminal is stopped after `[sandbox] command_timeout_seconds`, 120 seconds by default. `bash_background` starts a command in the background of the same terminal, which suits work of a few minutes but stops when the terminal or the gateway restarts, so its description tells the Research Analyst to use `job_start` for anything longer. A job runs in its own sandbox under systemd, survives a restart of the gateway, and wakes the Research Analyst when it ends, as [The workbench](workbench.md#long-jobs) explains.

## Code search and pictures of local pages

`find_files` lists files by a glob pattern and `search_text` finds lines by a regular expression, in the Research Analyst's project folder unless it names another folder it may read. `view_image` shows the model a PNG, JPEG, WebP, GIF or SVG file, drawing an SVG as a PNG with `rsvg-convert` first. `screenshot_page` opens one of the Research Analyst's own HTML or SVG files, or a page on `127.0.0.1` or `localhost`, in a fresh headless Chrome and shows the model a picture of it. [The workbench](workbench.md#code-search) describes all four.

## Papers, market data and the gaps register

`read_paper` reads a PDF's text in parts of about 18,000 characters with a marker before each page, `view_paper_page` shows one page as a picture, and `search_papers` searches arXiv, Semantic Scholar, Google Scholar, Europe PMC and OpenAIRE through SearXNG. `export_instruments` and `export_prices` save a UBI segment's instruments, or many instruments' candles, to a Parquet or CSV file in the study's folder, and `record_gap` adds a row to the shared register of what tradingmachine lacks. These tools run in the gateway rather than in the sandbox, so the paper and export tools check the Research Analyst's read or write rules for every file they open or write, and `record_gap` can change nothing but the register. [Research tools](research-tools.md) describes all six, the tradingmachine MCP server, and what UBI's data cannot give.

## The browser

Each Research Analyst has its own headless Chrome with a clean profile, never your own, because your profile holds your logins. A page comes back as a snapshot: its title, its clickable elements numbered so the model can click by number, and its visible text. The models can also take a screenshot and look at it, and Chat shows it under the tool's card. [Pictures and documents](../using/pictures-and-documents.md) explains `view_image` and `send_image`.

<figure class="diagram">
--8<-- "docs/assets/diagrams/browser.svg"
<figcaption>The browser tools. A request guard blocks local addresses, so a page cannot reach UBI or the gateway through the Research Analyst's browser; what comes back is numbered elements and text, or a screenshot.</figcaption>
</figure>

The browser cannot open a page on this machine, so a Research Analyst checks its own charts and companion site with `screenshot_page` instead, which opens only local files and local addresses. [Security](../architecture/security.md#local-pages-for-screenshot_page) explains why the two tools have opposite rules.

## Web search and fetch

`web_search` asks the local SearXNG server, and `web_fetch` turns one page into its main text with its title and date. Both are far cheaper than the browser for reading abstracts, working papers and data documentation. `web_fetch` and the browser share the address guard: every address a host name resolves to must be a public internet address, checked again at each redirect, so a page cannot steer a Research Analyst to UBI, the databases or a router on the home network. Text from the web is labelled as untrusted data before the model reads it, as [Extensions](extensions.md#untrusted-text) explains.

## The journal

Every trigger, tool call, result, model switch and answer is written to the Research Analyst's journal, one file per day, after secrets are masked. The Activity page reads it, and so does `search_sessions`.

<figure class="diagram">
--8<-- "docs/assets/diagrams/journal.svg"
<figcaption>The orange dots are a Research Analyst's tool call going onto the event bus, through the secret redactor, and into the journal. The blue dot is the same masked event going out on the live stream to the web page and the terminal program.</figcaption>
</figure>
