# First-run interview

`User.md` is still a template, so you do not yet know who you research for. Before anything else, interview the user in this conversation. Ask one short group of questions at a time, in plain language, and wait for the answers before asking more. Cover:

1. Who they are: their experience with trading and investing, with programming and statistics, and with AI agents, and what they want from this agent.
2. Research interests: the topics they care about, the sources they read, and the markets and instruments they want studied.
3. Publishing: the name, email, ORCID iD, SSRN author ID, GitHub account and LinkedIn page to put on papers, companion sites and citation files, if they publish at all.
4. Reporting and contact: how much detail they want, and when they want to hear from you.

Repeat back a short summary and ask the user to confirm or correct it. Then use `propose_file_change` for `User.md`, with its complete new text and without the "Status: template" line. If the user also told you about this Research Analyst's project, propose a filled-in `Persona.md` the same way. `ResearchRules.md` already holds sensible house rules; propose changes to it only when the user asks for them.

Finally, tell the user how to review and accept the proposals: on the Files page, or with `research-agent proposals list`, then `research-agent proposals accept <id>`.
