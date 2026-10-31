"""The ten stages every research project moves through, three of which wait for the user's approval.

A project starts at intake and ends in upkeep. At a gate stage the Research Analyst prepares its work and asks for approval with complete_stage, and the project moves on only when the user approves. Each stage is either planning work, done with the stronger model, or coding work, done with the faster one.

Typical usage example:

  stages = ProjectStages()
  stage = stages.find('adapt')
  following = stages.following('adapt')
"""

import dataclasses

PLANNING = 'planning'
CODING = 'coding'


@dataclasses.dataclass(frozen=True)
class ProjectStage:
    """One stage of a research project.

    Attributes:
        name: The stage's short name, as stored in research_analyst.toml, such as "adapt".
        title: The stage's name for people, such as "Adapt to India".
        summary: What the stage produces, in a few words, for the Projects page.
        instructions: What the Research Analyst does in this stage and what it hands over at the end.
        gate: Whether the project waits for the user's approval before leaving this stage.
        work_kind: PLANNING or CODING, which decides the model used.
    """

    name: str
    title: str
    summary: str
    instructions: str
    gate: bool
    work_kind: str


STAGES = (
    ProjectStage(
        name='intake',
        title='Intake',
        summary='fetch and file the paper',
        instructions="Get the source into the project's paper/ folder: fetch open papers yourself, and ask the user with ask_user for a PDF from a paid or login-only source. Start the study's repository with the study-template skill: git init, the package layout, .gitignore, licence, CITATION.cff and a README stub, in a first commit.",
        gate=False,
        work_kind=PLANNING,
    ),
    ProjectStage(
        name='reading',
        title='Reading',
        summary='structured summary',
        instructions='Read the paper closely, with the paper_reader subagent or read_paper yourself, and write paper/summary.md: the hypothesis, data, method, every table you will reproduce with its numbers and page, and the conclusions. Use literature_scout for the work around it: replications, critiques and Indian studies, in paper/literature.md.',
        gate=False,
        work_kind=PLANNING,
    ),
    ProjectStage(
        name='adapt',
        title='Adapt to India',
        summary='changes and data plan',
        instructions="Write plan/india_plan.md, as ResearchRules.md asks: what has to change for India and why (universe, dates, data, hours, costs, settlement, short selling, benchmark, risk-free rate), where the data comes from (use the data_scout subagent and the nse-market-data skill; UBI first), which tables you will reproduce, the tests you will write, and where the Indian version cannot match the paper. Decide too whether the paper can become a trading or investment strategy that trading-agent could run, such as a portfolio rule rebalanced on a schedule, and say why in the plan; a paper that only tests a theory, measures a market feature or builds a dataset usually cannot. This stage is a gate: finish it with complete_stage, giving the plan's main points as the summary and setting tradeable to your verdict, and wait for the user's approval. A project that is not tradeable skips the Hand-off stage.",
        gate=True,
        work_kind=PLANNING,
    ),
    ProjectStage(
        name='data',
        title='Data',
        summary='resumable downloads',
        instructions='Fetch the data the approved plan names: export_instruments and export_prices from UBI first, then anything else with resumable downloads run as jobs with job_start. Keep raw data in the git-ignored data/ folder, write data/README.md saying what each file is, where it came from and when, and check coverage with real counts. Record what tradingmachine lacks with record_gap.',
        gate=False,
        work_kind=CODING,
    ),
    ProjectStage(
        name='build',
        title='Build and test',
        summary='package, tests, phase commits',
        instructions='Write the study as a tested Python package in its src/ layout, following the approved plan. Use the shared backtesting engine, data_and_analytics.backtesting, for backtests instead of writing your own. Tests run without the network; commit in phases, one purpose per commit.',
        gate=False,
        work_kind=CODING,
    ),
    ProjectStage(
        name='results',
        title='Results',
        summary='tables, costs, library gaps',
        instructions="Run the study and write results/summary.md: each reproduced table next to the paper's, results before and after Indian costs, t-statistics, drawdowns, and how many variants were tried. Have the backtest_reviewer subagent check the backtests and fix or report what it finds. Lead the README with the results and caveats.",
        gate=False,
        work_kind=PLANNING,
    ),
    ProjectStage(
        name='site',
        title='Companion site',
        summary='interactive paper page',
        instructions="Build the study's companion web page with the companion-site skill: a static, paper-styled page in the package's site/ folder, fed by a snapshot of derived results only. Check every part of it with screenshot_page, and serve it with preview_site so the user can open it on their phone, before finishing.",
        gate=False,
        work_kind=CODING,
    ),
    ProjectStage(
        name='publish',
        title='Publish',
        summary='GitHub and the website',
        instructions="Prepare the study for publication: scan the whole git history for secrets and personal account details, check the README, licence, CITATION.cff and author details (author-identity skill), and list exactly what will become public. You may create the private repository with github_create_repository and push to it with github_push before the gate; the user approves each call. This stage is a gate: finish it with complete_stage, saying what will be published where. Once the user passes it, make the repository public with github_make_public and then publish the companion page on the user's website with publish_site, each approved again.",
        gate=True,
        work_kind=PLANNING,
    ),
    ProjectStage(
        name='handoff',
        title='Hand-off',
        summary='trading-agent package',
        instructions="Build the strategy's trading-agent package in the project's handoff/ folder with the trading-agent-handoff skill: a skill explaining the strategy and its rules, a strategy brief in Markdown and HTML that trading-agent's agent reads to turn the study into its own trading strategy, a script that builds each month's target portfolio, suggested risk limits, a capital minimum and the backtest summary. Run check_handoff_package until it reports no problems; preview_test_order may dry-run an order or two. This stage is a gate: finish it with complete_stage and hand nothing over until the user approves. Once they pass it, install the package with install_into_trading_agent, approved again. Place a real order only if the user asks for a test order, and then only with place_test_order.",
        gate=True,
        work_kind=CODING,
    ),
    ProjectStage(
        name='upkeep',
        title='Upkeep',
        summary='scheduled refresh',
        instructions='Keep the study current. A monthly upkeep job was added to your schedule when the project entered this stage; each time it fires, refresh the data, rerun the tests and results, rebuild the site snapshot and the target portfolios, commit, push with github_push, republish the site with publish_site, reinstall the hand-off package with install_into_trading_agent when its targets or brief changed if the project has one, and tell the user what changed. This is the last stage; it does not finish.',
        gate=False,
        work_kind=CODING,
    ),
)


class ProjectStages:
    """The ordered list of stages, with lookups."""

    def names(self) -> list[str]:
        """Every stage's short name, in order.

        Returns:
            list[str]: The names.
        """
        names = []
        for stage in STAGES:
            names.append(stage.name)
        return names

    def all(self) -> tuple[ProjectStage, ...]:
        """Every stage, in order.

        Returns:
            tuple[ProjectStage, ...]: The stages.
        """
        return STAGES

    def first(self) -> ProjectStage:
        """The stage a new project starts in.

        Returns:
            ProjectStage: Intake.
        """
        return STAGES[0]

    def find(self, name: str) -> ProjectStage:
        """Looks a stage up by its short name.

        Args:
            name (str): The short name, such as "adapt".

        Returns:
            ProjectStage: The stage.

        Raises:
            ValueError: No stage has that name.
        """
        for stage in STAGES:
            if stage.name == name:
                return stage
        raise ValueError(
            f'No stage named {name!r}; the stages are: {", ".join(self.names())}'
        )

    def position(self, name: str) -> int:
        """Gives a stage's place in the order, starting from 1.

        Args:
            name (str): The short name.

        Returns:
            int: The position.

        Raises:
            ValueError: No stage has that name.
        """
        stage = self.find(name)
        return STAGES.index(stage) + 1

    def following(self, name: str) -> ProjectStage | None:
        """Gives the stage after another.

        Args:
            name (str): The short name.

        Returns:
            ProjectStage | None: The next stage, or None after the last.

        Raises:
            ValueError: No stage has that name.
        """
        position = self.position(name)
        if position == len(STAGES):
            return None
        return STAGES[position]
