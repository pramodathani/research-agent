# file_routes.py

The user's files (Agents.md, User.md, ResearchRules.md and each Research Analyst's Persona.md) can be edited through the API, because the agents cannot edit them and the user needs a way to. Each Research Analyst's Memory.md is listed too, because the user may want to correct what a Research Analyst remembers.

## Why Memory.md is checkpointed first

Memory.md is otherwise written only by the Research Analyst, and every Research Analyst write is checkpointed. A user edit is checkpointed in the same way, so it can be undone from the checkpoints page. If the snapshot fails, the edit still goes ahead and the failure is logged, because losing the ability to undo is less harmful than refusing the user's edit.

## Paths

Every name goes through `WorkspaceLayout.user_owned_file`, which accepts only the known file names. A name such as `../../.env` is refused with 400.

## Proposals

The proposal list includes the difference each proposal would make, so the frontend can show it without a second request. Accepting or rejecting a proposal that is not pending answers 409, because the request conflicts with the proposal's current state rather than being malformed.

## History

Until 2026-10-18 a new TradingRules.md was checked before saving. The risk engine read its limits from that file, and a typing mistake that made them unreadable would have made it refuse every new position, so the new text was written to a temporary file and read with the same `TradingLimitsReader`; if that failed, nothing was saved and the answer was 400 with the reason. When trading-agent was turned into research-agent, TradingRules.md was replaced by ResearchRules.md, which no code parses, so the check was removed.
