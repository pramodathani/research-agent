# SessionsPage.tsx

The page shows the three layers of an analyst's memory: the session log (one per day, holding each finished turn's question and answer), the daily summaries written at each rollover, and the notes the analyst writes after its turns. The search box runs the same search as the analyst's `search_sessions` tool, so the user finds what the analyst would find.

Questions are shown with their context line (time and what woke the analyst), because that is exactly what the model saw.
