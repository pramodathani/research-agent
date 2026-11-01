# deploy/website/report_visitors.sh

The loop runs GoAccess every 10 minutes (`REPORT_INTERVAL_SECONDS`) instead of GoAccess's own real-time mode, because real-time mode needs a WebSocket that the gateway would have to proxy, and a report a few minutes old is enough for counting visitors.

- `--persist --restore` keeps the totals in `visitors/database`, and GoAccess remembers how far it read each log file, so a rerun does not count lines twice and the history survives the log being rolled.
- `--ignore-crawlers` leaves search engines and other robots out, because the user asked how many *people* visit. On the first run, 74 of 100 requests were from robots.
- The excluded ranges are the home network, Docker's networks, Tailscale and localhost, so the user's own checks are not counted.
- The report is written to `next.html` and renamed, so the gateway never serves half a file. GoAccess picks its output format from the file's extension, which is why the temporary name ends in `.html`.
- A location database is passed only when it exists, so the first report does not wait for the first download.
- `--html-prefs` starts the report in GoAccess's light `bright` theme with seven rows per table, because its default `darkGray` theme would fight the Material stylesheet.
- After GoAccess writes a report, `finish_report.awk` adds the stylesheet and the row of page chips, and only then is the report renamed into place. If the stylesheet is missing, the report is published without it. See `finish_report.awk.md` and `visitor_report.css.md`.

## Reports for single pages

Each round also builds one report per page: `home` for the home page, and one for each study folder under `papers/`, read from the website folder mounted read-only at `/website`. The reports go to `report/pages/<page>.html`, and the gateway serves them at `/visitors/<key>/<page>/`.

- The page reports are built from every log file the web server keeps, including rolled ones, which Caddy gzips by default and the script reads with `zcat`, so they cover the full history Caddy keeps (up to a year, by `roll_keep_for`). They do not use `--persist`, because a GoAccess database per page would also have to remember which lines it had already read. The site report keeps its own persisted database as before, so after a year the site report may count more history than the page reports.
- The home page's lines are requests for `/`, `/index.html` and either with a query string. A study's lines are every request under `/papers/<study>/`, so its hits include the study page's own images and scripts; the visitor count is unaffected, because GoAccess counts a visitor as one address with one browser on one day.
- Study folder names are checked against the same plain-name rule as the gateway's (`[a-z0-9]` words joined by single hyphens), and a folder called `home` is skipped, so a strange folder can neither break the script nor shadow the home page's report.
- A page with no lines gets no report, and a report whose page has gone is deleted, so the chips never link to a missing report.
- Each chip shows the study's title up to its first colon, with the full title as a tooltip; the title comes from the study's `<title>`, with `<`, `>` and quotes removed so it is safe inside the chip's HTML.
- Every function declares its variables `local`. Without that, shell variables are shared across functions, and the loop that writes the chips once left `page` set to the last study, so every page got that study's report.
- The chips are a `<div role='navigation'>`, not a `<nav>`, because GoAccess's stylesheet turns every `<nav>` into its fixed side panel.
