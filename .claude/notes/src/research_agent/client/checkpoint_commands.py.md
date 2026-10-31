# checkpoint_commands.py

`research-agent checkpoints list [--research-analyst main] [--limit 20]` and `research-agent checkpoints restore <id> [--research-analyst main]`. It works directly on the Research Analyst's checkpoint repository, so it needs no running gateway, and restoring while the gateway runs is safe: the Research Analyst reads Memory.md fresh before every turn.

After a restore it prints the id of the snapshot taken just before, so the user can undo the restore with the same command. The web interface's Checkpoints page (milestone 18) will call the same `Checkpoints` class.
