# The Research Analysts

An **Research Analyst** is one independent agent inside the gateway. Each Research Analyst has its own persona, its own models in its own order, its own schedule, its own conversation and memory, and its own queue of things to do. Research Analysts run side by side, so one never waits for another, but each Research Analyst handles one thing at a time, so it never runs two turns at once.

The plan is for each Research Analyst to own one research project: one paper, studied and recreated for Indian markets. For a study like Jegadeesh and Titman (1993), the work runs roughly in the order below.

1. Read the paper and write down its question, data, method and results, table by table, with page numbers.
2. Survey the work around it: replications, extensions, critiques and studies of the same effect in India.
3. Find where the Indian data can be had, such as UBI's history through tradingmachine or NSE bhavcopy archives, and what each source lacks.
4. Write down what has to change for India and why, and present it to you as a plan for approval.
5. Write the study as its own git repository and Python package, with tests, in its project folder, and report the results before and after Indian trading costs.

`ResearchRules.md` holds the house rules for every step, the first three starter subagents do the first three steps for the Research Analyst, and `backtest_reviewer` checks the backtest before its results are reported, as [Subagents](../agent/subagents.md) explains. The fifth step happens on the Research Analyst's [workbench](../agent/workbench.md): its project folder, long jobs, code search and pictures of its own pages.

## The Research Analysts on this machine

Phase 1 of research-agent's [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) made Research Analysts something you create when you need one, and Phase 2 gave each one a workbench. A fresh workspace starts with one Research Analyst, general, and the Research Analysts you create afterwards join it. The table below describes general.

| Research Analyst | What it is for | Models, in order | Wakes up |
|---|---|---|---|
| general | Trying research-agent out, answering research questions, and planning new projects before each gets a Research Analyst of its own; it never starts a full study on its own | Claude Opus, DeepSeek, Qwen, Gemma | When you message it, at its own scheduled jobs, and at the daily rollover at 23:30 |

Each Research Analyst is described by its own record, `workspace/research_analysts/<name>/research_analyst.toml`, which holds its project, its source, its models, its schedule and whether it is retired. `research_agent.toml` no longer lists the Research Analysts; its `[research_analysts]` table only holds the defaults that a new Research Analyst gets, as [Configuration](../get-started/configuration.md#research_analysts) shows. Of the Research Analysts' folders, only general's is tracked by git, because the Research Analysts you create and their work are your own data.

## Creating a Research Analyst

You create a Research Analyst while the gateway runs, without editing any file or restarting anything. You give it a name and a project, and optionally the paper or link the project starts from and any further instructions. The gateway then does three things in order.

1. It writes the Research Analyst's folder, its `research_analyst.toml` with the defaults from `[research_analysts]`, and a `Persona.md` written from what you gave.
2. It starts the Research Analyst at once, alongside the others, and publishes an `research_analyst_created` event so every open page shows it.
3. It sends the Research Analyst a first message asking it to restate the project in its own words, say whether it can get the source, and propose its first steps. The Research Analyst then waits for you to say go before it starts the work.

A name uses lower-case letters, digits, hyphens and underscores, starts with a letter, and is at most 200 characters long, such as `momentum`. The table below shows the four ways to create a Research Analyst.

| Where | How |
|---|---|
| The web page | On the **Research Analysts** page, press **New Research Analyst**, fill in Name, Source, Project and Instructions, and press **Create Research Analyst**. The page then opens the new Research Analyst's chat, so you see its introduction arrive |
| The terminal | `bin/research-agent research-analysts new momentum --project "Recreate Jegadeesh and Titman (1993) momentum for NSE shares" --source "Jegadeesh and Titman (1993)"`, with `--instructions TEXT` for anything else; its first reply appears on the web page |
| Telegram | `/create momentum Recreate Jegadeesh and Titman (1993) momentum for NSE shares`; the chat switches to the new Research Analyst, and its introduction arrives in that chat |
| The API | `POST /api/research-analysts` with a JSON body holding `name`, `project` and optionally `source`, `instructions`, `backend_order` and `introduce`, as [The gateway API](../architecture/gateway-api.md) describes |

## Retiring and restoring a Research Analyst

When a project is finished or put aside, you retire its Research Analyst. A retired Research Analyst stops: it no longer answers messages, runs its schedule or receives heartbeats. Its folder, memory, conversations and study all stay, and `retired = true` is written to its `research_analyst.toml`. Restoring it later starts it again with its memory and sessions. The last running Research Analyst cannot be retired. The table below shows where to do each.

| Where | Retire | Restore |
|---|---|---|
| The web page | **Retire** on the Research Analyst's card on the **Research Analysts** page, after a confirmation | **Restore** under **Retired Research Analysts** on the same page |
| The terminal | `bin/research-agent research-analysts retire NAME` | `bin/research-agent research-analysts restore NAME` |
| Telegram | `/retire NAME` | `/restore NAME`, which also switches the chat to it |
| The API | `POST /api/research-analysts/{research_analyst}/retire` | `POST /api/research-analysts/{research_analyst}/restore` |

`bin/research-agent research-analysts list`, `/research_analysts` in Telegram, and `GET /api/research-analyst-records` list every Research Analyst, retired ones included, with its project. On this machine the command printed the line below on 18 October 2026.

```text
general (running): None of its own. This is the general research_analyst, for trying research-agent out, answering research questions, and planning new projects before each gets an research_analyst of its own.
```

## What a Research Analyst is doing

Every Research Analyst is in one of the states below at any moment. The web page shows the state on the Research Analyst's card, in the Research Analyst menu, in the side panel and in the chat header, and `/status` reports it in the chat.

| State | What it means |
|---|---|
| idle | The Research Analyst is waiting for a message or a scheduled job, with its model processes ready |
| busy | The Research Analyst is running a turn; a new message steers that turn |
| waiting | The Research Analyst has a turn to run but waits for a free slot, because `[research_analysts] maximum_running` Research Analysts are already running turns. Like a busy Research Analyst, it gets no heartbeats while it waits |
| sleeping | The Research Analyst has been idle for `[research_analysts] sleep_after_minutes`, 30 minutes by default, and has stopped its model processes to save memory. Your next message, a scheduled job or a heartbeat wakes it, and Claude resumes the same session, so the conversation carries on |
| stopped | The Research Analyst's loop is not running, such as while the gateway shuts down |

Falling asleep publishes an `research_analyst_sleeping` event. A sleeping Research Analyst keeps no model process running, so many Research Analysts can exist on one machine while only a few of them are working.

## What every message starts with

Each message a Research Analyst receives starts with one line that tells it where it is in time: the India date and time, and what woke it, such as `[India time: Sunday 2026-10-18 16:05:37 IST · woken by: user_message]`. Those facts change every turn, so they are in the message rather than in the instructions, which keeps the instructions identical between turns so the model's prompt cache keeps working.

## Where each Research Analyst keeps its things

The tree below shows one Research Analyst's folder in the workspace.

```text
workspace/research_analysts/<research_analyst>/
├── Persona.md        yours: the Research Analyst's project, its source, and what it must never do
├── Memory.md         the Research Analyst's lasting lessons
├── memory/  notes/   the Research Analyst's own files and daily notes
├── skills/agent/     the skills the research_analyst wrote itself
├── sessions/         one conversation log per day
├── journal/          every event, one file per day
├── cron/             the Research Analyst's scheduled jobs and their runs
├── jobs/             the records of its long jobs, in jobs.json
├── proposals/        changes it suggests to your files
├── requests/         its questions, plans and permission requests to you
├── uploads/          pictures and documents sent to it or by it
└── scratch/          its working folder, HOME inside the sandbox, with each long job's command, output and exit status in jobs/<id>/
```

The study itself is not in this folder. It lives in the Research Analyst's project folder, `workspace/projects/<research_analyst>/`, which the sandbox may also write, as [The workbench](../agent/workbench.md#the-project-folder) describes.

Each Research Analyst's own files are snapshotted before every change, in `workspace/.checkpoints/<research_analyst>.git`, so any change can be undone on the Checkpoints page.
