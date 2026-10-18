# claude_tool_allowlist_hook.py

`tools=[]` already switches off every built-in Claude Code tool (the SDK passes `--tools ""`), and the probe on 2026-10-16 showed the session's tool list held only `mcp__research_agent__get_time`. The hook is a second, independent lock, because a built-in Bash or file tool would bypass the bwrap sandbox and the path policy. Claude Code runs PreToolUse hooks even under `bypassPermissions`, and a deny decision there cannot be overridden by the model.

In trading-agent the hook also kept Claude Code from getting around the risk engine. On 2026-10-18 the risk engine was removed when trading-agent was turned into research-agent, and the module docstring now names only the sandbox.
