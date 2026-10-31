# formatter.ts

One place for how numbers, sizes and times are written on the page, so every page writes them alike.

`fileSize`, added on 2026-10-17 for attachments, writes sizes under one megabyte in whole kilobytes (never less than 1 KB) and larger ones in megabytes with one decimal, the same rule as `Attachment._readable_size` in Python, so the size the page shows matches the size in the Research Analyst's note.

The money, price and profit-colour methods were removed on 2026-10-18 with the trading features that used them.
