# workspace/templates/agents/backtest_reviewer.md

## Why 80 turns and a running review file (Phase 5)

In the Phase 5 test project on 2026-10-18 the reviewer, then limited to 30 turns, ran out of steps before writing any report, and the Research Analyst had to do the checks itself. Its seven checks on a real study, including a rerun at double impact and a hand recomputation, take more than 30 model calls. The limit is now 80 (the parser allows up to 120), and the reviewer appends each check's result to results/review/review.md as it goes, so a review cut short still leaves its findings.
