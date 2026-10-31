# Security

research-agent runs a shell, browses the web and reads text written by strangers, such as papers and web pages, without asking you before each step. It reads Indian market data from UBI, but it has no tools that place orders or read a broker account. The table below lists what protects each thing that matters.

| What is protected | By what |
|---|---|
| Your instructions | Your files are read-only to the analysts; they can only propose changes, which you accept |
| The machine | Each analyst's bash, and each of its long jobs, runs in a bwrap sandbox that may write only its project folder, its scratch folder and `/tmp`, with credential folders, the projects' key folders under `~/.config` such as research-agent's Firebase service-account key, every `.env` under `~/Projects` and UBI's folder hidden, and an empty environment apart from git's author and the Research Analysts' database addresses |
| The local network | The address guard: the browser and `web_fetch` reach only public internet addresses, checked again at each redirect; `screenshot_page` is the one exception, and opens only the analyst's own local files and pages, as [below](#local-pages-for-screenshot_page) explains |
| The gateway | Bound to 127.0.0.1; every API route except health needs the access token; the web page keeps the token in your browser only |
| tradingmachine's settings | UBI's address and the database passwords in tradingmachine's `.env` are used only by the gateway's market data reader and the tradingmachine MCP server; the reader keeps them out of the gateway's process environment, the sandbox hides the file and its environment starts empty, hooks and MCP servers get only a few safe variables, and Claude Code gets every `TRADINGMACHINE_` variable emptied, as [below](#market-data-from-the-gateway) explains |
| The trading account | The tradingmachine MCP server cannot place, change or cancel orders, and `disabled_tools` in `mcp_servers.json` hides its two tools that read the live account, `get_portfolio` and `get_order_book`; the export tools use only UBI's routes for instruments and prices |
| Secrets | Masked in logs, journals, the live stream and the configuration page, including the secrets in tradingmachine's `.env` and the Telegram bot token inside request addresses |
| The Claude subscription | `ANTHROPIC_API_KEY` is removed from Claude Code's environment, so the API is never billed by mistake; Claude Code's own tools are switched off and a hook allows only research-agent's |
| Against planted instructions | Text from the web, MCP servers, the knowledge base, uploaded documents and imported skills is labelled as untrusted data, and the files the analysts read are scanned |
| Publishing, hand-off and real orders | The GitHub tools, `install_into_trading_agent` and `place_test_order` are held for your approval every time, in code, with no Always allow; pushes are secret-scanned and send exactly the approved commit; making public, Pages and installing wait for their gates; real orders keep to `[test_orders]` limits; `gh` and `git` run in the gateway with your own login, and the sandbox hides git's credential cache, as [Publishing, hand-off and test orders](../analysts/publishing.md) explains |
| The Android app | It reaches the gateway only over Tailscale, through `tailscale serve`, so the gateway still listens on 127.0.0.1; it signs in with the same access token, kept on the phone; the API answers cross-origin calls only from `[gateway] allowed_origins`, without cookies; debug builds alone may use plain HTTP, and only to `localhost` |
| Notifications | Phones register with the access token, the API never returns their Firebase tokens, and the Firebase key lives outside the repository, readable only by you |
| Telegram | Only paired chats are obeyed, pairing needs a code approved on this machine, codes expire in an hour, and strangers are logged |
| Packages | Nothing a package brings runs inside the gateway; app controls are limited to the systemd units installed packages name, as your user, never as root |
| Actions you want to see first | The tools in `[approvals]` are held by research-agent itself, not by the model, and run only as called, only if you allow them, and only within `expiry_minutes` |
| The web page against hostile text | An analyst's answer is drawn as Markdown, and any raw HTML in it is shown as text and never run |
| Runaway jobs | Every long job is a systemd user unit that systemd stops after a day at most; its record lives outside the sandbox, so the job cannot rewrite it |
| Mistakes on the web page | Memory.md edits and checkpoint restores are checkpointed first, so they can be undone |

## Local pages for screenshot_page

The browser tools and `web_fetch` refuse every address on this machine and on the home network. They need that rule because they open pages written by strangers, and a hostile page could otherwise send the analyst's browser to UBI, the gateway or a router and read what comes back.

`screenshot_page` has the opposite rule: it opens only an HTML or SVG file the analyst may read, or an address on `127.0.0.1` or `localhost`, and it refuses every internet address. The exception is safe for the three reasons below.

1. What it opens is the analyst's own work, such as a chart it drew or a preview server it started with `job_start`, not a page chosen by a stranger. Pages from the internet still go only through the guarded browser.
2. It gives the analyst no reach it did not already have. The bash sandbox shares the machine's network, so the analyst could already fetch any local address with `curl`; the services worth protecting, such as UBI and the gateway, need credentials that the sandbox hides.
3. It shares nothing with the analyst's browser. Each call starts a fresh headless Chrome with no profile and closes it afterwards. A local file is not opened as a `file://` address but served to Chrome from a small server on `127.0.0.1` that applies the same read rules as `read_file` to every file the page asks for, so a hidden secret file can neither be named as the target nor embedded in a page the analyst wrote; Chrome never lets such a page load `file://` addresses.

The page it opens may still load scripts and fonts from the internet, because the companion sites do.

## Market data from the gateway

Several Phase 3 tools reach things the sandbox cannot, so they run in the gateway instead of in the analyst's sandbox. The list below says what each one reaches and what keeps it within bounds.

- **The tradingmachine MCP server** is a separate program that the gateway starts. Its entry in `mcp_servers.json` passes it no environment variables beyond the few safe ones every stdio server gets, so it reads UBI's credentials from tradingmachine's own `.env` file, and its answers are labelled as outside data before a model reads them. `disabled_tools` hides `get_portfolio` and `get_order_book`, which read the live account: they are not listed to the analysts, and a call to either is refused.
- **`export_instruments` and `export_prices`** ask UBI through the gateway's market data reader. The reader builds tradingmachine's client from the file that `tradingmachine_environment_file` names. It reads the file's values into a dictionary of its own and never into the gateway's process environment, so no program the gateway starts can inherit them. Left to itself, tradingmachine would copy the whole file into the process environment before reading a setting; the reader replaces the one method through which tradingmachine reads its settings, and a test checks that a password and a `PYTHONPATH` from the file stay out of the environment. As further layers, a sandbox starts with an empty environment apart from git's author and the variables `[sandbox] passed_environment` names, which on this machine are none; hooks and MCP servers get only a few safe variables such as `PATH` and `HOME`; and Claude Code gets every `TRADINGMACHINE_` variable replaced with an empty value. The tools check the analyst's write rules for the output file, and `export_prices` checks its read rules for a symbols file, before asking UBI anything, so an analyst can write market data only where it could write anyway.
- **`read_paper` and `view_paper_page`** run `pdftotext` and `pdftoppm` in the gateway, so each checks the analyst's read rules first. A hidden secret file cannot be read by passing it off as a paper.
- **`record_gap`** appends one row to `workspace/shared/tradingmachine_gaps.md`. The analysts cannot write to `workspace/shared/` themselves, so the tool can add rows but cannot change or remove earlier ones.

The sandbox itself is unchanged: it still hides every `.env` under `~/Projects`, including tradingmachine's, so code an analyst writes cannot read UBI's credentials, and without them it cannot use UBI.

## What is deliberately not protected

The analysts have network access from their shell, because they download papers and data. They can read the project's code and your files, because they need to understand their own tools and your instructions. They write their studies in their project folders and start long jobs without asking, because building and testing the code is their work. They act without approval between the decisions that are yours, because that is the purpose of the harness; ResearchRules.md and Agents.md say which decisions those are, and `[approvals]` is where you choose actions to see first. Pushing, publishing, installing into trading-agent and real orders are held in code, but only when the analyst uses research-agent's tools for them; ResearchRules.md tells it to, and the sandbox has no GitHub credentials and no UBI order access of its own. `[approvals]` is the place for any other tool you want held whatever the model decides. Voice input in Chat uses the browser's speech recognition, so in Chrome your spoken words go to Google; the Android app uses the phone's speech recognizer, which on most phones is also Google's. Once notifications are on, the text of every app notification passes through Google's Firebase servers.
