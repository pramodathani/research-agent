# ConfirmDialog.tsx

Risky buttons, such as restoring a checkpoint, open this dialog. It always asks for a reason, which goes to the journal, and the confirm button stays disabled until one is given, so a stray click or Enter cannot fire it.

The optional typed confirmation word was removed on 2026-10-18 together with the kill switch, which was its only user.

Since 2026-10-18 the reason box can be left out with `askReason={false}`, for actions whose route takes no reason, such as retiring a Research Analyst. The dialog still needs a deliberate click on its confirm button.
