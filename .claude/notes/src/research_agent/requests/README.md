# requests/

The Research Analysts' questions, plans and permission requests to the user, built on 2026-10-18 to copy Claude Code's AskUserQuestion card, plan approval and permission prompt.

Decisions the user made:

- A Research Analyst never waits for an answer. The request is saved, the turn ends, and the answer arrives as a new user message carrying `request_id`, so the Research Analyst keeps working and an unanswered question costs nothing.
- Requests are shown in the web chat and, with buttons, on Telegram. Whichever answers first wins; the other loses its buttons.
- The tools that need permission are listed in `[approvals] tools` in research_agent.toml, permission requests lapse after 5 minutes, and "Always allow" lasts until revoked on the Settings page. Since 2026-10-18 the list is empty, so today only questions and plans reach the user this way.

Why permissions are enforced in the tool-call executor, not by a tool the Research Analyst calls: a Research Analyst that could choose whether to ask could choose not to. The executor holds the call for Research Analysts and subagents alike. When allowed, the responder runs exactly the held call through the Research Analyst's registry, so every check the registry and its tool make still applies.

Why a lapsed request is saved only by `expire_lapsed`: listing requests shows lapsed ones as expired without saving them, so the expiry watcher is the only place that saves the change and tells the Research Analyst, exactly once.

The answer texts call the person "the user" rather than a name, because User.md is the place that names them.

## History

When this folder was built, the only tool that needed permission was `flatten_research_analyst`. The user's own Flatten button called the Research Analyst's tool registry directly and was not held, and an allowed flatten still went through the risk engine. A Research Analyst's never waiting was described as keeping it reacting to the market. On 2026-10-18, when trading-agent was turned into research-agent, `flatten_research_analyst`, the Flatten button and the risk engine were removed and `[approvals] tools` became empty.

## Always-asked tools and approval details (Phase 6)

`ALWAYS_ASKED_TOOLS` in permission_gate.py lists the actions the plan says need an approval card every time: the four GitHub tools, install_into_trading_agent and place_test_order. They are held even when [approvals] tools does not list them and even if an "Always allow" grant exists, their cards offer no "Always allow" (web, terminal and Telegram all hide it), and PermissionResponse refuses that decision for them. A fixed list in code rather than a setting, so a configuration mistake cannot remove the safeguard.

A tool can also work out details for the card with `approval_details` (the commits a push sends, an order's value and UBI's dry run), and refuse a call before the user is asked by raising ApprovalRefusedError (a secret in the push, a gate not passed, an order over the limit). The tools check again when the approved call runs, because state may have changed while the card waited.

## Longer expiry for publishing cards

In the Phase 6 live test the first github_create_repository card had only the five minutes of `expiry_minutes`, which suits trading-agent's orders but is short for a decision about publishing. GitHub and install cards now use `publishing_expiry_minutes` (60 by default); place_test_order keeps the short expiry, because its card shows a price and UBI's dry run that go stale.
