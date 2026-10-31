# docs/assets/diagrams

The site's diagrams are the milestone diagrams from the build, converted on 2026-10-17: their embedded colours, backgrounds and fixed sizes were removed so the site's stylesheet colours them for both themes; every id was prefixed with the diagram's name so two diagrams on one page do not share animation paths; the "Tested on ..." footers became figure captions; and text that described an unfinished build (such as "milestone 2 connects Gemma 4") was rewritten for the finished system.

`attachments.svg` and `research-analyst-pictures.svg` are the diagrams of attachments parts 1 and 2, converted the same way. Their wires double as the dots' motion paths, so their wire ids carry the prefix too.

## research-agent's copy, since 2026-10-18

research-agent started as a copy of trading-agent, so its diagrams described trading. On 2026-10-18 they were changed to describe research-agent as it is, keeping the same style: the site's stylesheet colours, dashed wires, orange dots for things going out and blue dots for things coming back, and every id prefixed with the diagram's name.

- `order-path.svg`, `risk-checks.svg` and `market-watcher.svg` were deleted with the features they showed, the order tools, the risk engine and the market watcher, and with the pages that used them.
- `read-and-journal.svg` was deleted, because half of it showed the broker reader, and replaced by `journal.svg`, which shows only how events are masked and recorded.
- `research_analysts.svg`, the home page's diagram, was redrawn from scratch. It used to show four trading Research Analysts sending orders through one risk engine; it now shows you, the general Research Analyst, its three starter subagents, its sandbox and the web.
- `gateway-api.svg` was redrawn with the current route groups and the count of 53 routes under `/api`, counted from the route modules on 2026-10-18, and without the account routes, the kill switch and UBI.
- `service.svg` lost its going-live checklist, which listed what `preflight` reported; the panel now lists what `doctor` checked on 2026-10-18. The crash test it shows was done in trading-agent on 2026-10-17, and the diagram says so.
- `subagents.svg` shows `literature_scout` and `data_scout` instead of `news_reader` and `market_researcher`. The old boxes gave measured times from a real run; the new ones give no times, because research-agent's subagents have not been timed.
- `apps.svg` shows a JupyterLab package as an example instead of sridhara, because the sridhara sample package was removed from the repository and a notebook server is a research example. No such package exists yet; the page says it is an example.
- `scheduler.svg` shows the India clock instead of the market calendar, and the rollover at 23:30 every day.
- The rest changed only words: TradingRules.md became ResearchRules.md, "main" became "general", fills and alerts became webhooks and reports, and trading-only labels were replaced.

`telegram.svg` had not been used on any page; it is now shown in the Telegram guide.

## Screenshots, since 2026-10-18

The three terminal screenshots in `assets/screenshots/` were deleted. They were taken in trading-agent and showed its name, a DRY RUN marker, desks, the Trading page and a flatten permission request, so they misdescribed research-agent. New screenshots should be taken from research-agent's own terminal program and added back to `using/terminal.md`.

## model-router.svg, 2026-10-18

The caption under the diagram said each Research Analyst sets `backend_order` in research_agent.toml; since Phase 1 it is set in the Research Analyst's own `research_analyst.toml`, so the text now says that.

## bash-sandbox.svg, Phase 2, 2026-10-18

The "Writable" box said "the Research Analyst's scratch folder and /tmp"; since Phase 2 the sandbox also writes the project folder, so it now says "its project folder, scratch and /tmp", kept short enough to fit the 260-pixel box.

## research-tools.svg, Phase 3, 2026-10-18

Drawn for the Research tools page in the style of `mcp.svg`: a Research Analyst turn on the left, the gateway's paper tools, call_mcp_tool with the MCP client manager, and the export tools with the market data reader in the middle, and SearXNG, the tradingmachine MCP server and UBI on the right, with the study's data folder below the export tools. Rows two and three are 80 units tall so that the hidden tool names fit on their own lines.

`website.svg`, added on 31 October 2026, was drawn for the conversation in the user's dark style and then converted the same way: its style block, background and fixed size were removed and its path ids prefixed with `website-`.
