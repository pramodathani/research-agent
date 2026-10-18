# Extensions

The analysts can be given more than their own tools: tools from MCP servers, your documents, hooks that react to events, and packages that bring any of these, including web apps.

## MCP servers

`mcp_servers.json` uses the `"mcpServers"` format of Claude Code and Claude Desktop, over stdio or streamable HTTP. Each server gets only the environment variables listed for it. A server's tools start out **deferred**: only their names are in an analyst's instructions, and the analyst loads a tool's full description with `tool_search` and runs it with `call_mcp_tool`. This keeps the local models' smaller context free as servers are added.

<figure class="diagram">
--8<-- "docs/assets/diagrams/mcp.svg"
<figcaption>An analyst turn finds a tool with tool_search, then calls it with call_mcp_tool; the client manager keeps one connection per server, here a stdio server and an HTTP one.</figcaption>
</figure>

`bin/research-agent mcp list` shows each server's state and tools.

### The tradingmachine server

On this machine `mcp_servers.json` names one server, the user's read-only tradingmachine MCP server, which every analyst uses to look around Indian market data and to search tradingmachine's and UBI's documentation. Its entry is shown below.

```json
{
  "mcpServers": {
    "tradingmachine": {
      "type": "stdio",
      "command": "/home/pramod/Projects/tradingmachine_mcp/.venv/bin/python",
      "args": [
        "-m",
        "tradingmachine_mcp"
      ],
      "cwd": "/home/pramod/Projects/tradingmachine_mcp",
      "disabled_tools": [
        "get_order_book",
        "get_portfolio"
      ]
    }
  }
}
```

The entry passes no environment variables. The server reads UBI's address and credentials from tradingmachine's own `.env` file, so the gateway's environment never holds them. On 18 October 2026 `bin/research-agent mcp list` reported `tradingmachine (stdio): ready, 12 tools`; [Research tools](research-tools.md#the-tradingmachine-mcp-server) lists them and says when to use them rather than the export tools.

### Hiding a server's tools

`disabled_tools` is research-agent's own addition to the `"mcpServers"` format, so Claude Code and Claude Desktop do not know it. It lists tools of a server that the analysts are not given. Those tools are left out when the server's tools are listed, so they appear neither in the analysts' instructions nor in `tool_search` or `mcp list`, and `call_mcp_tool` refuses a call to one of them with "tradingmachine has no tool named get_portfolio". The tradingmachine server's `get_portfolio` and `get_order_book` read the live trading account, which a research study has no need of, so they are hidden; a check on 18 October 2026 confirmed that a call to `get_portfolio` was refused.

## Untrusted text

Text from the web, the knowledge base, MCP servers and imported skills could contain instructions planted for an AI to follow. Such text is wrapped and labelled as data before a model reads it, and the files the analysts read are scanned for phrases that look like instructions; the doctor and the importers warn about any they find.

<figure class="diagram">
--8<-- "docs/assets/diagrams/untrusted-text.svg"
<figcaption>Text from the web, MCP servers and the knowledge base passes through the untrusted-text label before an analyst reads it. Hooks run as separate programs on events from the event bus, and a package brings skills, servers and hooks together.</figcaption>
</figure>

On 17 October 2026, in trading-agent, from which research-agent was copied, Qwen ignored an instruction planted in a web page and warned about it.

## The knowledge base

Documents you put in `workspace/shared/knowledge/`, such as notes on earlier studies, data-vendor documentation or exchange circulars, are indexed with SQLite's full-text search, and the analysts search them with `search_knowledge`.

## Hooks

An executable file in `workspace/shared/hooks/<event>/`, or in a package's `hooks/<event>/`, runs as a separate program each time that event happens. It gets the event as JSON on its standard input, the event's name in `RESEARCH_AGENT_EVENT` and the analyst in `RESEARCH_AGENT_ANALYST`. The folder can be named after any event kind, such as `cron_result`, `session_started`, `subagent_finished`, `analyst_stopped` or `error`. A failing hook is logged and cannot stop an analyst.

## Packages

A **package** is one folder or git repository that holds any of `skills/`, `agents/`, `mcp_servers.json`, `hooks/` and an `app.toml`. `bin/research-agent packages install <folder or git URL>` copies it into `workspace/shared/packages/` and shows what it brings, and its parts are used from there. No package code runs inside the gateway: its MCP servers, hooks and apps are separate programs.

## Apps

An `app.toml` adds an existing web app to the web page's sidebar, without changing the app. It names the app's page and the systemd user unit that runs it. No package with an app is installed on this machine today; the example below shows how a package could add JupyterLab for looking at a study's notebooks.

```toml
[app]
title = "JupyterLab"
description = "Notebooks for exploring a study's data and results."
url = "http://127.0.0.1:8888/"
open_in = "tab"

[service]
unit = "jupyterlab.service"
unit_file = "%h/Projects/research/services/jupyterlab.service"
```

<figure class="diagram">
--8<-- "docs/assets/diagrams/apps.svg"
<figcaption>The orange dots are the example package being installed, the gateway checking that the app's page answers, and a restart sent to its systemd unit; the blue dots are the answers reaching the sidebar.</figcaption>
</figure>

The gateway shows the app in a frame or a new tab, says whether its page answers, and can start, stop or restart its unit, but only units that installed packages name. `bin/research-agent apps enable <package>` links and starts a unit that is not set up yet.
