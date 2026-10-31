# The web page

The gateway serves the web page at <http://127.0.0.1:8140>. It asks once for the access token, the value of `RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN` in `.env`, and keeps it in that browser. Its look is copied from Claude Code on the web: the colours, sizes and spacing were measured from Claude Code in both themes, and the page is shown 10% larger, as Chrome shows claude.ai, so the two look the same size side by side.

The header shows the Research Analyst that the research-analyst-specific pages follow, chosen from a menu that also shows each Research Analyst's state. A sleeping Research Analyst is shown as "sleeping — wakes on your next message", and one held back by `[research_analysts] maximum_running` as "waiting for a turn slot"; [The Research Analysts](../research_analysts/index.md#what-a-research-analyst-is-doing) explains every state. The header also says whether the live connection is up. On the Chat page it has a button that shows or hides the side panel.

<figure class="diagram">
--8<-- "docs/assets/diagrams/web-page.svg"
<figcaption>The page loads once from the gateway. Orange dots are requests, each carrying the token; blue dots are the page and the live events coming back over one connection that every page shares.</figcaption>
</figure>

## The pages

The left sidebar groups the pages, and its foot has the theme switch and **Forget token**. The table below says what each page is for.

| Group | Page | What you can do there |
|---|---|---|
| Work | **Research Analysts** | One card per Research Analyst: its state, waiting triggers, project and source, models in the order tried, its session, and the last thing it did; Chat, Pause or Resume, and Retire. **New Research Analyst** creates a Research Analyst, and **Retired Research Analysts** lists the retired ones with **Restore**; [the section below](#creating-and-retiring-research-analysts) describes them |
| | **Chat** | Talk to the chosen Research Analyst, answer its questions and permission requests, and follow its work; [the next section](#the-chat-page) describes it |
| | **Activity** | Every Research Analyst's events today, newest first, with a Research Analyst filter and search |
| Memory | **Sessions** | Each day's conversation, the daily summaries, the notes, and a search of the Research Analyst's memory |
| | **Files** | Edit your files and each Memory.md; accept or reject the Research Analysts' proposals, shown as diffs |
| | **Checkpoints** | Every snapshot of a Research Analyst's own files, and restoring one |
| Automation | **Schedule** | Jobs with their next three runs, run now, delete, new jobs, and the latest runs |
| | **Skills** | Each skill, how often it was used, and how often it was followed by trouble |
| | **Extensions** | Subagents, MCP servers and installed packages |
| System | **Models** | Each Research Analyst's model order, today's token use and costs, including what DeepSeek charged, and Claude's subscription limits |
| | **Channels** | Telegram's state, codes waiting for approval, paired chats |
| | **Settings** | The configuration as the gateway read it, with secrets masked, and the standing "Always allow" permissions, each of which can be revoked |
| Apps | one entry per app | An installed package's web app, with its state and Start, Restart and Stop; the group appears only when a package brings an app |

## The chat page

The chat page has three parts: the conversation, the message box under it, and a side panel of cards on the right.

### The conversation

The Research Analyst's answers are drawn as formatted text, with headings, lists, tables, links and code blocks that have a Copy button. Your own messages stay plain, as in Claude Code. Raw HTML inside an answer is shown as text and never run, because Research Analysts read web pages and documents written by strangers.

While a turn runs, its last line shows what the Research Analyst is doing, as Claude Code does: a spinning orange spark, a few words such as "Fetching a page" or "Running a command", and the seconds so far. A finished turn keeps its total time. Several tool calls in a row fold into one summary line, such as "Searched the web, ran a command (1 failed)", which opens to show each tool's card with its arguments and result. When a tool showed the model a picture, such as a screenshot, the picture appears under its card.

The chat stays at its newest line as it grows, unless you have scrolled up to read.

### The message box

The message box is one row of controls. The table below lists them from left to right.

| Control | What it does |
|---|---|
| Attach | Adds pictures or documents; dropping files on the box or pasting a picture also works, as [Pictures and documents](pictures-and-documents.md) explains |
| The text | Enter sends, Shift+Enter starts a new line, and `/` opens a menu of every [command](chat.md#slash-commands) and skill of the Research Analyst, read from the gateway |
| Stop | A circle with a square, shown only while the Research Analyst is working; it stops the running turn at once |
| Microphone | Fills the box as you speak, after any text already there |
| Send | An arrow, shown once there is something to send |

Below the box, a model menu lists the Research Analyst's models in the order they are tried, then submenus of Claude's and DeepSeek's other models, then **Auto**. Choosing a model makes the Research Analyst try it first from now on, as `/model` does. A different Claude model is switched inside the running conversation, so nothing is lost.

A question, plan or permission request from the Research Analyst is docked above the message box until you answer it; [Questions, plans and permissions](questions-and-permissions.md) explains them.

!!! note "Where your voice goes"
    The microphone uses the browser's own speech recognition. In Chrome and Edge the audio is sent to Google's speech service, not through the gateway. Firefox has no speech recognition, so the button is disabled there.

### The side panel

The side panel on the right shows the chosen Research Analyst at a glance. Each card can be folded, and the whole panel can be hidden from the header; the page remembers both choices.

| Card | What it shows |
|---|---|
| Research Analyst | Its state, its waiting triggers and its session |
| Model | The model that answered last, the one you chose to try first, and the fallback order |
| Context | How much of the context window is used, with one row per category, such as messages or tool definitions |
| Tools | The Research Analyst's tools and its MCP servers' tools |
| Outputs | The files the Research Analyst sent you |

Claude's context numbers are measured by Claude Code at the end of each turn. The other models have no such report, so their breakdown is estimated from the conversation and marked "estimated". `/context` gives the same read-out on Telegram.

## Creating and retiring Research Analysts

The **Research Analysts** page is where you create, retire and restore Research Analysts while the gateway runs. The list below describes each control.

- **New Research Analyst** opens a form with four fields: Name, Source (a paper, link or title, optional), Project (what the Research Analyst should study), and Instructions (anything else it should know or do, optional). The page checks the name as you type, using the gateway's rule, and shows the gateway's own reason if it refuses. **Create Research Analyst** creates and starts the Research Analyst, chooses it in the header and opens its chat, so you see its introduction arrive: it restates the project, proposes its first steps, and waits for you to say go.
- **Retire** on a Research Analyst's card first asks for confirmation, explaining that the Research Analyst stops answering messages, running its schedule and receiving heartbeats, while its files, memory and study stay in its folder. The button is hidden when only one Research Analyst is running, because the last one cannot be retired. If the retired Research Analyst was the one chosen in the header, the page switches to the first running Research Analyst.
- **Retired Research Analysts**, below the cards, lists every retired Research Analyst with **Restore**, which starts it again with its memory and sessions.

The list of Research Analysts refreshes at once when the gateway reports an `research_analyst_created`, `research_analyst_retired` or `research_analyst_sleeping` event, so a change made from Telegram or the terminal shows up without reloading the page. [Creating a Research Analyst](../research_analysts/index.md#creating-a-research-analyst) describes the other ways to do the same.

## On a phone

At up to 760 pixels wide the page switches to a layout modelled on the Claude Android app: a ☰ menu that slides in, the Research Analyst's name in the centre of the header, a rounded message box with the model chip beside **+**, and the side panel as a sheet that slides up. The same layout is what the [Android app](android-app.md) shows. On a phone, Enter adds a new line and the round button sends.

## Safety on the page

Restoring a checkpoint asks before acting, and says that the current files are snapshotted first, so the restore can itself be undone. Saving a Memory.md takes a checkpoint first, so the edit can be undone. Your own files, such as ResearchRules.md, are saved as you wrote them, and the Research Analysts read them at their next turn.

## Building it

The page lives in `frontend/` (React 19, TypeScript and Vite 8). Answers are drawn with react-markdown, remark-gfm and highlight.js. After changing the page, build it again:

```bash
source ~/.nvm/nvm.sh && cd frontend && npm run build
```

`npm run dev` starts a development server on port 5176 with hot reload, which passes `/api` and `/ws` through to the running gateway.
