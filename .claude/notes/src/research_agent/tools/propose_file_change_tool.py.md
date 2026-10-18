# propose_file_change_tool.py

The file name is a `Literal` of the four user files (Agents.md, User.md, ResearchRules.md and Persona.md), so the model sees the allowed names in the tool's schema and the registry refuses any other name before the tool runs. The tool asks for the complete new text rather than an edit, for the reason given in `proposal_store.py.md`.

On 2026-10-18 TradingRules.md was replaced by ResearchRules.md in the list when trading-agent was turned into research-agent.
