# agent/extensions.md

## Phase 3, 2026-10-18

The MCP section no longer says `mcp_servers.json` is empty. It shows the tradingmachine entry exactly as in the file, and a new section, "Hiding a server's tools", documents `disabled_tools`: `McpServerConnection._list_tools` leaves the tools out, so they are missing from the index, tool_search and `mcp list`, and `McpClientManager.call_tool` refuses them with "has no tool named". The refusal of get_portfolio and the "ready, 12 tools" line are facts from 2026-10-18.
