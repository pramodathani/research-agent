# FilesPage.tsx

The user's files can only be changed by the user, so this page is where that happens without opening an editor on the machine. Since 2026-10-18 the page no longer shows a hint for TradingRules.md, because the risk engine that checked that file before saving was removed with the trading features.

Switching files with unsaved changes asks inline instead of with a browser pop-up, because pop-ups block the page and automated checks.

Proposals are listed with their diff, pending first. Accepting writes the proposed text to the file; rejecting keeps the file. Decided proposals are hidden unless asked for.
