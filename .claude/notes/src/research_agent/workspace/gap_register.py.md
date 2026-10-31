# workspace/gap_register.py

Added on 2026-10-18 for Phase 3. The user's research workspace has two purposes beside the studies themselves, and one is finding out what tradingmachine supports well and what it lacks, because gaps may become changes to the library. The Jegadeesh and Titman study kept its 22 gaps in its own `tradingmachine_gaps.md`; with any number of Research Analysts, per-study files would have each Research Analyst rediscover and work around the same gaps.

The register is one Markdown table in `workspace/shared/`, started from the study's 22 gaps with a "Found by" column, so the user reads one list of what the library lacks and which study needed it. It is outside every Research Analyst's writable folders: Research Analysts read it with read_file and append with record_gap, so earlier rows stay as written. A lock keeps two Research Analysts adding at once from taking the same number, which a test checks with eight threads. A vertical bar or line break in a Research Analyst's text is flattened so the table keeps its shape.

The live register is the user's research data, so git ignores it; the starting copy ships as the template `templates/tradingmachine_gaps.md`.
