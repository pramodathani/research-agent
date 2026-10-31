# Subagents

A Research Analyst can hand self-contained tasks to **subagents** with `delegate_task`: one to four tasks at once, run in parallel, each by a helper with its own instructions, tools, model and limits. A subagent reports back and the Research Analyst carries on. It cannot start subagents of its own, and it cannot use the browser, because each Research Analyst has one Chrome profile, which two tasks cannot drive at once.

<figure class="diagram">
--8<-- "docs/assets/diagrams/subagents.svg"
<figcaption>The Research Analyst hands two tasks to the subagent runner, which runs literature_scout and data_scout at the same time; each reaches the web, data_scout also checks sample addresses from its own shell, and the blue dots are their reports coming back.</figcaption>
</figure>

## The starter subagents

The four starter subagents were drawn from what the Jegadeesh and Titman study needed. The table below describes them; each uses the Research Analyst's own model order, because none of their definitions names a model.

| Subagent | Tools | Limits | What it does |
|---|---|---|---|
| `paper_reader` | `read_paper`, `view_paper_page`, `read_file`, `search_knowledge`, `get_time` | 24 turns, 1,200 seconds | Reads a paper with page numbers, checks tables against the page's picture, and reports its hypothesis, data, method and results, table by table |
| `literature_scout` | `search_papers`, `web_search`, `web_fetch`, `search_knowledge`, `get_time` | 16 turns, 600 seconds | Finds the work around a paper, such as replications, extensions, critiques and Indian-market studies, and reports what each found, with links |
| `data_scout` | `read_file`, `tool_search`, `call_mcp_tool`, `export_instruments`, `export_prices`, `record_gap`, `web_search`, `web_fetch`, `bash_run`, `search_knowledge`, `get_time` | 24 turns, 1,200 seconds | Measures what tradingmachine and UBI offer for a study, records new gaps, then looks for other Indian sources, and reports each source's coverage, format, cost and catches |
| `backtest_reviewer` | `read_file`, `find_files`, `search_text`, `bash_run`, `run_backtest`, `search_knowledge`, `get_time` | 80 turns, 1,800 seconds | Checks a backtest adversarially for look-ahead, survivorship, cost, data-snooping and coding errors, reruns it at double the impact cost, and gives a verdict with numbered findings, as [Backtesting](backtesting.md#the-backtest_reviewer-subagent) describes |

They are written to `workspace/shared/agents/` the first time the gateway starts, and are yours to edit from then on.

## Defining one

A subagent is a Markdown file in Claude Code's format, in `workspace/shared/agents/` or a package's `agents/` folder. This is the start of `literature_scout.md`:

```markdown
---
name: literature_scout
description: Finds the work around a paper, such as replications, extensions, critiques and Indian-market studies, and reports what each found, with links.
tools: web_search, web_fetch, search_knowledge, get_time
max_turns: 16
timeout: 600
---
You survey the literature around one paper for a quantitative research research_analyst that recreates published work for Indian markets.
```

Without `tools`, a subagent gets a default read-only set: the time, reading files, the web, the knowledge base, past sessions, skills and MCP tools. Tools that change things, such as `bash_run` and the file-writing tools, are given only when the definition lists them, and each task gets a fresh bash session in the Research Analyst's sandbox. Without `model`, a subagent uses the Research Analyst's model order. `bin/research-agent subagents list` checks every definition.
