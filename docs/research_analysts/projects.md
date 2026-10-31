# Projects and stages

A research project takes many sessions: reading a paper, planning the Indian version, fetching data, writing and testing code, and reporting the results. Without a shared idea of where a project stands, you would have to ask each Research Analyst, and a Research Analyst could drift into publishing or coding before you had agreed its plan. Phase 5 of the [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) therefore gave every project ten stages. The Research Analyst works through them on its own, and waits for your approval at three of them, called gates.

The diagram below shows the ten stages in order. The dot is the project: it moves from stage to stage and stops at each gate until you approve.

<figure class="diagram">
--8<-- "docs/assets/diagrams/project-stages.svg"
<figcaption>The orange dot is a project moving through its stages. It stops at the three gates, Adapt to India, Publish and Hand-off, until you approve. After the hand-off, Upkeep refreshes the study every month, which runs from the data onwards again.</figcaption>
</figure>

The table below says what each stage produces and which model does the work.

| Stage | What it produces | Model |
|---|---|---|
| 1. Intake | The paper in `paper/`, and the study's repository started with the `study-template` skill | Planning |
| 2. Reading | `paper/summary.md`, every table to reproduce with its page, and `paper/literature.md` | Planning |
| 3. Adapt to India, a gate | `plan/india_plan.md`: what changes for India and why, where the data comes from, which tables and tests | Planning |
| 4. Data | The data in the git-ignored `data/` folder, UBI first, with `data/README.md` and real coverage counts | Coding |
| 5. Build and test | The study as a tested package, with backtests run on the [shared backtesting engine](../agent/backtesting.md), committed in phases | Coding |
| 6. Results | `results/summary.md`, each table next to the paper's, before and after costs, checked by `backtest_reviewer` | Planning |
| 7. Companion site | The paper-styled web page, built with the `companion-site` skill | Coding |
| 8. Publish, a gate | A secret scan and a list of exactly what will become public | Planning |
| 9. Hand-off, a gate | The trading-agent package: strategy skill, strategy brief in Markdown and HTML, monthly target command, risk limits, capital minimum and backtest summary; skipped when the paper is not tradeable | Coding |
| 10. Upkeep | A monthly refresh of the data, results, site and target portfolios | Coding |

The tools that act once you pass the Publish and Hand-off gates, and the monthly upkeep job, are described in [Publishing, hand-off and test orders](publishing.md).

## How a project moves

A new project Research Analyst starts at Intake, and the general Research Analyst has no stages. The Research Analyst sees its current stage in its system prompt: the stage's instructions, all ten stages with its own marked, and what to do when the stage is finished. It finishes a stage by calling `complete_stage` with a summary of what the stage produced. What happens next depends on the stage, as the steps below describe.

1. **A stage without a gate moves on at once.** The tool records the change and answers with the next stage's instructions, and the Research Analyst carries on.
2. **A gate stage sends you a gate card instead.** The card is a plan card titled, for example, "Adapt to India gate", holding the Research Analyst's summary. It appears in the web chat, on Telegram with buttons, and as a phone notification. The Research Analyst ends its turn and uses nothing while it waits. Calling `complete_stage` again while the card waits is refused, so you never get the same gate twice.
3. **Approving the card moves the project on.** The Research Analyst gets a message naming its new stage and that stage's instructions, with any note you added.
4. **Asking for changes keeps the project at the gate.** The Research Analyst gets your reasons, reworks the stage and calls `complete_stage` again, which sends a new card.

## Papers that cannot be traded

Not every paper can become a trading or investment strategy. A paper that only tests a theory, measures a feature of the market or builds a dataset has nothing for trading-agent to run. When the Research Analyst finishes the Adapt to India stage, `complete_stage` therefore requires a `tradeable` verdict, true or false, which is saved as `tradeable` in the Research Analyst's `research_analyst.toml` and shown at the end of the gate card. A project whose verdict is false goes from Publish straight to Upkeep, and the Projects page crosses out its Hand-off stage. The Research Analyst may revise the verdict at any later stage by passing `tradeable` to `complete_stage` again, and you can still put the project in Hand-off by hand.

## Moving a project by hand

You can also put a project in any stage at any time, forwards or back. This works from the Projects page, from `bin/research-agent research-analysts stage <name> <stage> --reason "..."`, or with `POST /api/projects/<name>/stage`. Moving a project past a gate this way counts as approving it. If you move a project while its gate card is waiting, approving the card later does not move it again.

Every change is recorded in two places. The table below describes them.

| Where | What it holds |
|---|---|
| `workspace/research_analysts/<name>/research_analyst.toml` | `stage` and `stage_started_at`, the project's stage now |
| `workspace/research_analysts/<name>/stage_history.jsonl` | One line per change: when, from which stage to which, by the Research Analyst or by you, and the summary or reason |

Each change is also published as a `project_stage` event, so open pages update at once.

## Models per stage

Planning stages use the planning model and coding stages the coding model, both set in the `[research_analysts]` table of `research_agent.toml`, as the table below shows. On this machine only `coding_model` is set, so planning stages keep the claude backend's configured Opus, and coding stages switch it to Sonnet.

| Setting | This machine | Meaning |
|---|---|---|
| `planning_model` | not set | The model for planning stages; not set means each backend's configured model |
| `coding_model` | `claude-sonnet-5-5` | The model for coding stages, given to each backend that offers it as its model or in `other_models` |

A backend that does not offer the model, such as DeepSeek, keeps its own. The switch keeps the conversation, because the Claude backend changes model at its next turn and resumes the same session. If you choose a model yourself with `/model`, your choice wins through every stage change until you choose Auto again, which brings back the stage's model.

## The Projects page

The Projects page, between Research Analysts and Chat in the menu, shows one card per project. Each card has four parts:

- **A strip of the ten stages.** Finished stages are shaded, the current stage is outlined in orange, and the gates have dashed outlines.
- **Where the project stands:** its current stage, what kind of work it is, and since when.
- **A notice when a gate card is waiting**, with a button that opens the Research Analyst's chat, where you approve or ask for changes.
- **A "Move to" menu** for putting the project in another stage, and the project's stage history.

The terminal's `bin/research-agent research-analysts list` also prints each project's stage.

## Starter skills

Six starter skills give the Research Analysts what you decided during the Jegadeesh and Titman study, and how to use their own databases. Each one describes everything directly, so none depends on an example study being available. They are written to `workspace/shared/skills/installed/` the first time the gateway starts, every Research Analyst can read them, and you can edit or delete them. The table below lists them.

| Skill | What it holds | Used at |
|---|---|---|
| `study-template` | The repository and package layout, names, `pyproject.toml`, environment, tests, README order and your code style | Intake, and whenever adding files |
| `nse-market-data` | UBI through tradingmachine first, with its known gaps, then NSE's bhavcopy, corporate action and index archives, with the full recipe for downloading them and building total returns | Adapt to India and Data |
| `companion-site` | The paper-styled static page, its files, typography and charts, how it is checked, its Pages workflow and the publishing tools | Companion site and Publish |
| `author-identity` | Your name, email, ORCID, SSRN ID, LinkedIn and GitHub, and how to show them in `CITATION.cff`, `pyproject.toml` and the page | Whenever writing anything that names you |
| `trading-agent-handoff` | The hand-off package's layout, its five required sections, the strategy brief in Markdown and HTML, and the rules for the target script, added in Phase 6 | Hand-off |
| `research-analyst-databases` | Which of the Research Analysts' own TimescaleDB, MongoDB and ChromaDB to use for what, the shared strategy-returns table and findings collections every study writes to, and how to connect; shown only when the sandbox has the databases' addresses | Data, Build and test, Results and Upkeep |
