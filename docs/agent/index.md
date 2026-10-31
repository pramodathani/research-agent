# The agent

This section explains how one Research Analyst thinks. Everything here applies to each Research Analyst separately; this machine has one, `general`.

A Research Analyst does nothing until something wakes it: your message, a scheduled job or check, a heartbeat, a webhook, a subagent's report, the end of one of its long jobs, or the daily rollover. Each of these becomes a **trigger** in the Research Analyst's queue, and the Research Analyst takes them one at a time. One trigger is one **turn**.

## A turn

In a turn the Research Analyst is given its instructions and the trigger, and its model either answers or asks for tools. The tools run, their results go back to the model, and the loop repeats until the model answers without asking for a tool, or until 20 rounds have passed.

<figure class="diagram">
--8<-- "docs/assets/diagrams/agent-loop.svg"
<figcaption>The agent loop for Qwen and Gemma. The orange dots are the model's tool calls going through the tool registry; the blue dots are results going back to the model. The loop guard stops a call that repeats with the same arguments.</figcaption>
</figure>

Claude works the same way, but the loop runs inside Claude Code, which research-agent drives through the Claude Agent SDK. research-agent's tools are served to it in the same process, Claude Code's own tools are switched off, and a hook refuses any tool that is not one of research-agent's.

<figure class="diagram">
--8<-- "docs/assets/diagrams/claude-backend.svg"
<figcaption>The Claude backend. Claude Code runs the loop, calls research-agent's tools through an in-process tool server, and every step is published on the event bus like a local model's.</figcaption>
</figure>

## The pages in this section

The table below lists the pages of this section and what each covers.

| Page | What it covers |
|---|---|
| [Models](models.md) | The backends, the model router and its fallback, and Claude through the Max subscription |
| [Tools](tools.md) | All 50 tools, the bash sandbox, the browser, web search and the journal |
| [The workbench](workbench.md) | The project folder, the git author, long jobs, code search, and pictures of the Research Analyst's own pages |
| [Research tools](research-tools.md) | Reading and searching papers, Indian market data through the tradingmachine MCP server and the export tools, what UBI's data cannot give, and the shared register of what tradingmachine lacks |
| [Memory](memory.md) | Sessions, the daily rollover, notes, Memory.md, checkpoints and context compression |
| [Skills](skills.md) | Procedures the Research Analysts load when a task matches, and the ones they write themselves |
| [Subagents](subagents.md) | Helpers a Research Analyst hands tasks to, in parallel |
| [Scheduling and webhooks](scheduling.md) | Cron jobs, heartbeats, scheduled checks, the daily rollover and webhooks |
| [Extensions](extensions.md) | MCP servers, untrusted text, the knowledge base, hooks, packages and apps |
