# Questions, plans and permissions

A Research Analyst works on its own, but sometimes a decision is genuinely yours: how to adapt a paper's method to Indian markets, a choice between two data sources, or an action you asked to be consulted about. Research Analysts have three ways to involve you, borrowed from Claude Code. None of them makes the Research Analyst wait.

| Kind | Started by | What you see | What you can answer |
|---|---|---|---|
| A question | The Research Analyst, with `ask_user` | One to four multiple-choice questions, each with a short header and options with descriptions | Pick one option, or several when the question allows it, or type your own answer under **Other** |
| A plan | The Research Analyst, with `present_plan` | A plan written in Markdown | **Approve**, or **Keep planning** with what should change |
| A permission request | research-agent itself, when a Research Analyst calls a tool listed in `[approvals]` | The exact call the Research Analyst wants to make | **Allow once**, **Always allow**, or **Deny** |

## The Research Analyst never waits

When a Research Analyst asks, the request is saved, the Research Analyst's turn ends, and the Research Analyst carries on with the rest of its work: its scheduled jobs, background commands and subagent reports keep arriving as usual. Your answer reaches it later as a new message that names the request. An unanswered request therefore holds nothing up, and a Research Analyst is never stuck waiting for you while a long download or backtest could be running.

<figure class="diagram">
--8<-- "docs/assets/diagrams/user-requests.svg"
<figcaption>The orange dots are a request being saved and shown in the web chat and on Telegram. The blue dot is your answer, recorded once and handed to the Research Analyst as a new message. The expiry watcher tells the Research Analyst when a permission request lapses.</figcaption>
</figure>

## Where requests appear

In **Chat**, a waiting request is shown as a card docked above the message box, and a short summary of it stays in the conversation afterwards. A question card has one tab per question, a review step before you submit, and sometimes a preview beside the options.

In **the terminal program**, the same cards wait in a dock above the message box. Press Tab to answer and Esc to go back; the dock never takes the keyboard by itself, so a request that arrives while you type cannot receive your Enter. [The terminal program](terminal.md#questions-plans-and-permissions) explains why.

On **Telegram**, once it is switched on, each request arrives as a message with buttons: one button per option, ticks and **Done** for a question that allows several answers, and a typed reply for **Other** and **Keep planning**. For a permission request you can also type `/approve` or `/deny`, as the [Telegram guide](../telegram_setup.md#6-try-it) explains.

A request answered in one place loses its buttons in the other, so it can never be answered twice. Every request also has a **Dismiss** button, which closes it without an answer.

## Permission prompts

A permission prompt is not something a Research Analyst chooses to ask for. The tools named in `[approvals]` in `research_agent.toml` are held by research-agent every time a Research Analyst or one of its subagents calls them, and the model has no way around that. Six more tools are always held, whatever the list says, and their prompts offer no **Always allow**: the four GitHub tools, `install_into_trading_agent` and `place_test_order`, as [Publishing, hand-off and test orders](../research_analysts/publishing.md) explains. Their prompts also show details the gateway worked out, such as the commits a push sends. The list itself is empty on this machine. To see every scheduled job before a Research Analyst creates it, for example, the setting would be:

```toml
[approvals]
tools = [
    "cron_create",
]
expiry_minutes = 5
```

The steps below are what happens to a held call.

1. The Research Analyst calls `cron_create`. Instead of running, the call is saved as a permission request, and the Research Analyst is told to end its turn.
2. You see the exact call, with its arguments, in Chat and on Telegram.
3. If you allow it, research-agent runs exactly that call. If you deny it, the Research Analyst is told, with your reason if you gave one.
4. If nobody answers within `expiry_minutes`, the request lapses, the call is never run, and the Research Analyst is told. A lapse protects you from an action approved much later, when the situation it was asked for has changed.

**Always allow** lets that Research Analyst use that tool without asking until you revoke it. The standing permissions are listed on the **Settings** page, where each can be revoked.

## Where they are kept

Requests are saved per Research Analyst in `workspace/research_analysts/<research_analyst>/requests/`, and the standing permissions in `workspace/shared/permission_grants.json`. Both are working state, like the Research Analysts' notes, so git ignores them. The routes that read and answer them are listed in the [gateway API](../architecture/gateway-api.md#questions-plans-and-permissions).
