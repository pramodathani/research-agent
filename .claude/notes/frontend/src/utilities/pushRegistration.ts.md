# pushRegistration.ts

The Android notification channel's id is `research`, and the gateway's `firebase_sender.py` sends every notification to the channel with that id. Android shows a notification sent to a channel the app never created only in a fallback channel, so the two ids must always change together, in one commit. They were renamed together from trading-agent's `trading` on 2026-10-18, in Phase 1, before research-agent's app was first installed, so no phone holds the old channel.
