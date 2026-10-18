# Security

research-agent runs a shell, browses the web and reads text written by strangers, such as papers and web pages, without asking you before each step. It has no tools that place orders or read a broker account. The table below lists what protects each thing that matters.

| What is protected | By what |
|---|---|
| Your instructions | Your files are read-only to the analysts; they can only propose changes, which you accept |
| The machine | Each analyst's bash runs in a bwrap sandbox that may write only its scratch folder, with credential folders, every `.env` under `~/Projects` and UBI's folder hidden, and an empty environment |
| The local network | The address guard: the browser and `web_fetch` reach only public internet addresses, checked again at each redirect |
| The gateway | Bound to 127.0.0.1; every API route except health needs the access token; the web page keeps the token in your browser only |
| Secrets | Masked in logs, journals, the live stream and the configuration page, including the secrets in tradingmachine's `.env` and the Telegram bot token inside request addresses |
| The Claude subscription | `ANTHROPIC_API_KEY` is removed from Claude Code's environment, so the API is never billed by mistake; Claude Code's own tools are switched off and a hook allows only research-agent's |
| Against planted instructions | Text from the web, MCP servers, the knowledge base, uploaded documents and imported skills is labelled as untrusted data, and the files the analysts read are scanned |
| Publishing and real orders | Agents.md and ResearchRules.md forbid pushing, publishing or placing a real order without your approval of that exact action |
| The Android app | It reaches the gateway only over Tailscale, through `tailscale serve`, so the gateway still listens on 127.0.0.1; it signs in with the same access token, kept on the phone; the API answers cross-origin calls only from `[gateway] allowed_origins`, without cookies; debug builds alone may use plain HTTP, and only to `localhost` |
| Notifications | Switched off today; once on, phones register with the access token, the API never returns their Firebase tokens, and the Firebase key lives outside the repository, readable only by you |
| Telegram | Switched off today; once on, only paired chats are obeyed, pairing needs a code approved on this machine, codes expire in an hour, and strangers are logged |
| Packages | Nothing a package brings runs inside the gateway; app controls are limited to the systemd units installed packages name, as your user, never as root |
| Actions you want to see first | The tools in `[approvals]` are held by research-agent itself, not by the model, and run only as called, only if you allow them, and only within `expiry_minutes` |
| The web page against hostile text | An analyst's answer is drawn as Markdown, and any raw HTML in it is shown as text and never run |
| Mistakes on the web page | Memory.md edits and checkpoint restores are checkpointed first, so they can be undone |

## What is deliberately not protected

The analysts have network access from their shell, because they download papers and data. They can read the project's code and your files, because they need to understand their own tools and your instructions. They act without approval between the decisions that are yours, because that is the purpose of the harness; ResearchRules.md and Agents.md say which decisions those are, and `[approvals]` is where you choose actions to see first. The publishing and order rules are instructions the model follows, not limits enforced in code, so `[approvals]` is the place for any tool you want held whatever the model decides. Voice input in Chat uses the browser's speech recognition, so in Chrome your spoken words go to Google; the Android app uses the phone's speech recognizer, which on most phones is also Google's. Once notifications are on, the text of every app notification passes through Google's Firebase servers.
