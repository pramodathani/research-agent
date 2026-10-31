# The workbench

A Research Analyst that recreates a study writes a real piece of software: a Python package with its own git repository, a virtual environment, tests, data, results, charts and often a small companion web site. Phase 2 of the [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) gave each Research Analyst what that work needs, in the way a developer has a desk, a terminal and a build server. This page describes the five parts of that workbench.

| Part | What it gives the Research Analyst |
|---|---|
| [The project folder](#the-project-folder) | One writable folder per Research Analyst, `workspace/projects/<research_analyst>/`, where the study's repository lives |
| [The git author](#the-git-author) | Commits made in the sandbox carry your name and email, set once in `research_agent.toml` |
| [Long jobs](#long-jobs) | Commands that run for hours, survive a restart of the gateway, and wake the Research Analyst when they end |
| [Code search](#code-search) | `find_files` and `search_text`, to find files by name and lines by content |
| [Pictures of its own pages](#pictures-of-its-own-pages) | `view_image` draws SVG charts, and `screenshot_page` shows a local web page as a reader would see it |

## The project folder

Each Research Analyst has its own project folder, `workspace/projects/<research_analyst>/`, such as `workspace/projects/momentum/`. The gateway creates it when it builds the Research Analyst, so every Research Analyst has one from its first start. The study's code, tests, data and results go there, and the Research Analyst usually makes the folder, or a folder inside it, a git repository of its own.

The harness's own repository ignores `workspace/projects/` in `.gitignore`, because each study is a separate repository and your own data, and a repository inside another one would only confuse git. The tree below shows where the folder sits in the workspace.

```text
workspace/
├── shared/                your files: Agents.md, User.md, ResearchRules.md, subagents
├── research_analysts/<research_analyst>/    the Research Analyst's memory, notes, sessions, journal, jobs and scratch folder
└── projects/<research_analyst>/    the Research Analyst's study: its repository, .venv, tests, data and results
```

The list below says how each part of the harness treats the project folder.

- **The terminal.** The bash sandbox binds the folder writable, and a fresh terminal starts in it. Before Phase 2 the scratch folder was the only place the sandbox could write.
- **The file tools.** `write_file` and `edit_file` may write anywhere inside the project folder, as well as in the Research Analyst's own `memory/`, `notes/` and `scratch/` folders and its `Memory.md`.
- **The instructions.** The Research Analyst's instructions name the folder and ask it to give the file tools absolute paths there, because a relative path starts at the Research Analyst's own folder, `workspace/research_analysts/<research_analyst>/`.

Checkpoints do not cover the project folder. The study's own git history is how its changes are recorded and undone.

## The git author

Inside the sandbox, `HOME` is the Research Analyst's scratch folder, so git cannot find your `~/.gitconfig` and would not know whose name to put on a commit. The `[workbench]` table in `research_agent.toml` names the author instead, as [Configuration](../get-started/configuration.md#workbench) shows. On this machine it holds the values below.

```toml
[workbench]
git_author_name = "Pramod Athani"
git_author_email = "pramod.athani@gmail.com"
```

The gateway passes these values into every sandbox, including the sandbox of each long job, as the four variables git reads: `GIT_AUTHOR_NAME`, `GIT_COMMITTER_NAME`, `GIT_AUTHOR_EMAIL` and `GIT_COMMITTER_EMAIL`. When both values are set, the Research Analyst's instructions also say that git already commits as "Pramod Athani <pramod.athani@gmail.com>", so a plain `git commit` is enough. That sentence was added after the acceptance run, in which the Research Analyst did not know about the variables and passed the author with `git -c` on every commit.

Empty values, the default, set nothing, and each repository then uses whatever author it is given.

## Long jobs

Some steps of a study take far longer than a terminal command may run: downloading twenty years of bhavcopy archives, running a large backtest grid, or keeping a preview web server up while the Research Analyst checks its companion site. A terminal command is stopped after `[sandbox] command_timeout_seconds`, 120 seconds by default, and `bash_background` runs inside the Research Analyst's terminal, so it dies when the terminal or the gateway restarts. Long work therefore goes to a **job**. The table below lists the four job tools.

| Tool | What it does |
|---|---|
| `job_start` | Starts a shell command as a job, given a short name, and returns the job's id at once |
| `job_list` | Lists the Research Analyst's jobs, newest last, each one running, finished with its exit status, stopped or lost |
| `job_log` | Shows the last lines a job printed, 50 by default and at most 500, and whether it still runs |
| `job_stop` | Stops a running job, such as a preview server that is no longer needed |

### How a job runs

A job is not a child of the gateway. It is a transient systemd user unit, started with `systemd-run --user`, so systemd owns the process, much as it owns the gateway's own service. The steps below follow one job from start to report.

1. `job_start` writes the command to `scratch/jobs/<id>/command.sh` in the Research Analyst's folder and asks systemd to run it as the unit `research-agent-job-<research_analyst>-<id>`.
2. The unit runs the command inside the Research Analyst's bwrap sandbox, from its project folder, with the same rules as the terminal: the same writable folders, the same hidden secrets and the same git author.
3. Everything the command prints is appended to `scratch/jobs/<id>/output.log`, and when the command ends its exit status is written to `scratch/jobs/<id>/exit_status`.
4. The job's record, with its id, name, command, unit and times, is kept in `workspace/research_analysts/<research_analyst>/jobs/jobs.json`. That file is outside the sandbox, so the Research Analyst's own commands cannot change it.
5. The **job watcher** in the gateway checks every running Research Analyst's jobs every 10 seconds. When a job's unit has gone, it records the job as finished, or as lost if the unit left no exit status because it was killed or crashed.
6. The watcher then wakes the Research Analyst with a message that names the job, its exit status and its last 30 lines of output, under the trigger source `job`. The Research Analyst carries on from there without polling.

A job that ends while the gateway is down is noticed on the first check after the gateway starts again, because the job's record and exit status are on disk. Each ended job is reported once. A job the Research Analyst stops with `job_stop` is not reported, because the Research Analyst already knows.

The Research Analyst's answer to a job's message is pushed to your phone like its answer to a scheduled job, as an `research_analyst_reports` notification on [Telegram](../telegram_setup.md#7-choose-what-is-pushed-to-you) and in the [Android app](../using/android-app.md#notifications), once those are switched on.

Every job is stopped by systemd after a day at most, through the unit's `RuntimeMaxSec`, so a forgotten loop cannot run for ever. You can see the running jobs of every Research Analyst with the command below.

```bash
systemctl --user list-units 'research-agent-job-*'
```

### A job or a background command

The two ways of running something in the background suit different work. The table below compares them.

| | `bash_background` | `job_start` |
|---|---|---|
| Runs in | The Research Analyst's own terminal | Its own sandbox, under systemd |
| Survives a restart of the gateway | No | Yes |
| Longest run | Until the terminal restarts | One day |
| How the Research Analyst learns it ended | It checks with `bash_check` | The job watcher wakes it |
| Suits | A command of a few minutes | Downloads, backtest grids, preview servers |

`bash_background`'s own description now tells the Research Analyst to use `job_start` for anything that runs longer than a few minutes.

### Tested on 18 October 2026

The whole workbench was tried end to end with a throwaway Research Analyst on 18 October 2026. The steps below are what happened.

1. The Research Analyst built a small package, `returns_toolkit`, in its project folder, with a `.venv` and 10 passing pytest tests.
2. It made two commits, one per phase of the work, and both were authored "Pramod Athani <pramod.athani@gmail.com>".
3. It started a job that ran for 150 seconds.
4. While the job ran, the gateway was restarted. The job kept ticking.
5. The job finished with exit status 0. The restarted gateway's watcher reported it within the same second, and the Research Analyst answered 12 seconds later, without having polled.

## Code search

A study soon grows past what a Research Analyst can keep in mind, so two tools search it. Both look in the project folder unless the Research Analyst names another folder it may read, and both skip folders that hold thousands of files nobody means to search: `.git`, `.venv`, `venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `.ruff_cache` and `.mypy_cache`. The table below describes them.

| Tool | What it finds | Limits |
|---|---|---|
| `find_files` | Files whose paths match a glob pattern, such as `**/*.py` or `results/**/*.csv` | At most 200 paths, relative to the folder |
| `search_text` | Lines that match a Python regular expression, listed as `path:line: text`, optionally only in files matching a glob such as `**/*.py`, and optionally ignoring case | At most 100 matches; files over 1 MB and files that look binary are skipped; each line is cut at 200 characters |

The search is written in Python rather than calling ripgrep, because ripgrep is not installed on this machine outside Claude Code. Both tools apply the read rules to every file, following links to where they really point, so a hidden secret such as a `.env` file is never listed or searched even when it sits in the folder searched. They run in the gateway rather than in the sandbox, so this check is what keeps secrets out; it was added on 18 October 2026 after a test found that a hidden `.env` and a link to it could be searched.

## Pictures of its own pages

A Research Analyst draws charts for each study and often a companion web site, and it should check them as a reader would see them, as Claude Code did for the Jegadeesh and Titman site with headless Chrome screenshots. Two tools let it look.

`view_image` now also accepts SVG files, which many charts are. It draws the SVG as a PNG at twice its size with `rsvg-convert`, into the Research Analyst's `scratch/screenshots/` folder, and shows the model that picture, because models are sent pixels rather than drawings.

`screenshot_page` opens a page in a fresh headless Chrome, takes a picture and shows it to the model, and Chat shows the picture under the tool's card. The table below lists what it accepts.

| Argument | What it means |
|---|---|
| `target` | An HTML or SVG file the Research Analyst may read, as an absolute path or one relative to its Research Analyst folder, or an address on `127.0.0.1` or `localhost`, such as a preview server started with `job_start` |
| `width` | The window's width in pixels, 1280 by default; about 400 shows the phone layout |
| `height` | The window's height in pixels, 900 by default |
| `full_page` | Whether to capture the whole page rather than the first screen |
| `wait_seconds` | How long to wait after the page loads, 1 second by default and at most 20, for charts that draw themselves |

Internet addresses are refused; the Research Analyst uses the browser tools for those. The page itself may still load scripts and fonts from the internet, as the companion sites do. Each call starts its own Chrome and closes it afterwards, so it shares nothing with the Research Analyst's own browser, and the picture is saved in `scratch/screenshots/`.

`screenshot_page` is the one tool that opens local addresses, which the browser tools refuse. [Security](../architecture/security.md#local-pages-for-screenshot_page) explains why that exception is safe.
