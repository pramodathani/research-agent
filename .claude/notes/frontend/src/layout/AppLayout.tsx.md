# AppLayout.tsx

The layout polls the desks every 5 seconds and shares the answer through `DesksContext`, so the header, the Desks page and the Chat page all agree on each desk's state without each asking separately. It also refreshes at once when a live event shows a turn starting or ending.

The header shows the desk switcher and whether the live connection is open. The first sidebar section is called Work; it was called Trade, with a Trading page and a DRY RUN or LIVE ORDERS badge in the header, until trading was removed on 2026-10-18.
