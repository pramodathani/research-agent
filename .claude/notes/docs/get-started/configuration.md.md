# configuration.md

## The [research_analysts] table, since 2026-10-18

Phase 1 replaced the `[[research_analysts]]` list with an `[research_analysts]` table of defaults (`ResearchAnalystsConfiguration` in `configuration/agent_configuration.py`), and moved each Research Analyst's own settings into `workspace/research_analysts/<name>/research_analyst.toml` (`ResearchAnalystConfiguration`, written by `research_analysts/research_analyst_store.py`). The page documents both, and shows general's real record. The old `enabled` key is gone; `retired` in the record takes its place.

`sleep_after_minutes` defaults to 30 and accepts no "off" value from TOML, because TOML has no null and leaving the key out gives the default; the page therefore does not describe a way to switch sleeping off. The `[telegram] default_research_analyst` default was corrected from "the first Research Analyst" to `"general"`, which is what the code says.

## [workbench], Phase 2, 2026-10-18

The `[workbench]` section documents `WorkbenchConfiguration` in `configuration/agent_configuration.py` and how `ResearchAnalystBuilder._git_environment` turns it into the four git variables. The note that `[sandbox] passed_environment` takes precedence comes from `BashSandbox`, which applies the passed variables after the fixed ones.

## mcp_servers.json and tradingmachine_environment_file, Phase 3, 2026-10-18

`tradingmachine_environment_file` is now also where the export tools' market data reader builds its UBI client from, and without it they answer that market data is not available (`MarketDataError` in `market_data/market_data_reader.py`). The row deliberately does not say the values stay out of the gateway's environment, because tradingmachine's configuration loads them into it.

A new section documents the keys of an `mcp_servers.json` entry from `McpServerConfiguration` in `extensions/mcp_server_configuration.py`, including research-agent's own `disabled_tools`. The introduction now names the file as the third one read at start, because `Application` stops with an error when it is invalid.

The `[telegram]` and `[push]` rows said both were off "until research-agent has its own bot" or Firebase app. Commits 4eb5ff7 and 1a11fdf switched both on before Phase 2, so the rows now say `true` on this machine.
