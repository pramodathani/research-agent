# mcp_servers.json

Since 2026-10-18 (Phase 3) the file gives every Research Analyst the user's tradingmachine MCP server, the project at `~/Projects/tradingmachine_mcp`, which reads Indian market data, runs tradingmachine's analyses and searches the tradingmachine and UBI documentation. It is read-only by design: it builds every instrument as a plain `Instrument`, which has no order methods. `get_portfolio` and `get_order_book` are disabled because they read the live account, which research does not need.

The server is started with `cwd` set to its own project folder, so it finds its own `.env` of documentation folders; the tradingmachine library finds its credentials itself. The Research Analysts reach it only through the gateway's MCP tools, so they never see those credentials. Verified on 2026-10-18 through research-agent's own MCP manager: `connection_status` reported UBI connected, `get_candles` returned INFY's daily candles, and `get_portfolio` was refused.

The server serves exploration: finding instruments, looking at candles, running an analysis, reading the documentation. Its tables come back to the model with only their last rows, so a study's bulk data comes from the export tools instead, which write files.

On 2026-10-29 the entry was removed and the file left with an empty `mcpServers` object, because `~/Projects/tradingmachine_mcp` had been deleted and the server failed to start. The Research Analysts keep `export_instruments` and `export_prices` for UBI's data.
