# Gateway API

The gateway listens on 127.0.0.1:8140. Every route under `/api` except `/api/health` needs the access token, sent as `Authorization: Bearer <token>`; a missing or wrong token gets 401. The web page uses exactly these routes, so anything it does can also be scripted.

```bash
TOKEN=$(grep ^RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN .env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8140/api/research-analysts
```

## Health

This route answers without the token, so a monitor can check the gateway.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/health` | Is the gateway running, and each Research Analyst's state | no |

## Research Analysts

These routes read and control one Research Analyst, and send it messages and files.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/research-analysts` | Every Research Analyst's state, models and session | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}` | One Research Analyst, with its persona | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/context` | How full the context window is, by category, and the Research Analyst's tools | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/commands` | The Research Analyst's slash commands and usable skills, each with its usage, what it does, and whether it is answered at once, beside the running turn, or queued; the web page's and the terminal's command menus read it | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/model` | Try one model first from now on, optionally another of its provider's models, or go back to the configured order, as `/model` does | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/messages` | Queue a message or slash command, with `attachment_ids` naming uploaded files; the answer arrives as events | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/attachments` | Upload one picture or document (a form with a `file` field); answers its attachment | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/attachments/{attachment}` | The uploaded file itself | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/pictures/{path}` | A picture inside the Research Analyst's folder, such as a screenshot in a tool card | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/pause` | Stop the Research Analyst asking its models | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/resume` | Start it again | yes |

## Creating, retiring and restoring Research Analysts

These routes change which Research Analysts exist, while the gateway runs. A refused request, such as a name that is invalid or already taken, an unknown backend, or retiring the last running Research Analyst, gets status 400 with the reason in `detail`.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/research-analyst-records` | Every Research Analyst's record, retired ones included, oldest first, each with `running` saying whether it runs now | yes |
| <span class="method post">POST</span> | `/api/research-analysts` | Create a Research Analyst and start it; answers its record with status 201 | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/retire` | Stop a Research Analyst and mark it retired; its files stay | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/restore` | Bring a retired Research Analyst back, with its memory and sessions | yes |
| <span class="method get">GET</span> | `/api/projects` | The ten project stages, and every project Research Analyst's stage, history, waiting gate card and site preview address | yes |
| <span class="method get">GET</span> | `/preview/{research_analyst}/{key}/{path}` | A file of the Research Analyst's study site, for the site preview; the key in the address stands in for the access token | no |
| <span class="method post">POST</span> | `/api/projects/{research_analyst}/stage` | Put a project in any stage, with `stage` and an optional `reason`, as [Projects and stages](../research_analysts/projects.md) describes | yes |

The body of `POST /api/research-analysts` holds the fields in the table below. The records have their own address, `/api/research-analyst-records`, because `/api/research-analysts/records` would be read as a Research Analyst named "records".

| Field | Needed | Meaning |
|---|---|---|
| `name` | yes | Lower-case letters, digits, hyphens and underscores, starting with a letter, at most 200 characters |
| `project` | yes | What the Research Analyst will work on, up to 4,000 characters |
| `source` | no | The paper, link or title the project starts from |
| `instructions` | no | Anything else the Research Analyst should know or do; it goes into the Research Analyst's `Persona.md` |
| `backend_order` | no | The backends to use, most preferred first; empty or left out means `[research_analysts] backend_order` |
| `introduce` | no | Whether to ask the Research Analyst at once to restate its project and propose its first steps; `true` unless given |

The example below creates a Research Analyst from a script.

```bash
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name": "momentum", "project": "Recreate Jegadeesh and Titman (1993) momentum for NSE shares", "source": "Jegadeesh and Titman (1993)"}' \
  http://127.0.0.1:8140/api/research-analysts
```

## Questions, plans and permissions

These routes list the Research Analysts' requests to you and answer them.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/requests` | The Research Analysts' waiting requests, or all of them with `status=all` | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/answer` | Answer a question | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/plan` | Approve a plan, or ask for changes | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/permission` | Allow a held call once or always, or deny it | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/dismiss` | Close a request without answering | yes |
| <span class="method get">GET</span> | `/api/permissions` | The standing "Always allow" permissions | yes |
| <span class="method post">POST</span> | `/api/permissions/revoke` | Make a Research Analyst ask again before using a tool | yes |

Each answer is handed to the Research Analyst as a new message; the Research Analyst never waited for it. An answer is recorded as given "via web" unless the client sends the header `X-Research-Agent-Client: terminal`, which the terminal program does; any other value counts as web.

## Memory and the journal

These routes read a Research Analyst's sessions, summaries, notes and journal.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/sessions` | The Research Analyst's sessions | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/sessions/{session}` | One session's exchanges | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/summaries` | The daily summaries | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/notes` | The notes files | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/search` | Search the Research Analyst's memory | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/journal` | One day of the Research Analyst's journal | yes |
| <span class="method get">GET</span> | `/api/journal` | One day of the gateway's own journal | yes |

## Your files and proposals

These routes read and save your files, and decide the Research Analysts' proposals.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/files` | The files you may edit | yes |
| <span class="method get">GET</span> | `/api/files/content` | One file's text | yes |
| <span class="method put">PUT</span> | `/api/files/content` | Save one file; a Memory.md is checkpointed first | yes |
| <span class="method get">GET</span> | `/api/proposals` | Every proposal, with its diff | yes |
| <span class="method post">POST</span> | `/api/proposals/{proposal}/accept` | Apply a proposal | yes |
| <span class="method post">POST</span> | `/api/proposals/{proposal}/reject` | Reject it | yes |

## Schedule

These routes manage a Research Analyst's scheduled jobs.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/jobs` | The Research Analyst's jobs with their next runs, and the latest runs | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/jobs` | Create a job | yes |
| <span class="method delete">DELETE</span> | `/api/research-analysts/{research_analyst}/jobs/{job}` | Delete one of your jobs | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/jobs/{job}/run` | Start a job now | yes |

## Extensions and checkpoints

These routes list skills, subagents, MCP servers and packages, and restore a Research Analyst's checkpoints.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/skills` | The Research Analyst's skills with their usage | yes |
| <span class="method get">GET</span> | `/api/subagents` | The subagent definitions | yes |
| <span class="method get">GET</span> | `/api/mcp` | Each MCP server's state and tools | yes |
| <span class="method get">GET</span> | `/api/packages` | The installed packages | yes |
| <span class="method get">GET</span> | `/api/research-analysts/{research_analyst}/checkpoints` | The Research Analyst's checkpoints | yes |
| <span class="method post">POST</span> | `/api/research-analysts/{research_analyst}/checkpoints/{checkpoint}/restore` | Restore one | yes |

## System

These routes report usage and the configuration.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/usage` | Today's tokens per Research Analyst and model, and Claude's limits | yes |
| <span class="method get">GET</span> | `/api/configuration` | The configuration, with secrets masked | yes |

## Channels and apps

These routes manage Telegram pairings, the phones registered for notifications, and the packages' apps.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/channels` | Telegram's state, waiting codes and paired chats | yes |
| <span class="method post">POST</span> | `/api/channels/telegram/pairings/{code}/approve` | Pair the chat that was given a code | yes |
| <span class="method delete">DELETE</span> | `/api/channels/telegram/chats/{chat}` | Unpair a chat | yes |
| <span class="method get">GET</span> | `/api/devices` | Whether app notifications are on, and the registered phones, without their Firebase tokens | yes |
| <span class="method post">POST</span> | `/api/devices` | Register a phone's Firebase token for notifications | yes |
| <span class="method delete">DELETE</span> | `/api/devices/{device}` | Remove a phone | yes |
| <span class="method post">POST</span> | `/api/devices/{device}/test` | Send a test notification to one phone | yes |
| <span class="method get">GET</span> | `/api/apps` | The packages' apps and their state | yes |
| <span class="method post">POST</span> | `/api/apps/{package}/{action}` | Start, stop or restart an app's unit | yes |

## Webhooks

This route takes the webhook token instead of the access token, as [Scheduling and webhooks](../agent/scheduling.md#webhooks) explains.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method post">POST</span> | `/hooks/wake/{research_analyst}` | Wake a Research Analyst from a script or another service | webhook token |

## The event stream

`/ws/events?token=<token>` is a WebSocket that sends every event as JSON as it happens: its `kind`, its `research_analyst`, its `payload` and its `created_at`. Add `&research_analyst=general` to receive one Research Analyst's events and the events that belong to no Research Analyst. A wrong token closes the connection with code 1008. Changes to the roster arrive as events too: `research_analyst_created` when a Research Analyst is created or restored, `research_analyst_retired` when one is retired, and `research_analyst_sleeping` when an idle Research Analyst falls asleep, as [The Research Analysts](../research_analysts/index.md#what-a-research-analyst-is-doing) describes.

```json
{"kind": "tool_call", "research_analyst": "general", "payload": {"trigger_id": "c38a67fb...", "call_id": "f60067d3...", "name": "get_time", "arguments": {}}, "created_at": "2026-10-16T19:35:41.662832+00:00"}
```

Every other address that is not under `/api`, `/ws` or `/hooks` is answered with the web page.
