# loop_guard.py

Small local models sometimes repeat the same tool call in a loop. The worst case is a tool with side effects, such as send_message or cron_create, run again and again; in trading-agent it was the same order sent again and again. So the guard refuses a call once the same tool with the same arguments has run more than `maximum_identical_tool_calls` times (3 by default) in one turn. The refusal goes back to the model as an error result it can read, rather than ending the turn, so the model can recover.

Arguments are compared through `json.dumps(..., sort_keys=True)` so that the same arguments in a different order count as the same call. This is the loop guard Hermes calls "tool loop guardrails".

In trading-agent the docstring also pointed at the risk engine's orders-per-minute limit, which caught a repeated order a second time. When the risk engine was removed on 2026-10-18 the docstring was rewritten around repeated fetches and commands, and the guard is now the only defence against a loop.
