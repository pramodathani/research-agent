# Setting up Telegram

This guide connects research-agent to Telegram, so you can talk to the Research Analysts from your phone and hear from them when they report something at a scheduled check, finish a job, or need a decision from you. It assumes you have never used Telegram before. It takes about fifteen minutes.

!!! note "Telegram is switched on"
    research-agent was copied from trading-agent, which already has a Telegram bot. The two programs cannot share that bot, because Telegram gives each bot's messages to only one program at a time, so research-agent has a bot of its own, @pramod_research_agent_bot, made with the steps below. `[telegram] enabled` has been `true` in `research_agent.toml` since 18 October 2026. On another machine, `[telegram] enabled` stays `false` until you make a bot, and the doctor reports Telegram as switched off.

## How it works, in one paragraph

Telegram lets anyone create a *bot*: an account that a program, rather than a person, sends messages from. You create a bot for research-agent with Telegram's own bot-making account, called BotFather, and BotFather gives you a *token*, which is the bot's password. research-agent uses the token to read the messages you send the bot and to answer them. It asks Telegram for new messages every few seconds, so your computer needs no open port and no public address. Because anyone in the world can find a bot and message it, the bot obeys only the chats you *pair* by approving a code on your computer.

The diagram below shows the parts and how a message travels between them.

<figure class="diagram">
--8<-- "docs/assets/diagrams/telegram.svg"
<figcaption>The orange dot is your message, which the gateway fetches from Telegram and gives to the chat's Research Analyst once the chat is paired. The blue dot is the Research Analyst's answer, or a notification, going back to your phone.</figcaption>
</figure>

## 1. Install Telegram and create an account

1. On your phone, install **Telegram** from the Play Store (Android) or the App Store (iPhone). The publisher is Telegram FZ-LLC.
2. Open it, tap **Start Messaging**, and enter your phone number. Telegram sends a code by SMS or as a Telegram message; type it in.
3. Enter a first name. A last name and a photo are optional.

You can also use Telegram on this computer at <https://web.telegram.org>, signing in with the same phone number, but the phone is enough. If you already use Telegram for trading-agent, skip this step.

## 2. Create the bot with BotFather

1. In Telegram, tap the search icon and type `BotFather`. Open the account named **BotFather** with the username **@BotFather** and a blue tick next to the name. Other accounts with similar names are imitations; ignore them.
2. Tap **Start**.
3. Send `/newbot`. This creates a new bot, separate from trading-agent's.
4. BotFather asks for a **name**. This is what you see at the top of the chat, and it can be anything, such as `Pramod's research agent`.
5. BotFather asks for a **username**. It must be unique across Telegram and end in `bot`, such as `pramod_research_agent_bot`. If it is taken, try another.
6. BotFather replies with a message that contains the **token**, a long line such as `123456789:AAH...`. Keep this message private.

The token is the bot's password. Anyone who has it can read what you send the bot and send messages that look like they come from it. They still could not command the Research Analysts, because pairing stops that, but treat the token like a password all the same: do not paste it into a chat, an email, or a conversation with Claude.

### Recommended BotFather settings

Still in the BotFather chat, send `/setjoingroups`, choose your bot, and choose **Disable**. The bot then cannot be added to group chats, where other people could see its messages.

You do not need BotFather's `/setcommands`. Each time the gateway connects, it registers the bot's command menu itself, so the menu always matches the commands research-agent has.

## 3. Give the token to research-agent

1. On this computer, open the project's `.env` file in a text editor, for example:

   ```bash
   nano ~/Projects/research-agent/.env
   ```

2. Add this line, with your new bot's token after the `=` and no spaces or quotes:

   ```text
   RESEARCH_AGENT_TELEGRAM_BOT_TOKEN=123456789:AAH...
   ```

3. Save and close the file (in nano: Ctrl+O, Enter, Ctrl+X).

`.env` is never committed to git, and the gateway masks the token in its logs, journal and web page.

## 4. Switch Telegram on

1. Open `research_agent.toml` and find the `[telegram]` section:

   ```toml
   [telegram]
   enabled = true
   default_research_analyst = "general"
   ```

   Change `enabled = false` to `enabled = true`. `default_research_analyst` is the Research Analyst a new chat talks to.

2. Check the setup:

   ```bash
   bin/research-agent doctor
   ```

   The Telegram line should say that Telegram knows the bot as `@your_bot_username`. If it says the token was refused, copy the token again from BotFather.

3. Restart the gateway: `systemctl --user restart research-agent`.

## 5. Pair your phone

1. On your phone, search Telegram for your bot's username, or open `https://t.me/your_bot_username`, and tap **Start**.
2. The bot replies with an eight-letter code, such as `K7MQ2XPA`, and the bot will obey nothing else from your chat until you approve it.
3. On this computer, approve the code in either of two ways:
    - In the web page (<http://127.0.0.1:8140>), open **Channels**. Your code is listed under "Waiting for approval" with your name; press **Approve**.
    - Or in a terminal:

        ```bash
        bin/research-agent pairing approve K7MQ2XPA
        ```

4. If you approved in the web page, the bot answers "Paired" at once. After the terminal command, send the bot any message; it now obeys you. A code expires after an hour; if yours did, send the bot any message to get a new one.

## 6. Try it

The table below lists messages to send the bot, and what each does.

| Send | What happens |
|---|---|
| `/status` | Every Research Analyst and what it is doing, answered by code without a model, so it works even when every model is down |
| `What did Jegadeesh and Titman find?` | The message goes to your Research Analyst (general at first), and its answer comes back |
| `/research_analyst general` | Later messages go to the named Research Analyst; without a name, the bot says which Research Analyst the chat talks to |
| `/research_analysts` | Every Research Analyst with its state and project, retired ones included |
| `/create momentum Recreate Jegadeesh and Titman (1993) momentum for NSE shares` | Creates a Research Analyst named `momentum` for that project and switches the chat to it. The new Research Analyst introduces itself in the chat, restating the project and proposing its first steps, and waits for you to say go |
| `/retire momentum` | Stops that Research Analyst and marks it retired; its files stay. The last running Research Analyst cannot be retired |
| `/restore momentum` | Brings a retired Research Analyst back with its memory, and switches the chat to it |
| `/pause all` | Every Research Analyst stops asking its models; `/resume all` starts them again |
| `/stop` | The Research Analyst's running turn stops at once |
| `/btw why did you skip the 1990s data?` | A side answer from the Research Analyst, which is not kept in its conversation |
| `/context` | How full the Research Analyst's context window is |
| `/approve` or `/deny <reason>` | Allows or refuses an action a Research Analyst is holding for your permission, the same as its buttons. With several waiting, the bot lists them and you add the six-character id, as in `/approve a1b2c3`; `/approve a1b2c3 always` allows it from now on |

Typing `/` shows a menu of every command, and `/help` lists them. The Research Analyst's own commands, such as `/usage`, `/model`, `/think` and `/tools`, are passed to your Research Analyst; [Talking to a Research Analyst](using/chat.md#slash-commands) describes them all. The Research Analyst's own `/new`, which starts a fresh conversation, is passed on too; creating a Research Analyst is `/create`.

A message you send while the Research Analyst is working is handed to the running turn at its next tool call, as on the web page; the bot tells you so.

When a Research Analyst asks you a question, shows you a plan or wants permission for an action, the bot sends it with buttons: one per option, ticks and **Done** when several answers are allowed, **Approve** and **Keep planning** for a plan, and **Allow once**, **Always allow** and **Deny** for a permission request. **Other** and **Keep planning** ask you to type a reply, and your next message is taken as that reply rather than sent to the Research Analyst. [Questions, plans and permissions](using/questions-and-permissions.md) explains them.

## 7. Choose what is pushed to you

Without being asked, the bot sends every paired chat the events listed in `notifications` under `[telegram]`. By default that is all six kinds, which the table below lists.

| Name | What you get |
|---|---|
| `model_switches` | A Research Analyst switched model because one failed or hit a limit |
| `job_results` | A command job or a subagent job finished |
| `research_analyst_reports` | What a Research Analyst said when it woke on its own: a scheduled check, a heartbeat that found something to do, a scheduled job, a webhook or the end of a long job |
| `messages` | A Research Analyst used `send_message` to tell you something, or `send_image` to show you a picture while no chat was waiting for its answer |
| `errors` | A turn failed |
| `daily_summaries` | Each Research Analyst's summary of the day, at the daily rollover |

To get fewer, list only the ones you want, for example:

```toml
notifications = [
    "research_analyst_reports",
    "messages",
    "daily_summaries",
]
```

and restart the gateway.

## If something goes wrong

The table below lists the problems you are most likely to meet, and what to do about each.

| Problem | What to do |
|---|---|
| The bot does not answer at all | Run `bin/research-agent doctor`; check the gateway is running and the Channels page says Connected |
| The Channels page says "Cannot reach Telegram" | Check the internet connection; the gateway keeps retrying by itself |
| The log says `Conflict: terminated by other getUpdates request` | Two gateways are using the same token, for example research-agent and trading-agent sharing one bot; give each its own bot, or stop one |
| You lost your phone | Unpair it on the Channels page, or run `bin/research-agent pairing list` and then `bin/research-agent pairing revoke <chat id>` |
| The token may have leaked | In BotFather send `/revoke`, choose the bot, put the new token in `.env`, and restart. The old token stops working at once |
| Someone else messaged the bot | They got a code and nothing else. Their message is logged on the Activity page; do not approve their code |
