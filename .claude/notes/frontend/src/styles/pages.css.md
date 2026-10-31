# pages.css

The styles of the individual pages.

## Attachments, since 2026-10-17

- `.pending-files` holds the chips of files added to the message being written; a failed chip gets the `--color-bad` colour, so a refused file stands out.
- `.attachment-list` holds the pictures and documents inside a sent message. Pictures are limited to 260 by 200 pixels in the bubble and open full size when clicked.
- `.attachment-badge` shows a document's file ending (PDF, DOCX) in the accent colour instead of an icon, matching the page's monospace labels.
- `.chat-input.dragging` draws a dashed accent outline while files are dragged over the message box, so the user can see where to drop them.

## Trading removed, 2026-10-18

The rules for the kill switch panel and the Research Analyst card's profit line were removed. `.alert-line` was renamed `.pairing-line`, because after the price alerts went its only users are the Telegram pairing rows on the Channels page.

## Research Analyst roster, 2026-10-18

`.research-analysts-header` puts the New Research Analyst button at the right of the page title on a wide screen; on a phone the header wraps and the button sits under the description. `.research-analyst-project` cuts a long project to three lines with `line-clamp`, because a project can be several paragraphs and would otherwise make one card much taller than the rest. `.retired-list` draws the retired Research Analysts as rows separated by thin lines, inside a `.panel`.
