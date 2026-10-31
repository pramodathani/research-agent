# architecture/security.md

## Phase 2, 2026-10-18

The machine row now says the sandbox may write the project folder as well as the scratch folder and /tmp, that long jobs run in the same sandbox, and that git's author is the one variable always set. A "Runaway jobs" row records the one-day `RuntimeMaxSec` limit and that `jobs/jobs.json` is outside the sandbox.

The section "Local pages for screenshot_page" gives the reason for the one exception to the address guard, as the tool's module docstring and its sidecar note give it: the tool opens only the Research Analyst's own files and local pages, the sandbox's shared network already lets the Research Analyst reach local addresses with curl, and each call uses a fresh Chrome with no profile. The third reason is limited to the target file, which `PathPolicy.readable` checks; the docs pass did not test whether a local page the Research Analyst wrote could frame or embed a hidden file through file:// addresses, so the page makes no claim about that.

## Phase 3, 2026-10-18

The opening now says research-agent reads Indian market data but has no tools that place orders or read a broker account. Two rows were added: tradingmachine's settings, and the trading account, which records `disabled_tools` hiding get_portfolio and get_order_book. A section, "Market data from the gateway", says what each Phase 3 tool that runs in the gateway reaches and what bounds it.

The section says tradingmachine loads its `.env` into the gateway's own environment on first use, because `Configuration._load_environment_file` calls `dotenv.load_dotenv`; this contradicts the market data reader's docstring and was reported as a code problem. What keeps the values from going further was checked in the code: `BashSandbox` starts from an empty environment, `HookRunner` passes only `_INHERITED_VARIABLES`, stdio MCP servers get only the safe defaults and their `env`, and `ClaudeCodeTurnRunner._environment` empties every `TRADINGMACHINE_` variable. The variable names in tradingmachine's `.env` were listed during the docs pass: all but `PYTHONPATH` start with `TRADINGMACHINE_`, and none is a UBI credential as such; the secrets are the MongoDB, Redis and TimescaleDB passwords.

The Telegram and notification rows lost "switched off today", because both were switched on in commits 4eb5ff7 and 1a11fdf.
