# The analysts

An **analyst** is one independent agent inside the gateway. Each analyst has its own persona, its own models in its own order, its own schedule, its own conversation and memory, and its own queue of things to do. Analysts run side by side, so one never waits for another, but each analyst handles one thing at a time, so it never runs two turns at once.

The plan is for each analyst to own one research project: one paper, studied and recreated for Indian markets. For a study like Jegadeesh and Titman (1993), the work runs roughly in the order below.

1. Read the paper and write down its question, data, method and results, table by table, with page numbers.
2. Survey the work around it: replications, extensions, critiques and studies of the same effect in India.
3. Find where the Indian data can be had, such as UBI's history through tradingmachine or NSE bhavcopy archives, and what each source lacks.
4. Write down what has to change for India and why, and present it to you as a plan for approval.
5. Write the study as its own git repository and Python package, with tests, in its project folder, and report the results before and after Indian trading costs.

`ResearchRules.md` holds the house rules for every step, the first three starter subagents do the first three steps for the analyst, and `backtest_reviewer` checks the backtest before its results are reported, as [Subagents](../agent/subagents.md) explains. The fifth step happens on the analyst's [workbench](../agent/workbench.md): its project folder, long jobs, code search and pictures of its own pages.

## The analysts on this machine

Phase 1 of research-agent's [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) made analysts something you create when you need one, and Phase 2 gave each one a workbench. A fresh workspace starts with one analyst, general, and the analysts you create afterwards join it. The table below describes general.

| Analyst | What it is for | Models, in order | Wakes up |
|---|---|---|---|
| general | Trying research-agent out, answering research questions, and planning new projects before each gets an analyst of its own; it never starts a full study on its own | Claude Opus, DeepSeek, Qwen, Gemma | When you message it, at its own scheduled jobs, and at the daily rollover at 23:30 |

Each analyst is described by its own record, `workspace/analysts/<name>/analyst.toml`, which holds its project, its source, its models, its schedule and whether it is retired. `research_agent.toml` no longer lists the analysts; its `[analysts]` table only holds the defaults that a new analyst gets, as [Configuration](../get-started/configuration.md#analysts) shows. Of the analysts' folders, only general's is tracked by git, because the analysts you create and their work are your own data.

## Creating an analyst

You create an analyst while the gateway runs, without editing any file or restarting anything. You give it a name and a project, and optionally the paper or link the project starts from and any further instructions. The gateway then does three things in order.

1. It writes the analyst's folder, its `analyst.toml` with the defaults from `[analysts]`, and a `Persona.md` written from what you gave.
2. It starts the analyst at once, alongside the others, and publishes an `analyst_created` event so every open page shows it.
3. It sends the analyst a first message asking it to restate the project in its own words, say whether it can get the source, and propose its first steps. The analyst then waits for you to say go before it starts the work.

A name uses lower-case letters, digits, hyphens and underscores, starts with a letter, and is at most 40 characters long, such as `momentum`. The table below shows the four ways to create an analyst.

| Where | How |
|---|---|
| The web page | On the **Analysts** page, press **New analyst**, fill in Name, Source, Project and Instructions, and press **Create analyst**. The page then opens the new analyst's chat, so you see its introduction arrive |
| The terminal | `bin/research-agent analysts new momentum --project "Recreate Jegadeesh and Titman (1993) momentum for NSE shares" --source "Jegadeesh and Titman (1993)"`, with `--instructions TEXT` for anything else; its first reply appears on the web page |
| Telegram | `/create momentum Recreate Jegadeesh and Titman (1993) momentum for NSE shares`; the chat switches to the new analyst, and its introduction arrives in that chat |
| The API | `POST /api/analysts` with a JSON body holding `name`, `project` and optionally `source`, `instructions`, `backend_order` and `introduce`, as [The gateway API](../architecture/gateway-api.md) describes |

## Retiring and restoring an analyst

When a project is finished or put aside, you retire its analyst. A retired analyst stops: it no longer answers messages, runs its schedule or receives heartbeats. Its folder, memory, conversations and study all stay, and `retired = true` is written to its `analyst.toml`. Restoring it later starts it again with its memory and sessions. The last running analyst cannot be retired. The table below shows where to do each.

| Where | Retire | Restore |
|---|---|---|
| The web page | **Retire** on the analyst's card on the **Analysts** page, after a confirmation | **Restore** under **Retired analysts** on the same page |
| The terminal | `bin/research-agent analysts retire NAME` | `bin/research-agent analysts restore NAME` |
| Telegram | `/retire NAME` | `/restore NAME`, which also switches the chat to it |
| The API | `POST /api/analysts/{analyst}/retire` | `POST /api/analysts/{analyst}/restore` |

`bin/research-agent analysts list`, `/analysts` in Telegram, and `GET /api/analyst-records` list every analyst, retired ones included, with its project. On this machine the command printed the line below on 18 October 2026.

```text
general (running): None of its own. This is the general analyst, for trying research-agent out, answering research questions, and planning new projects before each gets an analyst of its own.
```

## What an analyst is doing

Every analyst is in one of the states below at any moment. The web page shows the state on the analyst's card, in the analyst menu, in the side panel and in the chat header, and `/status` reports it in the chat.

| State | What it means |
|---|---|
| idle | The analyst is waiting for a message or a scheduled job, with its model processes ready |
| busy | The analyst is running a turn; a new message steers that turn |
| waiting | The analyst has a turn to run but waits for a free slot, because `[analysts] maximum_running` analysts are already running turns. Like a busy analyst, it gets no heartbeats while it waits |
| sleeping | The analyst has been idle for `[analysts] sleep_after_minutes`, 30 minutes by default, and has stopped its model processes to save memory. Your next message, a scheduled job or a heartbeat wakes it, and Claude resumes the same session, so the conversation carries on |
| stopped | The analyst's loop is not running, such as while the gateway shuts down |

Falling asleep publishes an `analyst_sleeping` event. A sleeping analyst keeps no model process running, so many analysts can exist on one machine while only a few of them are working.

## What every message starts with

Each message an analyst receives starts with one line that tells it where it is in time: the India date and time, and what woke it, such as `[India time: Sunday 2026-10-18 16:05:37 IST · woken by: user_message]`. Those facts change every turn, so they are in the message rather than in the instructions, which keeps the instructions identical between turns so the model's prompt cache keeps working.

## Where each analyst keeps its things

The tree below shows one analyst's folder in the workspace.

```text
workspace/analysts/<analyst>/
├── Persona.md        yours: the analyst's project, its source, and what it must never do
├── Memory.md         the analyst's lasting lessons
├── memory/  notes/   the analyst's own files and daily notes
├── skills/agent/     the skills the analyst wrote itself
├── sessions/         one conversation log per day
├── journal/          every event, one file per day
├── cron/             the analyst's scheduled jobs and their runs
├── jobs/             the records of its long jobs, in jobs.json
├── proposals/        changes it suggests to your files
├── requests/         its questions, plans and permission requests to you
├── uploads/          pictures and documents sent to it or by it
└── scratch/          its working folder, HOME inside the sandbox, with each long job's command, output and exit status in jobs/<id>/
```

The study itself is not in this folder. It lives in the analyst's project folder, `workspace/projects/<analyst>/`, which the sandbox may also write, as [The workbench](../agent/workbench.md#the-project-folder) describes.

Each analyst's own files are snapshotted before every change, in `workspace/.checkpoints/<analyst>.git`, so any change can be undone on the Checkpoints page.
