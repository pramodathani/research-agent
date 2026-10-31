---
name: study-template
description: How to lay out a new study's repository, Python package, tests, README and code style, following the Jegadeesh and Titman India study. Use it at the Intake stage when starting a project, and whenever adding files to a study.
---

# Study template

Every study is its own git repository and installable Python package in your project folder. It is published on its own later, so that researchers can find each study separately. The reference study is Jegadeesh and Titman (1993) on NSE shares: read-only at `~/Projects/research/jstor/jegadeesh_and_titman/`, and public at https://github.com/pramodathani/jegadeesh-titman-momentum-india. Read its README and code when you are unsure how something should look.

## Names

- **Repository:** `Research-Paper-` followed by a searchable title of the form `<First-Author>-<Second-Author>-<Topic>-India`, such as `Research-Paper-Jegadeesh-Titman-Momentum-India`. The prefix makes the user's research repositories stand out on GitHub, and `github_create_repository` adds it if you leave it out. The repository's description starts with `Research Paper - `, such as `Research Paper - Jegadeesh and Titman (1993) momentum for Indian shares`.
- **Package:** the title without the prefix, in lower-case snake case and ending in `_india`, such as `jegadeesh_titman_momentum_india`.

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
├── data/ or bhavcopy/  downloading and parsing raw data
├── <topic>/            the study itself: returns, signals, portfolios, statistics
├── site/               the companion web page and its data snapshot (companion-site skill)
└── scripts/            one command-line program per step, each run with python -m
tests/                  unit tests on small made-up data with known answers; no network
results/                tables as CSV, summary.md, charts
data/                   raw and intermediate data, git-ignored, with a README.md saying where each file came from
.claude/notes/          one Markdown note per source file holding the reasoning behind it
```

Keep the paper's PDF out of git unless its licence allows sharing. Results tables are small and go in git.

## Environment

1. Create the study's own environment in the project folder with `python3.14 -m venv .venv`.
2. Install the study with `.venv/bin/pip install -e ".[test]"`.
3. Install the backtesting engine with `.venv/bin/pip install -e ~/Projects/data-and-analytics --no-deps`, and import it as `data_and_analytics.backtesting`.
4. Keep `tradingmachine` out of the required dependencies. Make it an optional `live` extra, so strangers can rerun the research without it.

## README sections, in this order

1. A title.
2. One paragraph on what was replicated.
3. **In one line:** the main result, with its biggest catch.
4. A chart.
5. The interactive companion.
6. Headline results as a table.
7. What the Indian data says, as numbered findings.
8. The paper in brief.
9. What was changed for India, and why, as a table.
10. Data.
11. Detailed results.
12. Caveats, including how many variants were tried.
13. Reproducing the results, with exact commands.
14. Repository layout.
15. Citation.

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
