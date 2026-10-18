# The web page

The gateway serves the web page at <http://127.0.0.1:8140>. It asks once for the access token, the value of `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env`, and keeps it in that browser. Its look is copied from Claude Code on the web: the colours, sizes and spacing were measured from Claude Code in both themes, and the page is shown 10% larger, as Chrome shows claude.ai, so the two look the same size side by side.

The header shows the analyst that the analyst-specific pages follow, chosen from a menu that also shows each analyst's state. A sleeping analyst is shown as "sleeping — wakes on your next message", and one held back by `[analysts] maximum_running` as "waiting for a turn slot"; [The analysts](../analysts/index.md#what-an-analyst-is-doing) explains every state. The header also says whether the live connection is up. On the Chat page it has a button that shows or hides the side panel.

<figure class="diagram">
--8<-- "docs/assets/diagrams/web-page.svg"
<figcaption>The page loads once from the gateway. Orange dots are requests, each carrying the token; blue dots are the page and the live events coming back over one connection that every page shares.</figcaption>
</figure>

## The pages

The left sidebar groups the pages, and its foot has the theme switch and **Forget token**. The table below says what each page is for.

| Group | Page | What you can do there |
|---|---|---|
| Work | **Analysts** | One card per analyst: its state, waiting triggers, project and source, models in the order tried, its session, and the last thing it did; Chat, Pause or Resume, and Retire. **New analyst** creates an analyst, and **Retired analysts** lists the retired ones with **Restore**; [the section below](#creating-and-retiring-analysts) describes them |
| | **Chat** | Talk to the chosen analyst, answer its questions and permission requests, and follow its work; [the next section](#the-chat-page) describes it |
| | **Activity** | Every analyst's events today, newest first, with an analyst filter and search |
| Memory | **Sessions** | Each day's conversation, the daily summaries, the notes, and a search of the analyst's memory |
| | **Files** | Edit your files and each Memory.md; accept or reject the analysts' proposals, shown as diffs |
| | **Checkpoints** | Every snapshot of an analyst's own files, and restoring one |
| Automation | **Schedule** | Jobs with their next three runs, run now, delete, new jobs, and the latest runs |
| | **Skills** | Each skill, how often it was used, and how often it was followed by trouble |
| | **Extensions** | Subagents, MCP servers and installed packages |
| System | **Models** | Each analyst's model order, today's token use and costs, including what DeepSeek charged, and Claude's subscription limits |
| | **Channels** | Telegram's state, codes waiting for approval, paired chats |
| | **Settings** | The configuration as the gateway read it, with secrets masked, and the standing "Always allow" permissions, each of which can be revoked |
| Apps | one entry per app | An installed package's web app, with its state and Start, Restart and Stop; the group appears only when a package brings an app |

## The chat page

The chat page has three parts: the conversation, the message box under it, and a side panel of cards on the right.

### The conversation

The analyst's answers are drawn as formatted text, with headings, lists, tables, links and code blocks that have a Copy button. Your own messages stay plain, as in Claude Code. Raw HTML inside an answer is shown as text and never run, because analysts read web pages and documents written by strangers.

While a turn runs, its last line shows what the analyst is doing, as Claude Code does: a spinning orange spark, a few words such as "Fetching a page" or "Running a command", and the seconds so far. A finished turn keeps its total time. Several tool calls in a row fold into one summary line, such as "Searched the web, ran a command (1 failed)", which opens to show each tool's card with its arguments and result. When a tool showed the model a picture, such as a screenshot, the picture appears under its card.

The chat stays at its newest line as it grows, unless you have scrolled up to read.

### The message box

The message box is one row of controls. The table below lists them from left to right.

| Control | What it does |
|---|---|
| Attach | Adds pictures or documents; dropping files on the box or pasting a picture also works, as [Pictures and documents](pictures-and-documents.md) explains |
| The text | Enter sends, Shift+Enter starts a new line, and `/` opens a menu of every [command](chat.md#slash-commands) and skill of the analyst, read from the gateway |
| Stop | A circle with a square, shown only while the analyst is working; it stops the running turn at once |
| Microphone | Fills the box as you speak, after any text already there |
| Send | An arrow, shown once there is something to send |

Below the box, a model menu lists the analyst's models in the order they are tried, then submenus of Claude's and DeepSeek's other models, then **Auto**. Choosing a model makes the analyst try it first from now on, as `/model` does. A different Claude model is switched inside the running conversation, so nothing is lost.

A question, plan or permission request from the analyst is docked above the message box until you answer it; [Questions, plans and permissions](questions-and-permissions.md) explains them.

!!! note "Where your voice goes"
    The microphone uses the browser's own speech recognition. In Chrome and Edge the audio is sent to Google's speech service, not through the gateway. Firefox has no speech recognition, so the button is disabled there.

### The side panel

The side panel on the right shows the chosen analyst at a glance. Each card can be folded, and the whole panel can be hidden from the header; the page remembers both choices.

| Card | What it shows |
|---|---|
| Analyst | Its state, its waiting triggers and its session |
| Model | The model that answered last, the one you chose to try first, and the fallback order |
| Context | How much of the context window is used, with one row per category, such as messages or tool definitions |
| Tools | The analyst's tools and its MCP servers' tools |
| Outputs | The files the analyst sent you |

Claude's context numbers are measured by Claude Code at the end of each turn. The other models have no such report, so their breakdown is estimated from the conversation and marked "estimated". `/context` gives the same read-out on Telegram.

## Creating and retiring analysts

The **Analysts** page is where you create, retire and restore analysts while the gateway runs. The list below describes each control.

- **New analyst** opens a form with four fields: Name, Source (a paper, link or title, optional), Project (what the analyst should study), and Instructions (anything else it should know or do, optional). The page checks the name as you type, using the gateway's rule, and shows the gateway's own reason if it refuses. **Create analyst** creates and starts the analyst, chooses it in the header and opens its chat, so you see its introduction arrive: it restates the project, proposes its first steps, and waits for you to say go.
- **Retire** on an analyst's card first asks for confirmation, explaining that the analyst stops answering messages, running its schedule and receiving heartbeats, while its files, memory and study stay in its folder. The button is hidden when only one analyst is running, because the last one cannot be retired. If the retired analyst was the one chosen in the header, the page switches to the first running analyst.
- **Retired analysts**, below the cards, lists every retired analyst with **Restore**, which starts it again with its memory and sessions.

The list of analysts refreshes at once when the gateway reports an `analyst_created`, `analyst_retired` or `analyst_sleeping` event, so a change made from Telegram or the terminal shows up without reloading the page. [Creating an analyst](../analysts/index.md#creating-an-analyst) describes the other ways to do the same.

## On a phone

At up to 760 pixels wide the page switches to a layout modelled on the Claude Android app: a ☰ menu that slides in, the analyst's name in the centre of the header, a rounded message box with the model chip beside **+**, and the side panel as a sheet that slides up. The same layout is what the [Android app](android-app.md) shows. On a phone, Enter adds a new line and the round button sends.

## Safety on the page

Restoring a checkpoint asks before acting, and says that the current files are snapshotted first, so the restore can itself be undone. Saving a Memory.md takes a checkpoint first, so the edit can be undone. Your own files, such as ResearchRules.md, are saved as you wrote them, and the analysts read them at their next turn.

## Building it

The page lives in `frontend/` (React 19, TypeScript and Vite 8). Answers are drawn with react-markdown, remark-gfm and highlight.js. After changing the page, build it again:

```bash
source ~/.nvm/nvm.sh && cd frontend && npm run build
```

`npm run dev` starts a development server on port 5176 with hot reload, which passes `/api` and `/ws` through to the running gateway.
