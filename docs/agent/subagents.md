# Subagents

An analyst can hand self-contained tasks to **subagents** with `delegate_task`: one to four tasks at once, run in parallel, each by a helper with its own instructions, tools, model and limits. A subagent reports back and the analyst carries on. It cannot start subagents of its own, and it cannot use the browser, because each analyst has one Chrome profile, which two tasks cannot drive at once.

<figure class="diagram">
--8<-- "docs/assets/diagrams/subagents.svg"
<figcaption>The analyst hands two tasks to the subagent runner, which runs literature_scout and data_scout at the same time; each reaches the web, data_scout also checks sample addresses from its own shell, and the blue dots are their reports coming back.</figcaption>
</figure>

## The starter subagents

The three starter subagents were drawn from what the Jegadeesh and Titman study needed. The table below describes them; each uses the analyst's own model order, because none of their definitions names a model.

| Subagent | Tools | Limits | What it does |
|---|---|---|---|
| `paper_reader` | `read_file`, `bash_run`, `search_knowledge`, `get_time` | 20 turns, 900 seconds | Reads a paper's text, extracting a PDF with `pdftotext -layout`, and reports its hypothesis, data, method and results, table by table, with page numbers |
| `literature_scout` | `web_search`, `web_fetch`, `search_knowledge`, `get_time` | 16 turns, 600 seconds | Finds the work around a paper, such as replications, extensions, critiques and Indian-market studies, and reports what each found, with links |
| `data_scout` | `web_search`, `web_fetch`, `bash_run`, `search_knowledge`, `get_time` | 16 turns, 600 seconds | Finds where the data a study needs can be had for Indian markets, from tradingmachine first, and reports each source's coverage, format, cost and catches |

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
You survey the literature around one paper for a quantitative research analyst that recreates published work for Indian markets.
```

Without `tools`, a subagent gets a default read-only set: the time, reading files, the web, the knowledge base, past sessions, skills and MCP tools. Tools that change things, such as `bash_run` and the file-writing tools, are given only when the definition lists them, and each task gets a fresh bash session in the analyst's sandbox. Without `model`, a subagent uses the analyst's model order. `bin/research-agent subagents list` checks every definition.
