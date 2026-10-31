# tools/complete_stage_tool.py

## Why a gate is a plan card

A gate card is saved as a plan request whose content also names the gate stage under "gate". That reuses everything plan cards already have: the card in the web chat, Telegram buttons, push notifications, the requests list and the Approve / Ask for changes responses. The responder notices the "gate" key and moves the project on, and GateResponse words the Research Analyst's message about stages instead of plans.

## Duplicate cards

If the Research Analyst calls complete_stage again while its gate card is still waiting, the tool refuses and reminds it to end its turn, so the user is not sent the same gate twice.

## Why the Research Analyst does not wait

Like every request, the gate does not block the tool call. The Research Analyst ends its turn and uses nothing until the user's decision arrives as a message, as the plan's "waiting Research Analysts use nothing" requires.

## The tradeable verdict

Finishing Adapt to India without `tradeable` is refused before any gate card is sent, so the user never approves a plan without seeing the verdict. The verdict is appended to the card's text rather than shown as a separate field, so the web page, Telegram and the terminal all show it without changes to how they draw plan cards. It is recorded as soon as complete_stage is called, before the user approves, because asking for changes keeps the project at the gate and the next call records the revised verdict anyway.
