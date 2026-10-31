# chatTurnBuilder.ts

The session log stores only each turn's question and final answer, but the Research Analyst's journal stores every step. The chat is built from the journal plus live events, grouped by trigger id, so every turn of the day shows its tool calls, model switches and subagents, not only the answer.

A turn is "waiting in the queue" from the moment the Research Analyst receives the trigger until its turn starts, because the Research Analyst announces the trigger on arrival and the turn separately.

Model switches, subagent events and messages carry no trigger id. They happen inside a turn, so they are attached to the turn that is running at that moment. Events outside any turn, such as a scheduled job firing while the Research Analyst is idle, are shown on their own line.

## Steering (milestone 18, part 2)

A trigger_received event with `steering_into` belongs inside the running turn, so it becomes a step of that turn rather than a new item. If the running turn ended before taking it, the message is queued as its own turn; when that turn starts, the message is added to the chat as a normal turn at that point.

## Attachments, since 2026-10-17

A turn's `attachments` come from the `trigger_received` event's payload, where the gateway writes them with the trigger, so pictures reappear after a reload or a restart without another request.

`ToolStep.picturePath` comes from the `picture_path` key of a `tool_result` event, set when the tool showed the model a picture saved in the Research Analyst folder.

## New Research Analysts, since 2026-10-18

`research_analyst_created` is shown as a line of its own in the chat, so a new Research Analyst's chat starts with its project and source just above the introduction message the gateway sends it.
