# research_analysts/project_stages.py

## Where the ten stages come from

The stages and the three gates are the ones in the research-agent plan ("The life of a research project", agreed on 2026-10-18): Intake, Reading, Adapt to India (gate), Data, Build and test, Results, Companion site, Publish (gate), Hand-off (gate), Upkeep. The user decided that Research Analysts stop only at these three gates, not at the end of every stage.

## Why the instructions live in code

Each stage's instructions are what the Research Analyst reads in its system prompt and in complete_stage's answer. They are kept with the stage list rather than in a workspace file, because the stage names are also stored in every research_analyst.toml and checked by the API; a user-editable copy could drift from them. The house rules a user may change stay in ResearchRules.md, which the instructions point to.

## Planning or coding

The user asked for Opus for planning and Sonnet for coding (2026-10-18). Reading, Adapt to India, Results and Publish are planning; Data, Build, Companion site, Hand-off and Upkeep are coding. Intake is planning because it involves judging the source and asking the user for PDFs. Hand-off is coding because the work is building a package, even though it ends at a gate.

## Gates in Phase 5 and Phase 6

The Publish and Hand-off gates exist from Phase 5, but the tools that act on their approval (gated GitHub publishing and the trading-agent package builder) come in Phase 6. Until then an approval only moves the stage.
