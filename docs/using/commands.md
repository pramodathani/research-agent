# Commands

`bin/research-agent` with no subcommand opens [the terminal program](terminal.md), a full-screen chat that does everything the web page does. The subcommands below are for scripts, setup and checks. Run any command with `--help` for its options.

| Command | What it does |
|---|---|
| (none) | Opens the terminal program on the analyst used last, or the one named with `--analyst NAME` |
| `-p TEXT [--analyst NAME] [--output-format text\|json\|stream-json]` | Sends one message or slash command and prints the reply, like `claude -p`; text piped on standard input goes before it |
| `serve` | Runs the gateway and its analysts; the service normally does this |
| `doctor` | Checks everything the agent depends on |
| `send [--analyst NAME] TEXT` | The same as `-p` with the text format; kept for scripts that use it |
| `analysts list`, `new NAME --project TEXT [--source TEXT] [--instructions TEXT]`, `retire NAME`, `restore NAME`, `stage NAME STAGE [--reason TEXT]` | List every analyst with its state, project and stage, create one and start it, retire one, bring a retired one back, or put a project in another stage, through the running gateway; [Creating an analyst](../analysts/index.md#creating-an-analyst) and [Projects and stages](../analysts/projects.md#how-a-project-moves) explain them |
| `proposals list`, `accept ID`, `reject ID` | The analysts' proposed changes to your files |
| `checkpoints list [--analyst NAME]`, `restore [--analyst NAME] ID` | Snapshots of an analyst's own files; the analyst is general unless named |
| `skills list`, `import SOURCE` | Your skills and the analysts' own; import from a folder, zip or git URL |
| `mcp list` | Each MCP server's state and tools |
| `packages install SOURCE`, `list`, `remove NAME` | Packages of skills, subagents, MCP servers, hooks and apps |
| `apps list`, `enable NAME`, `disable NAME` | The packages' web apps and their systemd units |
| `subagents list` | The subagent definitions |
| `pairing list`, `approve CODE`, `revoke CHAT_ID` | Telegram chats allowed to command the analysts, once Telegram is switched on |

`bin/research-agent` changes to the project folder first, so it can be run from anywhere.
