# research_analysts/research_analyst_store.py

Research Analysts moved out of research_agent.toml into their own folders on 2026-10-18, in Phase 1 of the plan, because the user wants any number of Research Analysts created while the gateway runs, from the web page, Telegram or the command line. A list in the configuration file needed an edit and a restart for every new Research Analyst; a record per folder needs neither, and keeps everything about one Research Analyst in one place.

## Choices

- **TOML, written by hand.** The record is TOML so it matches research_agent.toml and the user can edit it. Python's standard library reads TOML but cannot write it, and adding a dependency for eight flat keys was not worth it, so `record_text` writes each value itself. Strings are written with `json.dumps`, whose escapes (`\"`, `\\`, `\n`, `\uXXXX`) are all valid in TOML basic strings; a test round-trips a project with quotes in it.
- **Written in one step.** `save` writes a `.tmp` file and renames it over the record, so a crash never leaves half a record. `.gitignore` ignores the `.tmp` file.
- **The folder name is the Research Analyst's name.** `_read` refuses a record whose `name` differs from its folder, so a copied folder cannot silently become two Research Analysts with one name.
- **Names** are lower-case letters, digits, hyphens and underscores, starting with a letter, at most 40 characters (`RESEARCH_ANALYST_NAME_PATTERN`). Hyphens were added to the old desk pattern because the plan's examples, such as `jegadeesh-titman`, use them; the name appears only in paths, URLs and messages, never as a Python identifier.
- **Retiring keeps everything.** `set_retired` only flips the flag. The Research Analyst's memory, sessions and study stay, so `restore` brings it back as it was.
- **The persona is written at creation** from the form's project, source and instructions, with no template status line, so the Research Analyst does not run the first-run interview for its persona. The user owns Persona.md and can edit it on the Files page as before.
- **The first Research Analyst.** `ensure_first` creates `general` when the workspace has no records. A `general` folder from before records existed, which had only its Persona.md, gets a record and keeps its persona; this is how the user's own general Research Analyst was moved on 2026-10-18.
