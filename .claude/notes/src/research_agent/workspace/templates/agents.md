# templates/agents/

The starter subagents from the plan, copied into `workspace/shared/agents/` the first time that folder is created, after which they belong to the user. A starter the user deletes is not brought back.

| Subagent | Model | Tools | Purpose |
|---|---|---|---|
| news_reader | qwen | web_search, web_fetch, search_knowledge, get_time | dated news with sources, and what could move the price |
| market_researcher | qwen | quotes, candles, instruments, bash_run, web, knowledge | levels, trend, support and resistance, computed in python3 |
| strategy_tester | the desk's order | candles, bash_run, bash_check, read_file, knowledge, time | tests a simple rule on daily candles without look-ahead, with costs and limitations |

The reader and the researcher use Qwen so routine reading does not use the Max subscription's limits; strategy_tester, which needs judgement, inherits the desk's order, which starts with Claude. If a named backend is removed from research_agent.toml, the subagent falls back to the desk's order with a note.

As of 2026-10-18 market_researcher and strategy_tester still list the quote, candle and instrument tools of trading-agent, which were removed that day, and their instructions still speak of an Indian trading desk. A subagent is given only the tools its desk has, so these two now run without their market-data tools until their definitions are rewritten for research.

## History

There were four starters until 2026-10-18. The fourth, trade_reviewer, inherited the desk's order and had read_file, search_sessions, orders, portfolio, candles and knowledge tools; it checked a trade against TradingRules.md and the desk's history and never traded. It was removed, together with the `/review` command that ran it, when trading-agent was turned into research-agent.
