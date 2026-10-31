# telegram_setup.md

Written for a user who has never used Telegram, as trading-agent's plan required, and kept in the repository so it can be followed again on another phone. It explains the moving parts in one paragraph first, then goes step by step: install, BotFather, token into .env, enable, doctor, pair, try, choose notifications, and what to do when something goes wrong.

It warns that look-alike BotFather accounts exist and that the token is a password not to be pasted into a chat with Claude.

## research-agent's copy, since 2026-10-18

research-agent ships with `[telegram] enabled = false`, because it must not share trading-agent's bot: Telegram hands each update to only one long-polling client, so two gateways on one token take turns receiving messages and log `Conflict: terminated by other getUpdates request`. The guide therefore opens with a note saying Telegram is off until research-agent has its own bot, and step 2 says to create a new one.

The trading commands (`/positions`, `/pnl`, `/kill`) and the trading notifications (`fills`, `rejections`, `alerts`, `halts`) were removed from the code on 2026-10-18 and from the guide with them, leaving six notification kinds. The guide's path stays `docs/telegram_setup.md`, because the doctor's messages name it.

`telegram.svg`, which existed but was not used on any page, was updated and added to the "How it works" section.

## Phase 1 Research Analyst commands, 2026-10-18

Step 6's table gained `/research_analysts`, `/create <name> <project>`, `/retire <name>` and `/restore <name>`, which `channels/telegram_commands.py` answers by code through the Research Analyst registry. The create command was first `/new`, which hid the Research Analyst's own `/new` (start a fresh conversation) from Telegram; when the docs pass found this on 2026-10-18 the command was renamed `/create`, and the guide now says the Research Analyst's `/new` is passed on like its other commands.

## Long jobs, 2026-10-18

The `research_analyst_reports` row now includes the end of a long job, because `channels/notification_formatter.py` counts the `job` trigger source among the report sources.

## Switched on, noted 2026-10-18

The opening note said Telegram was off until research-agent had its own bot. Commit 4eb5ff7 switched it on with @pramod_research_agent_bot, and the doctor reported the bot and a paired chat on 2026-10-18, so the note now says it is on and keeps the reason it needs its own bot.
