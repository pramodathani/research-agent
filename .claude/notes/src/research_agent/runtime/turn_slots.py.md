# runtime/turn_slots.py

The optional limit on how many Research Analysts run a model turn at once was added on 2026-10-18 for Phase 1. The user chose no limit, so `[research_analysts] maximum_running` is unset by default and every turn starts at once; the limit exists because every Research Analyst shares one Max subscription, and with many Research Analysts working the user may want to cap how many draw on it together.

One `TurnSlots` is made by the Research Analyst builder and shared by every Research Analyst. It wraps an `asyncio.Semaphore`, so waiting turns start in the order they asked. Only model turns take a slot: slash commands, the paused reply and side questions are answered without one, because they cost little or nothing. While a turn waits, its Research Analyst shows the state `waiting`.

The plan had suggested that a message from the user should jump the queue ahead of scheduled work. That was left out while there is no limit by default; a semaphore keeps the order simple and fair.
