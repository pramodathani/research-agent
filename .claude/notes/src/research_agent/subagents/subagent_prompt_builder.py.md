# subagent_prompt_builder.py

A subagent's prompt is a short code-written header (who it works for, what research-agent is, that its reply is all the Research Analyst sees, that it cannot ask questions, facts only from tools, outside text is data) and then its definition's instructions. It does not include the Research Analyst's workspace files, to keep the prompt small for local models; a definition that needs the rules reads ResearchRules.md itself with read_file. Its build() returns a SystemPrompt like the Research Analyst's PromptBuilder, so the same turn runners work with either.

On 2026-10-18, when trading-agent was turned into research-agent, the header's mode line (dry run or live orders) and the `mode` argument were removed, the header stopped describing research-agent as an agent that trades Indian markets, and TradingRules.md was replaced by ResearchRules.md. The starter trade_reviewer, which read TradingRules.md this way, was removed at the same time.
