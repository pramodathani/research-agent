# command_line.py

`-p`, `--research-analyst` and `--output-format` are top-level options, not a subcommand, to match `claude -p`. `--research-analyst` is stored as `chosen_research_analyst` because `send` and `checkpoints` have their own `--research-analyst` with a default, and argparse lets a subparser's default overwrite a top-level value of the same name.

Since 2026-10-18 a bare `research-agent` opens the terminal program, as a bare `claude` does, and `serve` must be named. The systemd unit (`deploy/research-agent.service`) and every page of the docs already called `serve` explicitly, so nothing that starts the gateway changed. `--research-analyst` also picks the Research Analyst the terminal program opens on.

On 2026-10-18 the `preflight` subcommand, which ran the doctor with the going-live checks before trading with real money, was removed when trading-agent was turned into research-agent.

The `research_analysts` command, with `list`, `new NAME --project ... [--source ...] [--instructions ...]`, `retire NAME` and `restore NAME`, was added on 2026-10-18 for Phase 1.
