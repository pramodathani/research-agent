# client/research_analyst_commands.py

`research-agent research-analysts list|new|retire|restore` was added on 2026-10-18 for Phase 1, as the command-line way to create Research Analysts beside the web page and Telegram.

The commands go through the running gateway instead of writing the Research Analysts' folders directly. Only the gateway can build a new Research Analyst and start its loop, or stop a retired one; a folder written behind its back would not run until the next restart, and a retirement would leave the Research Analyst running. When the gateway does not answer, the command says how to start the service rather than failing with a connection error.

`new` prints where the Research Analyst's first reply will appear rather than waiting for it, because the introduction is a full model turn; `send --research-analyst <name>` follows a turn when the user wants to watch one.
