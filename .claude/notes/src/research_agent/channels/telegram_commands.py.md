# telegram_commands.py

/status and /pause are answered by code with no model, as the plan asked. These are the commands needed when things go wrong, which is exactly when models may be unavailable or slow. /analyst, /resume, /help and /start are added because a chat needs them, and /approve and /deny decide held requests.

## Names that clash with the analysts' own commands

/status here describes every analyst, because on a phone the whole picture is what matters; the analyst's own /status, which describes one analyst's models, is still on the web page. Every other slash command, such as /stop, /usage, /model and /compact, is passed to the chat's analyst unchanged.

## /pause all

Pausing every analyst from a phone in one message stops every analyst asking a model until /resume, without stopping the gateway.

Group chats add `@botname` to commands; that suffix is ignored. docs/telegram_setup.md tells the user to stop the bot joining groups anyway.

## Command menu and help, since 2026-10-18

`menu()` gives the list Telegram shows when the user types a slash. It mixes Telegram's own commands with the analyst commands that are passed through, because the user cannot tell the two apart on the phone. Telegram requires names without the slash, lowercase, at most 32 characters, and descriptions of 1 to 256 characters; a test checks this.

`/help` now lists the analyst commands too, instead of naming only three of them.

The Telegram versions of `/status`, `/help`, `/pause` and `/resume` shadow the analyst versions of the same names. That is deliberate, because the Telegram ones cover every analyst, which is what matters on the phone.

## /approve and /deny, since 2026-10-18

These copy the typed approvals of OpenClaw (`/approve`) and Hermes (`/approve`, `/deny`). They decide a permission request, for a tool listed in `[approvals] tools`, without the buttons, for a Telegram client where buttons fail or were scrolled far away.

They call `UserRequestResponder.decide_permission` with `via='telegram'`, the same path as the buttons, so the decision, the run of the held call, the standing grant for "always" and the message to the analyst all behave identically. The buttons message is closed by the `user_response` event as usual.

The id may be left out when one permission request is waiting, which is the usual case, and may be shortened to its last six characters, the random part of `20261018-093012-a1b2c3`. When several are waiting and none is named, the reply lists them with their short ids rather than guessing, because approving the wrong request could run the wrong analyst's action.

A first word that is not a waiting id is read as the reason for `/deny` (or "always" for `/approve`), so `/deny too risky` works with one request waiting.

A request past its expiry but not yet marked expired is refused by the responder, and the error is passed on in the reply.

Known limit: when an analyst's question is waiting for a typed "Other" answer, the channel takes the next text as that answer before it checks for commands (`telegram_channel.py`), so `/approve` typed then is taken as the answer. That order was chosen with the question feature and is unchanged.

## History

The plan had also asked for /positions, /pnl and /kill. /kill needed the word CONFIRM so that a tap on a suggested command could not fire it, called the same kill switch as the loss limit and the web page, and was a dry run in dry_run mode. /status also showed the trading mode, the account balance, today's profit or loss and any halts. Until 2026-10-18 the only tool that needed permission was `flatten_analyst`.

On 2026-10-18, when trading-agent was turned into research-agent, /positions, /pnl and /kill were removed, together with the /review entry of the menu and help, and /status stopped reading the account. The constructor no longer takes the shared parts, the mode or a clock.

## Creating analysts from Telegram (Phase 1, 2026-10-18)

`/create <name> <project>`, `/analysts`, `/retire <name>` and `/restore <name>` were added so analysts can be created and managed from the phone. They are answered by code through the analyst registry, like the other commands here, so they work while every model is down.

`/create` takes the first word as the name and the rest as the project; a source can go in the project text. The chat is switched to the new analyst at once. The registry's own introduction is not used, because the channel sends an answer only to the chat whose message started the turn, and a turn the registry starts belongs to no chat. Instead the command creates the analyst with `introduce=False` and records the asking chat; the channel collects these with `take_introductions()` and sends the introduction as that chat's message, so the analyst's reply arrives in the chat that asked. A test drives `/create`, `/analysts` and `/retire` through the channel against a real registry.

`/retire` asks for no confirmation, because retiring keeps every file and `/restore` undoes it.


The command was first named `/new`, but the analysts' own `/new` (start a fresh conversation) has the same name, and the channel answers its own commands first, so the analyst's `/new` could no longer be sent from Telegram. It was renamed `/create` the same day, before research-agent's bot existed.
