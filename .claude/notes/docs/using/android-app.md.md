# android-app.md

## Firebase and the notification channel, 2026-10-18

Step 2 now adds research-agent as a second Android app to the Firebase project trading-agent already uses, which is what the user chose, instead of creating a new project. A service-account key is project-wide, so trading-agent's key would work, but the page suggests a separate key so one can be revoked without the other.

The notification channel id was renamed from `trading` to `research` in `frontend/src/utilities/pushRegistration.ts` and `devices/firebase_sender.py` on 2026-10-18, so the page no longer describes it as a leftover to be renamed.

## Long jobs, 2026-10-18

The `research_analyst_reports` row now mentions a long job ending, for the same reason as in the Telegram guide: the `job` trigger source is a report source in `channels/notification_formatter.py`.

## Notifications switched on, noted 2026-10-18

The opening note said notifications were off until research-agent was registered in Firebase. Commit 1a11fdf switched `[push] enabled` on after that registration, so the note now says they are on.
