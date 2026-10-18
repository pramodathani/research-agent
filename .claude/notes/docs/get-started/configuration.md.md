# configuration.md

## The [analysts] table, since 2026-10-18

Phase 1 replaced the `[[analysts]]` list with an `[analysts]` table of defaults (`AnalystsConfiguration` in `configuration/agent_configuration.py`), and moved each analyst's own settings into `workspace/analysts/<name>/analyst.toml` (`AnalystConfiguration`, written by `analysts/analyst_store.py`). The page documents both, and shows general's real record. The old `enabled` key is gone; `retired` in the record takes its place.

`sleep_after_minutes` defaults to 30 and accepts no "off" value from TOML, because TOML has no null and leaving the key out gives the default; the page therefore does not describe a way to switch sleeping off. The `[telegram] default_analyst` default was corrected from "the first analyst" to `"general"`, which is what the code says.

## [workbench], Phase 2, 2026-10-18

The `[workbench]` section documents `WorkbenchConfiguration` in `configuration/agent_configuration.py` and how `AnalystBuilder._git_environment` turns it into the four git variables. The note that `[sandbox] passed_environment` takes precedence comes from `BashSandbox`, which applies the passed variables after the fixed ones.
