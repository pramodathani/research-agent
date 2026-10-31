# web-page.md

## Creating and retiring Research Analysts, 2026-10-18

The section describes `frontend/src/pages/ResearchAnalystsPage.tsx` as built in Phase 1: the New Research Analyst form's four fields, the Retire confirmation (hidden while only one Research Analyst runs, because the registry refuses to retire the last one), Retired Research Analysts with Restore, and the refresh on `research_analyst_created`, `research_analyst_retired` and `research_analyst_sleeping` events. The state wording quoted in the header paragraph comes from `research_analystStateWords.ts`.
