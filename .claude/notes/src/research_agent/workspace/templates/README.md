# workspace/templates

These Markdown files are the starting text of the workspace files and the first-run interview's instructions. They are content, not code, so their wording is what shapes the agent's behaviour.

- `Agents.md` tells every desk how to work. In trading-agent it said: use tools for facts, never invent prices, never wait for permission, accept the risk engine's refusals as final, and never disconnect UBI. As of 2026-10-18 the template still carries that trading-agent text, including the risk engine, `dry_run` mode and TradingRules.md, although the code behind them has been removed.
- `ResearchRules.md` replaced `TradingRules.md` on 2026-10-18, when trading-agent was turned into research-agent. It holds the house rules every research project follows: work from the paper itself, plan the Indian adaptation for the user's approval before writing code, avoid look-ahead and survivorship bias, report results before and after Indian trading costs with proper statistics, keep each study its own repository, and publish or place a real order only with the user's approval. No code parses it; it reaches the desks through the system prompt.
- `FirstRunInterview.md` is appended to the prompt while `User.md` is a template. It asks for one topic at a time and ends with one `propose_file_change` per file, so the user's files only change when the user accepts. As of 2026-10-18 its questions are still those of trading-agent (capital, loss limits, the intraday, scalper and positional desks) and it still names TradingRules.md and its limits block.
- `Persona.md` is the general persona template, which every desk now gets, because the intraday, scalper and positional persona templates were removed on 2026-10-18. As of that date its heading and example fields still describe a trading style.

## History: TradingRules.md (until 2026-10-18)

`TradingRules.md` started with `trading_enabled = false` and zero limits in its fenced `toml limits` block, so that before the user filled it in the risk engine (milestone 9) refused every order. Its limits were percentages of the total balance across all brokers, which the risk engine read live from UBI, because that is how the user stated them on 2026-10-17. It had a weekly loss limit, and `maximum_open_positions` was optional, so leaving it out meant no cap.

On 2026-10-17 the user chose a shared capital pool with no per-desk caps and no orders-per-minute cap, so `capital_share_percent` and `maximum_orders_per_minute` became optional per-desk keys, left out by default. The user's rule "options only long, no option writing without explicit permission" became the `allow_option_writing = false` switch, so the risk engine enforced it rather than relying on the model to remember it.

The user asked on 2026-10-17 for the trading window to be each exchange's own opening and closing times, so `trading_window = "exchange_hours"` became the default. A fixed India-time range was still accepted and applied to every exchange. The exchanges' hours came from the market calendar (milestone 15), because MCX's closing time moves with US daylight saving.

On 2026-10-17 the explanation of `maximum_order_value_percent` was changed, in the template and in the user's accepted TradingRules.md, from "caps the value" to "caps the margin any single order blocks", because the user chose margin over full value. The user's numbers were not changed.

All of this was removed on 2026-10-18 with the risk engine, when TradingRules.md was replaced by ResearchRules.md.
