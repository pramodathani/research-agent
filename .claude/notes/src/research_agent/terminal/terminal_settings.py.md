# terminal_settings.py

The state folder follows the XDG base directory rule (`$XDG_STATE_HOME`, else `~/.local/state`), where per-user program state belongs, rather than the repository or the workspace, which the Research Analysts own.

`collapsed_cards` holds the side panel cards that are folded, by short name (`research_analyst`, `model`, `context`, `tools`, `outputs`). A settings file written by the trading harness may still name `funds`, `pnl` or `orders`; those names match no card and are harmless.
