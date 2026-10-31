# Publishing, hand-off and test orders

A finished study leaves the machine in three ways: its code goes to GitHub and its companion page to [your own website](website.md), its strategy goes to trading-agent, and now and then it may need a real order to check a portfolio can be traded. Each of these acts outside research-agent, with your accounts, so the plan's safety rule applies: anything that leaves the machine, costs money or touches a real account goes through an approval card first. Phase 6 of the [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) added the tools for these, and the table below lists them.

| Tool | What it does | Approval |
|---|---|---|
| `preview_site` | Has the gateway serve the study's site at a private address | None, nothing leaves the machine |
| `github_create_repository` | Creates a private repository under `pramodathani` and sets it as the study's origin | Every time |
| `github_push` | Pushes exactly one named commit of a branch | Every time |
| `github_make_public` | Makes the repository public, after the Publish gate | Every time |
| `publish_site` | Publishes the companion page on your website, after the Publish gate | Every time |
| `check_handoff_package` | Checks the trading-agent package | None |
| `install_into_trading_agent` | Installs the package with trading-agent's own `packages install`, after the Hand-off gate | Every time |
| `preview_test_order` | Has UBI build a cash-equity order without sending it | None, nothing is sent |
| `place_test_order` | Sends one real cash-equity order, within rupee limits | Every time |

Every study repository's name starts with `Research-Paper-`, such as `Research-Paper-Betting-Against-Beta-India`, so that research repositories stand out among the other repositories on GitHub. GitHub does not allow spaces in a repository's name, so the prefix uses hyphens; the description, which may contain spaces, starts with `Research Paper - `. `github_create_repository` adds either prefix when the Research Analyst leaves it out, and the approval card shows the final name.

"Every time" means more than the usual permission prompt. These six tools are held whatever `[approvals]` says and even if an "Always allow" grant exists, and their cards on the web page, the terminal and Telegram have no "Always allow" choice. The list is fixed in the code, so a mistake in the settings cannot remove it.

## How an approved action runs

The diagram below follows one push. The Research Analyst names the branch and its tip commit. The gateway then works out what the push would send and scans it before you are asked.

<figure class="diagram">
--8<-- "docs/assets/diagrams/publishing.svg"
<figcaption>The orange dots are the Research Analyst's call being held for you, and then the approved push going to GitHub. The blue dots are your approval, and the result going back to the Research Analyst. A call with a secret in it, a commit that is not the branch's tip, or a gate not yet passed is refused before you are asked.</figcaption>
</figure>

The steps below describe what happens.

1. **The tool works out what you should see.** For a push this is every commit origin does not have yet, the files they touch and their size. For a real order it is the order in full, its value, today's total and UBI's dry run of it. This appears on the card under the call's arguments.
2. **It refuses calls that could not be allowed anyway.** A secret anywhere in the commits being pushed, a commit that is not the branch's tip, a gate not yet passed, or an order over its limit is refused at once, and the Research Analyst is told why. You are not asked.
3. **You approve or deny the card.** It arrives on the web page, the app and Telegram. A GitHub or install card lapses after `[approvals] publishing_expiry_minutes`, 60 minutes by default, and a real order's card after `expiry_minutes`, 5 minutes, because its price goes stale.
4. **The tool checks again and runs.** State may have changed while the card waited, so the checks run again. The push sends exactly the commit named on the card, so commits made afterwards are not included.

The GitHub tools run `gh` and `git` in the gateway with your own login, which `gh` keeps in the desktop keyring. No token is stored in research-agent, and none enters a Research Analyst's sandbox. The sandbox also hides git's credential cache, so a Research Analyst cannot borrow a recent login from its terminal.

## The secret scan

Before a push, every line added by the commits being pushed is scanned, because a secret committed and deleted later is still published by the commit that added it. Before a repository is made public, the whole history on GitHub is scanned again. The scan looks for three kinds of thing:

- the exact secret values the gateway knows: its own tokens and tradingmachine's passwords;
- credential shapes: GitHub, Anthropic, AWS and Google keys, private keys, Telegram bot tokens, quoted passwords, and the private SSRN dashboard address;
- files that usually hold credentials, such as `.env`, `*.pem` and `id_rsa`.

A finding names the kind of secret and where it was, never the value.

## The hand-off package

A finished strategy reaches trading-agent as a package that trading-agent's own `packages install` copies into its workspace. The Research Analyst builds it in the study's `handoff/` folder with the `trading-agent-handoff` skill. The package holds a strategy skill with five required sections, which `check_handoff_package` checks:

| Section | What it holds |
|---|---|
| Strategy | What it holds and why, for a trader |
| Monthly target command | The command that builds the coming month's target portfolio, `scripts/build_targets.py` |
| Risk limits | Suggested limits for trading-agent's TradingRules.md |
| Capital minimum | The smallest capital at which the portfolio works, with the reasoning |
| Backtest summary | Results after Indian costs from the shared backtesting engine, with the reviewer's verdict and caveats |

Each strategy skill also carries a **strategy brief**, which trading-agent's agent reads to turn the study into a trading strategy of its own. The brief comes in two forms in the skill's `references/` folder: `strategy_brief.md`, and `strategy_brief.html`, the same brief as a web page built from the Markdown. `SKILL.md` must point to the Markdown brief, and the brief must have the eight sections in the table below.

| Brief section | What it holds |
|---|---|
| Summary | The strategy in one paragraph and its headline number |
| Universe | Which instruments are eligible and how the list is built each month |
| Signal | Exactly how each instrument is scored, with the formula and look-back |
| Portfolio construction | How scores become holdings and weights, with any caps |
| Rebalancing | When and at which price the portfolio is rebuilt |
| Backtest results | The after-cost results table from the backtesting engine |
| Risks and caveats | When and how badly it has lost, and the study's caveats |
| Sources | The paper, the study's repository and site, and the data sources |

The HTML page must start with `<!doctype html>` and must not load scripts from other sites, so it opens anywhere and runs nothing from outside.

The target script only builds targets; a script that calls an order method is refused, because trading-agent's desks trade under your own rules and risk engine. The checker also scans every file for secrets, and every Markdown and HTML file for prompt injection, since trading-agent's models read them. Installing replaces an earlier version of the same package.

Only a project whose paper can become a trading or investment strategy builds a package. The Research Analyst decides this when it finishes the Adapt to India stage, as [Projects and stages](projects.md) describes, and a project that is not tradeable skips the Hand-off stage.

## Test orders

Test orders check that a study's portfolio can really be traded; they are not for trading. They are limited to NSE and BSE cash equities, for delivery (`cnc`) or intraday (`mis`), and tagged `RESEARCHTEST` so they are recognisable at the broker. The table below compares the two order tools.

| | `preview_test_order` | `place_test_order` |
|---|---|---|
| What happens | UBI builds the broker's request and returns it without sending it | The order is sent, with real money |
| Approval | None | A card every time, showing the order in full and UBI's dry run |
| Limits | Reported, so the Research Analyst knows | Enforced before the card and again before sending |

The limits are set in `[test_orders]`: Rs 2,000 per order and Rs 5,000 per India day on this machine, counted across all Research Analysts from `workspace/shared/test_orders.jsonl`, where every real order is recorded.

## Site previews

`preview_site` has the gateway serve a study's site folder, so you can look at the page before it is published, including from your phone. The Projects page shows a **Site preview** button for a project that has one. A browser following a link cannot send the gateway's access token, so the address carries a key made from the token instead, `/preview/<research_analyst>/<key>/`. Only someone with the link can open it, and changing the token changes every link. The preview always shows the folder as it is on disk, so a rebuilt site shows on reload.

## Monthly upkeep

When a project enters the Upkeep stage, its Research Analyst gets a scheduled job called "Monthly upkeep", at `[research_analysts] upkeep_schedule`: 09:00 India time on the 2nd of each month by default. Each run asks the Research Analyst to fetch the new month of data, rerun the tests and results, rebuild the site snapshot and target portfolios, push and republish the site on your approval, reinstall the hand-off package if its targets changed, and tell you what changed. The job appears on the Schedule page like any other, where you can run it at once or delete it.
