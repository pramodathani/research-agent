# tools/complete_stage_tool.py

## Why a gate is a plan card

A gate card is saved as a plan request whose content also names the gate stage under "gate". That reuses everything plan cards already have: the card in the web chat, Telegram buttons, push notifications, the requests list and the Approve / Ask for changes responses. The responder notices the "gate" key and moves the project on, and GateResponse words the analyst's message about stages instead of plans.

## Duplicate cards

If the analyst calls complete_stage again while its gate card is still waiting, the tool refuses and reminds it to end its turn, so the user is not sent the same gate twice.

## Why the analyst does not wait

Like every request, the gate does not block the tool call. The analyst ends its turn and uses nothing until the user's decision arrives as a message, as the plan's "waiting analysts use nothing" requires.
