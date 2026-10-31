# templates/agents/

The starter subagents from the plan, copied into `workspace/shared/agents/` the first time that folder is created, after which they belong to the user. A starter the user deletes is not brought back.

| Subagent | Model | Tools | Purpose |
|---|---|---|---|
| paper_reader | the Research Analyst's order | read_file, bash_run, search_knowledge, get_time | reads a paper's text, extracted with `pdftotext -layout`, and reports its question, data, method and every result table with page numbers, precisely enough to write code from |
| literature_scout | the Research Analyst's order | web_search, web_fetch, search_knowledge, get_time | finds replications, extensions, critiques and Indian studies of the same effect, with links and one-line findings |
| data_scout | the Research Analyst's order | web_search, web_fetch, bash_run, search_knowledge, get_time | finds where the data a study needs can be had, tradingmachine and UBI first, and reports coverage, format, cost and catches such as missing delisted shares |

They were written on 2026-10-18 from the steps the Jegadeesh and Titman study needed: reading the paper closely, surveying what data existed (an Explore agent surveyed tradingmachine's history), and finding NSE archives for what tradingmachine lacked. None names a model, so each inherits the Research Analyst's order, which starts with Claude; reading a paper precisely is judgement work, and the Qwen-first choice of trading-agent's routine readers did not fit. None may write files or place orders; they only report.

## History

Until 2026-10-18 the starters were trading-agent's news_reader, market_researcher and strategy_tester, which read market news, studied a stock's levels with quotes and candles, and tested a simple rule on daily candles; the reader and the researcher used Qwen to spare the Max subscription's limits. They were replaced by the three research starters above. There had been four starters until that day. The fourth, trade_reviewer, inherited the Research Analyst's order and had read_file, search_sessions, orders, portfolio, candles and knowledge tools; it checked a trade against TradingRules.md and the Research Analyst's history and never traded. It was removed, together with the `/review` command that ran it, when trading-agent was turned into research-agent.

## The research tools (2026-10-18, Phase 3)

The three starters were rewritten to use the Phase 3 tools, after the docs pass noticed they used none of them: paper_reader reads with `read_paper` and checks tables with `view_paper_page` instead of running pdftotext in bash, and works out how PDF pages map to the journal's printed pages, as the acceptance run's Research Analyst did; literature_scout starts with `search_papers`; data_scout reads the gaps register first, measures UBI with the tradingmachine MCP tools and the export tools, counts from the saved files, and records new gaps. paper_reader and data_scout get 24 turns and 20 minutes, because a 28-page paper takes five or six reads and a whole-segment export a few minutes. The user's copies in workspace/shared/agents were updated the same day, as the user had not changed them.
