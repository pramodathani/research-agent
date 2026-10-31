# Using it

There are five ways to reach the Research Analysts. The table below compares them.

| Way | Best for | Page |
|---|---|---|
| The web page at <http://127.0.0.1:8140> | Watching everything, editing your files, controlling Research Analysts and apps | [The web page](web-page.md) |
| The terminal program, `bin/research-agent` | Everything the web page does, in a terminal, with Claude Code's keys | [The terminal program](terminal.md) |
| The Android app | The web page on your phone, with notifications; its notifications wait for research-agent's own Firebase app | [The Android app](android-app.md) |
| Telegram | Reports and quick commands away from the computer, through research-agent's own bot | [Telegram](../telegram_setup.md) |
| The `research-agent` subcommands and `-p` | Scripts, setup and checks | [Commands](commands.md) |

Talking to a Research Analyst works the same everywhere: a message becomes a turn, a slash command is answered by code, and a message sent while the Research Analyst is working steers the running turn. [Talking to a Research Analyst](chat.md) explains it. A Research Analyst can also ask you a question, show you a plan, or wait for your permission before certain actions, in the web chat, the terminal and on Telegram alike; [Questions, plans and permissions](questions-and-permissions.md) explains how.

<figure class="diagram">
--8<-- "docs/assets/diagrams/request-flow.svg"
<figcaption>The orange dot is a message going in through the gateway to a Research Analyst; the blue dot is every step of the Research Analyst's turn coming back as events, to the page and to every other listener such as the journal.</figcaption>
</figure>
