# analystStateWords.ts

`AnalystStateWords` puts an analyst's state into words in one place, so the Analysts page, the analyst menu, the side panel and the chat header say the same thing.

The gateway added two states on 2026-10-18. `sleeping` means the analyst has been idle long enough that its model process was stopped; it wakes on the next message and resumes its session. `waiting` means a turn is ready but every turn slot is taken under the `[analysts] maximum_running` limit. A badge or menu uses the short word, and places with room add the explanation, "sleeping — wakes on your next message" or "waiting for a turn slot", because the bare words could be read as a fault.

`isWorking` is true for `busy` and `waiting`. Both mean a turn has been taken up, so the card is highlighted, the menu dot is orange and the chat offers Stop. Before this file each page tested `state !== 'idle'`, which would have shown a sleeping analyst as busy.
