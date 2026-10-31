# AppLayout.tsx

The layout polls the Research Analysts every 5 seconds and shares the answer through `ResearchAnalystsContext`, so the header, the Research Analysts page and the Chat page all agree on each Research Analyst's state without each asking separately. It also refreshes at once when a live event shows a turn starting or ending.

The header shows the Research Analyst switcher and whether the live connection is open. The first sidebar section is called Work; it was called Trade, with a Trading page and a DRY RUN or LIVE ORDERS badge in the header, until trading was removed on 2026-10-18.

## New and retired Research Analysts, since 2026-10-18

`research_analyst_created`, `research_analyst_retired` and `research_analyst_sleeping` events refresh the Research Analysts at once, so the menu and every page notice a new, retired or sleeping Research Analyst without waiting for the next poll.

When the chosen Research Analyst is not among the running Research Analysts, for example because it was retired, the layout chooses the first running one. This check runs only when the list of running Research Analysts changes, and reads the chosen Research Analyst from the store at that moment, rather than also running whenever the choice changes. Otherwise, choosing a just-created Research Analyst before the refreshed list had been drawn would bounce the choice straight back to the first Research Analyst, which is what happened in the first test of the New Research Analyst form.
