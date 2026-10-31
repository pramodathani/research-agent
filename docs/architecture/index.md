# Architecture

research-agent is one long-running process, the **gateway**. It owns every Research Analyst, serves the web page and the API, and runs the background loops that wake the Research Analysts. Nothing a package brings runs inside it: MCP servers, hooks and apps are separate programs.

## The parts

The table below lists the gateway's parts and the job of each.

| Part | Its job |
|---|---|
| Research Analyst runtime | One per Research Analyst: its queue of triggers, its turn runner, its steering inbox and its commands |
| Turn runners | The agent loop for Qwen, Gemma, DeepSeek and OpenAI-compatible servers; the Claude Code runner for Claude |
| Model router | One per Research Analyst: tries its models in order and falls back |
| Prompt builder | Turns your files, the Research Analyst's memory and the skills index into the instructions |
| Tool registry | The 50 tools, as schemas for the other models and as an in-process MCP server for Claude |
| Tool-call executor and permission gate | Runs each tool call, publishes it, and holds the calls listed in `[approvals]` until you allow them |
| MCP client manager | One connection per MCP server, shared by every Research Analyst; it leaves out each server's `disabled_tools`, such as the tradingmachine server's two account tools |
| Market data reader | Reads UBI for `export_instruments` and `export_prices`, through tradingmachine's client built from `tradingmachine_environment_file`, one request at a time for every Research Analyst |
| Gap register | Keeps `workspace/shared/tradingmachine_gaps.md`, the shared table of what tradingmachine lacks, and numbers the rows `record_gap` adds |
| Request store and responder | Keeps the Research Analysts' questions, plans and permission requests, and hands your answers back as new messages |
| Attachment store | Keeps the pictures and documents sent to or by each Research Analyst |
| Event bus | Carries every step of every turn to everything that listens |
| Journal | Writes every event, masked, one file per Research Analyst per day |
| Cron scheduler | Wakes the Research Analysts on the clock, in India time |
| Job watcher | Checks the Research Analysts' long jobs every 10 seconds and wakes a Research Analyst when one of its jobs ends |
| Telegram channel | Talks to paired phones, once switched on |
| Push channel | Sends notifications to the Android app through Firebase, once switched on |
| Gateway API | The HTTP routes and the event stream, behind the access token |

<figure class="diagram">
--8<-- "docs/assets/diagrams/gateway-api.svg"
<figcaption>Requests from the web page or a script reach each Research Analyst's parts and the shared parts through the route groups. The orange dots are a message to a Research Analyst and an answer to one of its requests; the blue dots are answers and live events.</figcaption>
</figure>

## The event bus

Every step of every turn is an event: a trigger received, a turn started, a tool called and its result, a model's usage, a model switch, a subagent started or finished, a cron job's result, a request to you, a text answer, a turn finished, and more. Each event names its Research Analyst. The journal, the usage tracker, the skill usage tracker, the hook runner, the Telegram channel and every open web page listen to the same bus, so adding a listener never changes a Research Analyst.

## The pages in this section

The table below lists the pages of this section and what each covers.

| Page | What it covers |
|---|---|
| [Gateway API](gateway-api.md) | Every HTTP route and the event stream |
| [Security](security.md) | What protects the secrets, your files and the machine |
| [Design choices](design-choices.md) | Why it is built the way it is |
