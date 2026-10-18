# pushRegistration.ts

The Android notification channel's id stays `trading`, although its visible name is now "Analysts", because the gateway's `firebase_sender.py` sends every notification to the channel with that id. Android shows a notification sent to a channel the app never created only in a fallback channel, so the two ids must change together, in one commit, if the id is ever renamed.
