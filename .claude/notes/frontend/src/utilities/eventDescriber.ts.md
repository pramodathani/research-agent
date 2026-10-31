# eventDescriber.ts

Every event kind the gateway publishes gets a short title, an optional detail, and a tone. The tone decides the colour and whether the event is routine. Routine events (token use, turn start and end, the first model choice, and sessions resumed after a restart) are hidden on the Activity page unless the user asks for them, because they made up most of the feed in the browser check on 17 October and hid the events that matter.

A model switch away from a model that was in use is a warning, because it means a model failed or hit a limit. The first choice of a model in a turn is routine.

Trigger sources are named in plain words, such as "Message from you" instead of `user_message`.

`steering` and `stopped` events, added in part 2, say whether a mid-turn message reached the running turn and that the user stopped a turn.

The order, fill, risk decision, kill switch, price alert, Research Analyst halt and account status events, and the market watcher as a trigger source, lost their own descriptions on 2026-10-18 when the harness stopped trading. An old journal that still holds one is described by the general fallback, which shows the kind in words and the payload as JSON.

`research_analyst_created` and `research_analyst_retired`, added on 2026-10-18, carry the Research Analyst's project and source, which become the detail. Restoring a Research Analyst also publishes `research_analyst_created`, and the payload cannot tell the two apart, so the title says "created or restored". `research_analyst_sleeping` is quiet, because falling asleep after a quiet spell is routine.
