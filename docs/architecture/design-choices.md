# Design choices

The table below lists the main decisions, what was chosen, and why.

| Question | Choice | Why |
|---|---|---|
| Why a harness instead of Claude Code by hand? | Research Analysts that run as a service, each owning one research project, with memory, schedules and subagents | A study such as Jegadeesh and Titman takes days of reading, downloading and testing; an always-on Research Analyst can keep going between your visits and report when a decision is yours |
| Why start from trading-agent? | A copy of trading-agent with the trading taken out | The gateway, the models, memory, tools, sandbox, web page and terminal program were already built and tested; only the trading parts did not fit research |
| How does a Research Analyst ask you something? | Questions, plans and permission requests are saved, the turn ends, and your answer arrives later as a message | A Research Analyst waiting for an answer could not carry on with background work; an unanswered request holds nothing up |
| Which decisions are yours? | Adapting a paper to India, publishing anything, and any real order, as ResearchRules.md and Agents.md say | These are judgements about the research and about your name, which a Research Analyst should present rather than make |
| Which actions need permission? | Only the tools in `[approvals]`, enforced by the harness; none today | A rule the model could skip is no rule; a permission that lapses after five minutes cannot be acted on long after it was asked for |
| What answers when Claude cannot? | DeepSeek V4 Pro, then Qwen, then Gemma, switching only when Claude refuses | DeepSeek has Claude's 1,000,000-token window; the local models are free and always there |
| How is Claude used? | Claude Code through the Agent SDK, on the Max subscription | The subscription may not be used through the API directly; Claude Code with a setup token is the documented way for scripts |
| One agent or several? | Independent Research Analysts in one gateway, one per research project; created and retired while the gateway runs, with the general Research Analyst always there for questions | Each project needs its own memory and conversation, but they share models, tools and your files |
| Where do instructions live? | Markdown files you edit, read at every turn | Plain files are easy to read, diff, version and correct |
| What may the agent change? | Only its own project folder, notes, memory, skills and scratch folder | Your instructions and house rules stay yours; changes to them are proposals |
| Where does a study live? | In `workspace/projects/<research_analyst>/`, as its own git repository, ignored by research-agent's git | A study is a separate piece of software with its own history, and it is your data rather than part of the harness |
| How do long jobs run? | As transient systemd user units, started with `systemd-run --user`, stopped after a day | A job that is a child of the gateway dies with it; under systemd a twenty-year download or a backtest grid survives a restart, and the gateway finds it again from its record |
| How is a mistake undone? | Checkpoints of the Research Analyst's own files, before every write | Any change by the Research Analyst, the curator or you can be rolled back |
| How do messages reach a busy Research Analyst? | Steering at the next tool round, and /stop that skips the queue | A long turn should not make you wait minutes to change course |
| How are other apps added? | Packages with an app.toml, run as their own services | Nothing outside research-agent's own code runs in the gateway |
| How does it stay up? | A systemd user service with Restart=always | The system's own supervisor restarts it and starts it at boot |
| Why its own ports and services? | Gateway 8140, documentation preview 8150, web page development server 5176, SearXNG 5001 | research-agent runs beside trading-agent on the same machine, so nothing may clash |
| How do Telegram messages arrive? | Long polling, not a webhook | No open port, no public address and no certificate are needed |
