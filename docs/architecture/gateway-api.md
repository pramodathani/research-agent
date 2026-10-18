# Gateway API

The gateway listens on 127.0.0.1:8140. Every route under `/api` except `/api/health` needs the access token, sent as `Authorization: Bearer <token>`; a missing or wrong token gets 401. The web page uses exactly these routes, so anything it does can also be scripted.

```bash
TOKEN=$(grep ^RESEARCH_AGENT_GATEWAY_ACCESS_TOKEN .env | cut -d= -f2-)
curl -s -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8140/api/analysts
```

## Health

This route answers without the token, so a monitor can check the gateway.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/health` | Is the gateway running, and each analyst's state | no |

## Analysts

These routes read and control one analyst, and send it messages and files.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/analysts` | Every analyst's state, models and session | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}` | One analyst, with its persona | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/context` | How full the context window is, by category, and the analyst's tools | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/commands` | The analyst's slash commands and usable skills, each with its usage, what it does, and whether it is answered at once, beside the running turn, or queued; the web page's and the terminal's command menus read it | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/model` | Try one model first from now on, optionally another of its provider's models, or go back to the configured order, as `/model` does | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/messages` | Queue a message or slash command, with `attachment_ids` naming uploaded files; the answer arrives as events | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/attachments` | Upload one picture or document (a form with a `file` field); answers its attachment | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/attachments/{attachment}` | The uploaded file itself | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/pictures/{path}` | A picture inside the analyst's folder, such as a screenshot in a tool card | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/pause` | Stop the analyst asking its models | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/resume` | Start it again | yes |

## Creating, retiring and restoring analysts

These routes change which analysts exist, while the gateway runs. A refused request, such as a name that is invalid or already taken, an unknown backend, or retiring the last running analyst, gets status 400 with the reason in `detail`.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/analyst-records` | Every analyst's record, retired ones included, oldest first, each with `running` saying whether it runs now | yes |
| <span class="method post">POST</span> | `/api/analysts` | Create an analyst and start it; answers its record with status 201 | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/retire` | Stop an analyst and mark it retired; its files stay | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/restore` | Bring a retired analyst back, with its memory and sessions | yes |
| <span class="method get">GET</span> | `/api/projects` | The ten project stages, and every project analyst's stage, history, waiting gate card and site preview address | yes |
| <span class="method get">GET</span> | `/preview/{analyst}/{key}/{path}` | A file of the analyst's study site, for the site preview; the key in the address stands in for the access token | no |
| <span class="method post">POST</span> | `/api/projects/{analyst}/stage` | Put a project in any stage, with `stage` and an optional `reason`, as [Projects and stages](../analysts/projects.md) describes | yes |

The body of `POST /api/analysts` holds the fields in the table below. The records have their own address, `/api/analyst-records`, because `/api/analysts/records` would be read as an analyst named "records".

| Field | Needed | Meaning |
|---|---|---|
| `name` | yes | Lower-case letters, digits, hyphens and underscores, starting with a letter, at most 40 characters |
| `project` | yes | What the analyst will work on, up to 4,000 characters |
| `source` | no | The paper, link or title the project starts from |
| `instructions` | no | Anything else the analyst should know or do; it goes into the analyst's `Persona.md` |
| `backend_order` | no | The backends to use, most preferred first; empty or left out means `[analysts] backend_order` |
| `introduce` | no | Whether to ask the analyst at once to restate its project and propose its first steps; `true` unless given |

The example below creates an analyst from a script.

```bash
curl -s -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name": "momentum", "project": "Recreate Jegadeesh and Titman (1993) momentum for NSE shares", "source": "Jegadeesh and Titman (1993)"}' \
  http://127.0.0.1:8140/api/analysts
```

## Questions, plans and permissions

These routes list the analysts' requests to you and answer them.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/requests` | The analysts' waiting requests, or all of them with `status=all` | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/answer` | Answer a question | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/plan` | Approve a plan, or ask for changes | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/permission` | Allow a held call once or always, or deny it | yes |
| <span class="method post">POST</span> | `/api/requests/{request}/dismiss` | Close a request without answering | yes |
| <span class="method get">GET</span> | `/api/permissions` | The standing "Always allow" permissions | yes |
| <span class="method post">POST</span> | `/api/permissions/revoke` | Make an analyst ask again before using a tool | yes |

Each answer is handed to the analyst as a new message; the analyst never waited for it. An answer is recorded as given "via web" unless the client sends the header `X-Research-Agent-Client: terminal`, which the terminal program does; any other value counts as web.

## Memory and the journal

These routes read an analyst's sessions, summaries, notes and journal.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/analysts/{analyst}/sessions` | The analyst's sessions | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/sessions/{session}` | One session's exchanges | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/summaries` | The daily summaries | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/notes` | The notes files | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/search` | Search the analyst's memory | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/journal` | One day of the analyst's journal | yes |
| <span class="method get">GET</span> | `/api/journal` | One day of the gateway's own journal | yes |

## Your files and proposals

These routes read and save your files, and decide the analysts' proposals.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/files` | The files you may edit | yes |
| <span class="method get">GET</span> | `/api/files/content` | One file's text | yes |
| <span class="method put">PUT</span> | `/api/files/content` | Save one file; a Memory.md is checkpointed first | yes |
| <span class="method get">GET</span> | `/api/proposals` | Every proposal, with its diff | yes |
| <span class="method post">POST</span> | `/api/proposals/{proposal}/accept` | Apply a proposal | yes |
| <span class="method post">POST</span> | `/api/proposals/{proposal}/reject` | Reject it | yes |

## Schedule

These routes manage an analyst's scheduled jobs.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/analysts/{analyst}/jobs` | The analyst's jobs with their next runs, and the latest runs | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/jobs` | Create a job | yes |
| <span class="method delete">DELETE</span> | `/api/analysts/{analyst}/jobs/{job}` | Delete one of your jobs | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/jobs/{job}/run` | Start a job now | yes |

## Extensions and checkpoints

These routes list skills, subagents, MCP servers and packages, and restore an analyst's checkpoints.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/analysts/{analyst}/skills` | The analyst's skills with their usage | yes |
| <span class="method get">GET</span> | `/api/subagents` | The subagent definitions | yes |
| <span class="method get">GET</span> | `/api/mcp` | Each MCP server's state and tools | yes |
| <span class="method get">GET</span> | `/api/packages` | The installed packages | yes |
| <span class="method get">GET</span> | `/api/analysts/{analyst}/checkpoints` | The analyst's checkpoints | yes |
| <span class="method post">POST</span> | `/api/analysts/{analyst}/checkpoints/{checkpoint}/restore` | Restore one | yes |

## System

These routes report usage and the configuration.

| Method | Route | What it does | Token |
|---|---|---|---|
| <span class="method get">GET</span> | `/api/usage` | Today's tokens per analyst and model, and Claude's limits | yes |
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
| <span class="method post">POST</span> | `/hooks/wake/{analyst}` | Wake an analyst from a script or another service | webhook token |

## The event stream

`/ws/events?token=<token>` is a WebSocket that sends every event as JSON as it happens: its `kind`, its `analyst`, its `payload` and its `created_at`. Add `&analyst=general` to receive one analyst's events and the events that belong to no analyst. A wrong token closes the connection with code 1008. Changes to the roster arrive as events too: `analyst_created` when an analyst is created or restored, `analyst_retired` when one is retired, and `analyst_sleeping` when an idle analyst falls asleep, as [The analysts](../analysts/index.md#what-an-analyst-is-doing) describes.

```json
{"kind": "tool_call", "analyst": "general", "payload": {"trigger_id": "c38a67fb...", "call_id": "f60067d3...", "name": "get_time", "arguments": {}}, "created_at": "2026-10-16T19:35:41.662832+00:00"}
```

Every other address that is not under `/api`, `/ws` or `/hooks` is answered with the web page.
