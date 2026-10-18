# AppLayout.tsx

The layout polls the analysts every 5 seconds and shares the answer through `AnalystsContext`, so the header, the Analysts page and the Chat page all agree on each analyst's state without each asking separately. It also refreshes at once when a live event shows a turn starting or ending.

The header shows the analyst switcher and whether the live connection is open. The first sidebar section is called Work; it was called Trade, with a Trading page and a DRY RUN or LIVE ORDERS badge in the header, until trading was removed on 2026-10-18.

## New and retired analysts, since 2026-10-18

`analyst_created`, `analyst_retired` and `analyst_sleeping` events refresh the analysts at once, so the menu and every page notice a new, retired or sleeping analyst without waiting for the next poll.

When the chosen analyst is not among the running analysts, for example because it was retired, the layout chooses the first running one. This check runs only when the list of running analysts changes, and reads the chosen analyst from the store at that moment, rather than also running whenever the choice changes. Otherwise, choosing a just-created analyst before the refreshed list had been drawn would bounce the choice straight back to the first analyst, which is what happened in the first test of the New analyst form.
