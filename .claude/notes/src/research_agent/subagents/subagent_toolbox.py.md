# subagent_toolbox.py

## The default set

Without a `tools` list a subagent gets read-only tools: time, files (reading), the web, past sessions, the knowledge base, skills and MCP tools. Only tools the Research Analyst actually has are given, so the default works whether or not MCP servers are configured.

Until 2026-10-18 `DEFAULT_TOOL_NAMES` also held the five market-data and account tools of trading-agent (instruments, quotes, candles, portfolio and orders). They were removed from the list, and the docstring rewritten, when trading-agent was turned into research-agent and those tools were deleted.

## Shared tools

Most tools are the Research Analyst's own objects, shared with its subagents, so a subagent's tool call works exactly as the Research Analyst's own would, under the Research Analyst's name. In trading-agent this mattered most for orders: a subagent that listed `place_order` placed it through the Research Analyst's risk engine, so all limits and stock ownership still applied.

## Never given

- `delegate_task`, so a subagent cannot start subagents (the plan's rule). The Research Analyst builder also builds the toolbox before adding delegate_task to the Research Analyst's tools, so it is not even available to name.
- The browser tools, because each Research Analyst has one Chrome profile and one browser session, which two tasks cannot drive at once.

## Bash

The bash tools are rebuilt for each task on a fresh `BashSession` in the Research Analyst's sandbox, so parallel tasks never type into one shell; the runner closes the session afterwards.
