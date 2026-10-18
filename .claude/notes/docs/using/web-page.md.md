# web-page.md

## Creating and retiring analysts, 2026-10-18

The section describes `frontend/src/pages/AnalystsPage.tsx` as built in Phase 1: the New analyst form's four fields, the Retire confirmation (hidden while only one analyst runs, because the registry refuses to retire the last one), Retired analysts with Restore, and the refresh on `analyst_created`, `analyst_retired` and `analyst_sleeping` events. The state wording quoted in the header paragraph comes from `analystStateWords.ts`.
