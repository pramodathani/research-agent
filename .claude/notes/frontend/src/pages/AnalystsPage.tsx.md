# AnalystsPage.tsx

The home page. Each card shows an analyst's state, its models in the order they will be tried, its session, and the last thing it did since the page opened. Routine events such as token use and the end of a turn are skipped when choosing that last thing, because they would hide what the analyst actually did.

Pause and resume take effect at once. The analysts' state is refreshed by the layout every 5 seconds and at once when a turn starts or ends.

Until 2026-10-18 the page also showed the account's balance and each analyst's profit, halts and a Flatten button; they went when the harness stopped trading.
