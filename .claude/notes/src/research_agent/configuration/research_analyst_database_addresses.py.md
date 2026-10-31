# configuration/research_analyst_database_addresses.py

Added on 2026-10-31, when the user asked for the Research Analysts to be able to store data in their own TimescaleDB, MongoDB and ChromaDB, and chose a limited login inside the sandbox over storage tools, so that a project's tested downloader and its monthly upkeep job can write directly without a Research Analyst being awake.

The sandbox starts with an empty environment and hides every `~/Projects/*/.env`, so the passwords cannot be read from a file there. The gateway therefore builds complete addresses that already hold the login and gives them to every sandbox as fixed variables, beside git's author. `passed_environment` was not used, because it copies the gateway's own process environment, and the systemd unit does not load `.env` into it.

The passwords are percent-encoded in the addresses, so a password holding `@`, `/` or `:` still parses. The generated passwords are URL-safe anyway. The journal's redactor masks both forms.

When either password is missing, no address is given rather than a broken one, so the `research-analyst-databases` skill, which requires all three variables, is hidden instead of pointing at databases the code cannot log in to. ChromaDB has no login, so its address is the same whatever the passwords.
