# usePolled.ts

Asks for something now and again on a timer while a component is shown, and gives a `refresh` to ask again at once.

Since 2026-10-18 `refresh` returns a promise that settles once the answer has been stored, so a caller can wait for fresh data before acting on it; the Research Analysts page waits for the new Research Analyst to appear in the list before opening its chat. Only the most recently started request may store its answer. Without that, a timed request that started before a Research Analyst was created could finish after the caller's refresh and put the old list back.
