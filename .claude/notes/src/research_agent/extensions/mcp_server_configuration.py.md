# mcp_server_configuration.py

Reads `mcp_servers.json` (block 25), whose path is `mcp_servers_file` in research_agent.toml.

## Decisions

- **Claude Code's format.** The `"mcpServers"` object of Claude Code and Claude Desktop, so a server's documented snippet can be pasted in. `"type": "streamable-http"` is accepted as a spelling of `"http"`.
- **No SSE.** The old SSE transport is refused with a message, because the MCP specification replaced it with streamable HTTP and current servers offer both.
- **`${NAME}` and `${NAME:-default}`** are expanded in the command, arguments, cwd, env values, URL and headers, as Claude Code does, so a token can stay in `.env` instead of the JSON file. An unset variable without a default becomes an empty string rather than an error, so a server that does not need it still starts.
- **Errors stop the gateway.** A file that is not valid JSON or has an invalid server makes `serve` exit with status 2, like an invalid research_agent.toml, because a silently missing server is harder to notice than a refusal to start. The doctor reports the same error.
- A missing file means no servers. The repository's `mcp_servers.json` is an empty list.

## Package servers (milestone 13, part 3)

`read_with_packages` adds each installed package's servers after the project's. A package server whose name is taken is left out with a warning, so the user's file always wins, and a stdio server without a `cwd` starts in its package's folder so it can run a program shipped inside the package.

## disabled_tools (Phase 3, 2026-10-18)

`disabled_tools` is research-agent's own addition to Claude Code's `mcpServers` format, added so the user's tradingmachine MCP server could be given to the Research Analysts without its two tools that read the live account: `get_portfolio` (holdings, positions and funds) and `get_order_book` (today's orders and trades at every broker). Research analysts need market data, analyses and documentation, not the account. Claude Code would refuse the key, so this file is no longer copy-compatible with Claude Code for servers that use it.
