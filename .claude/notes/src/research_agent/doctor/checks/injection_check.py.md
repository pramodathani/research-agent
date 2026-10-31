# injection_check.py

Scans Agents.md, User.md, ResearchRules.md (TradingRules.md before 2026-10-18), each Research Analyst's Persona.md and Memory.md, and every installed skill's SKILL.md. A finding is a warning, not a failure, because the user may have written such a phrase on purpose (for example a rule that mentions "ignore previous signals"). Package skills are scanned when the package is installed.
