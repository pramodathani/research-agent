# schedule_wakeup_tool.py

A one-off agent job, in N minutes or at HH:MM India time (tomorrow if passed). Verified on 2026-10-17: Qwen scheduled a wake-up asking itself to reply NOTHING_TO_DO; one minute later it did, and the answer was marked silent.

In trading-agent, wake-ups were deliberately not limited to trading days, because a Research Analyst might want to come back to something on a holiday too, and the description told the Research Analyst to check the market calendar itself. On 2026-10-18, when trading-agent was turned into research-agent, the trading-day option was removed from every job, so that sentence and the explicit `trading_days_only=False` went too, and the description's example became checking whether a long download has finished.
