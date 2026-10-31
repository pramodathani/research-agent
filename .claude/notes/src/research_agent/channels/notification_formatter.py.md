# notification_formatter.py

Telegram pushes model switches, cron results, Research Analyst reports, the Research Analysts' send_message messages, failed turns and end-of-day summaries. The user narrows the list in `[telegram] notifications`.

Every message starts with the Research Analyst's name, because one chat hears from all Research Analysts.

## Research Analyst reports

When a Research Analyst wakes on its own (a scheduled check, a heartbeat, a webhook) and says something, that answer is pushed; nobody would otherwise see it until they opened the web page. Three kinds of answer are not pushed:

- answers to the user's own messages, which go only to the chat that asked;
- silent heartbeats (NOTHING_TO_DO);
- commands run by jobs, such as the daily /rollover, whose "Rolled over" line is noise; the day's summary is pushed separately as a daily summary.

## Pictures

A message with `attachments` begins "Picture from <research_analyst>:" instead of "Message from", and the text is stripped so a picture with no caption does not end in a blank line. "URGENT from" still wins.

## History

The original plan listed fills, rejections, model switches, cron results and end-of-day summaries, and price alerts, halts, messages and failed turns were added later because each was something a trader wanted on the phone. Milestone 19 added the symbol, side and quantity to the market watcher's fill event, so a fill read like "intraday: COMPLETE buy 10 INFY, 10 filled at 1501.2".

On 2026-10-18, when trading-agent was turned into research-agent, the fill, rejection, price alert, Research Analyst halt and kill switch notifications were removed, together with the market watcher as a source of Research Analyst reports. An event with no Research Analyst is now labelled "gateway" instead of "account".

Since 2026-10-18 (Phase 2) a Research Analyst's answer to a `job` trigger, the message saying one of its jobs ended, is pushed as a Research Analyst report, like answers to scheduled jobs.
