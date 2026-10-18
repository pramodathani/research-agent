# The analysts

An **analyst** is one independent agent inside the gateway. Each analyst has its own persona, its own models in its own order, its own schedule, its own conversation and memory, and its own queue of things to do. Analysts run side by side, so one never waits for another, but each analyst handles one thing at a time, so it never runs two turns at once.

The plan is for each analyst to own one research project: one paper, studied and recreated for Indian markets. For a study like Jegadeesh and Titman (1993), the work runs roughly in the order below.

1. Read the paper and write down its question, data, method and results, table by table, with page numbers.
2. Survey the work around it: replications, extensions, critiques and studies of the same effect in India.
3. Find where the Indian data can be had, such as UBI's history through tradingmachine or NSE bhavcopy archives, and what each source lacks.
4. Write down what has to change for India and why, and present it to you as a plan for approval.
5. Write the study as its own git repository and Python package, with tests, and report the results before and after Indian trading costs.

`ResearchRules.md` holds the house rules for every step, and the three starter subagents do the first three steps for the analyst, as [Subagents](../agent/subagents.md) explains.

## The analysts on this machine

research-agent is at Phase 0 of its [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc), so this machine has one analyst. The table below describes it.

| Analyst | What it is for | Models, in order | Wakes up |
|---|---|---|---|
| general | Trying research-agent out, answering research questions, and planning new projects before each gets an analyst of its own; it never starts a full study on its own | Claude Opus, DeepSeek, Qwen, Gemma | When you message it, at its own scheduled jobs, and at the daily rollover at 23:30 |

More analysts are added as `[[analysts]]` tables in `research_agent.toml`, each with its own `Persona.md` describing its project.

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
├── proposals/        changes it suggests to your files
├── requests/         its questions, plans and permission requests to you
├── uploads/          pictures and documents sent to it or by it
└── scratch/          the one folder its bash sandbox may write
```

Each analyst's own files are snapshotted before every change, in `workspace/.checkpoints/<analyst>.git`, so any change can be undone on the Checkpoints page.
