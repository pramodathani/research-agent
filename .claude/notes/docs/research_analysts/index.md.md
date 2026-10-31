# research_analysts/index.md

## Phase 1, 2026-10-18

The page gained "Creating a Research Analyst", "Retiring and restoring a Research Analyst" and "What a Research Analyst is doing". The creation steps follow `ResearchAnalystRegistry.create`: the store writes the folder, record and Persona.md, the Research Analyst starts, `research_analyst_created` is published, and the `INTRODUCTION` trigger asks it to restate the project and wait for go. Restoring also publishes `research_analyst_created`, not a separate event.

The states table follows `ResearchAnalystState` in `runtime/research_analyst_runtime.py` and the wording of `frontend/src/utilities/research_analystStateWords.ts`. The page does not claim that a message steers a waiting Research Analyst, because the frontend treats waiting as working but the runtime's steering was not checked for that state; it only says heartbeats are skipped while waiting, which `cron_scheduler.py` does. The `research-analysts list` output shown is real, from 18 October 2026.

## Phase 2, 2026-10-18

The page links the fifth step of a study to the workbench page, says Phase 2 gave each Research Analyst a workbench, and adds `jobs/` to the Research Analyst folder's tree. The scratch line no longer says it is the one folder the sandbox may write, and a sentence after the tree points to the project folder in `workspace/projects/<research_analyst>/`.
