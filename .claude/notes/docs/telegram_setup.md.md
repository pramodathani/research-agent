# telegram_setup.md

Written for a user who has never used Telegram, as trading-agent's plan required, and kept in the repository so it can be followed again on another phone. It explains the moving parts in one paragraph first, then goes step by step: install, BotFather, token into .env, enable, doctor, pair, try, choose notifications, and what to do when something goes wrong.

It warns that look-alike BotFather accounts exist and that the token is a password not to be pasted into a chat with Claude.

## research-agent's copy, since 2026-10-18

research-agent ships with `[telegram] enabled = false`, because it must not share trading-agent's bot: Telegram hands each update to only one long-polling client, so two gateways on one token take turns receiving messages and log `Conflict: terminated by other getUpdates request`. The guide therefore opens with a note saying Telegram is off until research-agent has its own bot, and step 2 says to create a new one.

The trading commands (`/positions`, `/pnl`, `/kill`) and the trading notifications (`fills`, `rejections`, `alerts`, `halts`) were removed from the code on 2026-10-18 and from the guide with them, leaving six notification kinds. The guide's path stays `docs/telegram_setup.md`, because the doctor's messages name it.

`telegram.svg`, which existed but was not used on any page, was updated and added to the "How it works" section.
