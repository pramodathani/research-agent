# research_analystsContext.ts

The running Research Analysts' state, polled once by the layout and shared with every page so they agree.

`refresh` returns a promise since 2026-10-18, matching `usePolled`, so a page can wait for the list to include a Research Analyst it just created or restored.
