---
name: study-template
description: How to lay out a new study's repository, Python package, tests, README and code style. Use it at the Intake stage when starting a project, and whenever adding files to a study.
---

# Study template

Every study is its own git repository and installable Python package in your project folder. It is published on its own later, so that researchers can find each study separately and rerun it without research-agent. This skill describes everything a study needs; there is no example study to copy.

## Names

- **Repository:** `Research-Paper-` followed by a searchable title of the form `<First-Author>-<Second-Author>-<Topic>-India`, such as `Research-Paper-Jegadeesh-Titman-Momentum-India`. The prefix makes the user's research repositories stand out on GitHub, and `github_create_repository` adds it if you leave it out. The repository's description starts with `Research Paper - `, such as `Research Paper - Jegadeesh and Titman (1993) momentum for Indian shares`.
- **Package:** the title without the prefix, in lower-case snake case and ending in `_india`, such as `jegadeesh_titman_momentum_india`.
- **Console scripts:** a short hyphenated name for each program a reader runs, such as `jt-momentum-app` for the companion site's local server.

## Layout

```
pyproject.toml          hatchling; name, description, keywords, MIT licence, author from the author-identity skill
README.md               leads with the result in one line, then headline results, then everything else
LICENSE                 MIT, "Copyright (c) <year> Pramod Athani"
CITATION.cff            the study and, under references, the original paper with its DOI
.gitignore              anchored rules: /data/, /pdf/, .env, .venv/, __pycache__/, *.egg-info/
paper/                  the paper's PDF (git-ignored when it is not openly licensed), summary.md, literature.md
plan/                   india_plan.md, the plan the user approved
src/<package>/
├── data/               downloading and parsing raw data, one class per source
├── <topic>/            the study itself: returns, signals, portfolios, statistics
├── site/               the companion web page and its data snapshot (companion-site skill)
└── scripts/            one command-line program per step, each run with python -m
tests/                  unit tests on small made-up data with known answers; no network
results/                tables as CSV, summary.md, charts
data/                   raw and intermediate data, git-ignored, with a README.md saying where each file came from
.claude/notes/          one Markdown note per source file holding the reasoning behind it
```

Keep the paper's PDF out of git unless its licence allows sharing. Results tables are small and go in git. Anchor the `.gitignore` rules with a leading `/`, because an unanchored `data/` also hides `src/<package>/site/data/`.

## pyproject.toml

Use hatchling, and make sure the wheel contains the site's files as well as the code:

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "<package-with-hyphens>"
version = "<YYYY.MM.DD>"
description = "<one line naming the paper and saying it is recreated for Indian shares>"
readme = "README.md"
license = "MIT"
requires-python = ">=3.14"
keywords = [
    "<topic>",
    "NSE",
    "India",
    "replication",
]
dependencies = [
    "numpy",
    "pandas",
    "pyarrow",
]

[project.optional-dependencies]
test = [
    "pytest",
]
live = [
    "tradingmachine",
]

[project.scripts]
<short-name>-app = "<package>.site_server:SiteServerApplication.main"

[tool.hatch.build.targets.wheel]
packages = [
    "src/<package>",
]
```

Fill the `[project]` author fields from the author-identity skill. Pin nothing tighter than the study needs, so a stranger can install it later.

## Environment

1. Create the study's own environment in the project folder with `python3.14 -m venv .venv`.
2. Install the study with `.venv/bin/pip install -e ".[test]"`.
3. Install the backtesting engine with `.venv/bin/pip install -e ~/Projects/data-and-analytics --no-deps`, and import it as `data_and_analytics.backtesting`.
4. Keep `tradingmachine` out of the required dependencies. Make it the optional `live` extra, so strangers can rerun the research without it.

## Tests

- Test each class on a small table you build by hand in the test, whose right answer you worked out yourself, such as five shares over four months where you know which share ranks first.
- Test the corners the paper's method depends on: the first and last month of the sample, a share that stops trading, a month with a missing price, ties in a ranking, and an empty portfolio.
- Never touch the network or the real data in tests. A test of a downloader feeds it a saved sample response.
- Before the Results stage, add one end-to-end test that runs the whole study on a made-up dataset small enough to finish in seconds.

## README sections, in this order

1. A title.
2. One paragraph on what was replicated.
3. **In one line:** the main result, with its biggest catch.
4. A chart.
5. The interactive companion, linked.
6. Headline results as a table.
7. What the Indian data says, as numbered findings.
8. The paper in brief.
9. What was changed for India, and why, as a table.
10. Data: each source, its period and coverage, and what is missing.
11. Detailed results.
12. Caveats, including how many variants were tried.
13. Reproducing the results, with exact commands.
14. Repository layout.
15. Citation.

Write the README for a researcher who has not read the paper recently: say what a number means the first time it appears, and give every return with its period, such as "1.2% a month".

## Code style

The user reads and maintains this code, so follow these rules strictly:

- Use object-oriented Python. Behaviour lives in classes whose methods work on the object's own state, and each case gets its own small class in its own module. Avoid free-standing module-level functions. A script's `if __name__ == '__main__':` block only creates the application object and calls its method, such as `CompareApplication().run()`.
- Write simple Python that someone with a year's experience can follow. Prefer a plain loop, an explicit `if` and a named variable over nested comprehensions, clever one-liners, decorators, metaclasses or `getattr` tricks. Some duplication is fine.
- Follow the Google Python style guide. Every module has a docstring, and every class, function and method, including tests, has a Google-style docstring with `Args:`, `Returns:` and `Raises:` sections that give each type.
- Spell names out in full, such as `ranking_months` and never `rm`, keeping well-known abbreviations such as `NSE`.
- Put every element of a list or dictionary literal on its own line, with a trailing comma.
- Never split a sentence in a docstring, comment or string across lines.
- Write no explanatory comments in code or configuration files. Reasoning, trade-offs and history go in `.claude/notes/<path>.md`, one note per source file, mirroring the source tree.
- Use single quotes, Python 3.14 syntax and type annotations, and keep lines under 80 characters where possible. Run `ruff check` and `ruff format` before committing.

## Commits

Commit in phases, one purpose per commit, ordered so each commit leaves the study working: configuration and layout first, then each component with its tests. git is already set up with the user's name.
