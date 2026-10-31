# Commands

`bin/research-agent` with no subcommand opens [the terminal program](terminal.md), a full-screen chat that does everything the web page does. The subcommands below are for scripts, setup and checks. Run any command with `--help` for its options.

| Command | What it does |
|---|---|
| (none) | Opens the terminal program on the Research Analyst used last, or the one named with `--research-analyst NAME` |
| `-p TEXT [--research-analyst NAME] [--output-format text\|json\|stream-json]` | Sends one message or slash command and prints the reply, like `claude -p`; text piped on standard input goes before it |
| `serve` | Runs the gateway and its Research Analysts; the service normally does this |
| `doctor` | Checks everything the agent depends on |
| `send [--research-analyst NAME] TEXT` | The same as `-p` with the text format; kept for scripts that use it |
| `research-analysts list`, `new NAME --project TEXT [--source TEXT] [--instructions TEXT]`, `retire NAME`, `restore NAME`, `stage NAME STAGE [--reason TEXT]` | List every Research Analyst with its state, project and stage, create one and start it, retire one, bring a retired one back, or put a project in another stage, through the running gateway; [Creating a Research Analyst](../research_analysts/index.md#creating-a-research-analyst) and [Projects and stages](../research_analysts/projects.md#how-a-project-moves) explain them |
| `proposals list`, `accept ID`, `reject ID` | The Research Analysts' proposed changes to your files |
| `checkpoints list [--research-analyst NAME]`, `restore [--research-analyst NAME] ID` | Snapshots of a Research Analyst's own files; the Research Analyst is general unless named |
| `skills list`, `import SOURCE` | Your skills and the Research Analysts' own; import from a folder, zip or git URL |
| `mcp list` | Each MCP server's state and tools |
| `packages install SOURCE`, `list`, `remove NAME` | Packages of skills, subagents, MCP servers, hooks and apps |
| `apps list`, `enable NAME`, `disable NAME` | The packages' web apps and their systemd units |
| `subagents list` | The subagent definitions |
| `pairing list`, `approve CODE`, `revoke CHAT_ID` | Telegram chats allowed to command the Research Analysts, once Telegram is switched on |

`bin/research-agent` changes to the project folder first, so it can be run from anywhere.
