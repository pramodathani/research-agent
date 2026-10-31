# research_analysts/project_stage_keeper.py

## Where the stage is kept

The current stage and when it started are fields of research_analyst.toml, so `research-analysts list`, the API and a restart all see the same thing. The history is a separate append-only stage_history.jsonl in the Research Analyst's folder, because research_analyst.toml is written by a small TOML writer that only handles plain values and lists of strings.

## Who may move a project

- The Research Analyst moves forward one stage at a time with complete_stage, and only out of a stage without a gate.
- A gate is passed only when the user approves its gate card; the request responder calls pass_gate. If the user moved the project somewhere else while the card was waiting, the approval does not move it again.
- The user can put a project in any stage, forwards or back, from the Projects page, the API or `research-analysts stage`. Moving past a gate this way counts as approving it, which the page's confirm dialog says.

## Models per stage

A stage asks for `planning_model` or `coding_model` from `[research_analysts]`; each is given to every backend in the Research Analyst's order that offers it as its model or one of its other_models. On this machine only coding_model is set, to claude-sonnet-5-5, so planning stages keep the claude backend's configured Opus and coding stages switch it to Sonnet. Backends that do not offer the model, such as deepseek, keep their own.

The model router keeps the stage's models separately from the user's /model choice. A /model choice wins until the user picks Auto again, which brings the stage's model back. A model switch in the Claude Code backend keeps the conversation, so changing stage does not lose context.

## Locking

A threading lock covers read-modify-write of research_analyst.toml and the history append, because complete_stage runs in a Research Analyst's task while the API or the responder may move the same project at once.

## Two ResearchAnalystStore objects

The builder creates the keeper with its own ResearchAnalystStore over the same workspace. The store holds no state of its own; every read goes to disk and every write replaces the file in one step, so two instances are safe.

## Skipping Hand-off for papers that cannot be traded

On 31 October 2026 the user asked that only papers which can become a trading or investment strategy be handed to trading-agent. The Research Analyst gives its verdict with complete_stage's `tradeable` argument when it finishes Adapt to India, and `record_tradeable` saves it in research_analyst.toml. `_next_stage` steps over Hand-off when the verdict is false, for both `advance` and `pass_gate`, so the Publish gate's approval leads straight to Upkeep.

The verdict is asked for at Adapt to India rather than at Results because that is where the Research Analyst plans what the study produces, and the user approves it together with the India plan. It can be revised later, because results sometimes show a strategy is or is not practical. `set_stage` ignores the verdict on purpose: the user can always put a project in Hand-off by hand. A verdict of None, which every project made before this rule has, keeps the old behaviour of going through Hand-off.
