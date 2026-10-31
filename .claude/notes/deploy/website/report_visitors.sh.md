# deploy/website/report_visitors.sh

The loop runs GoAccess every 10 minutes (`REPORT_INTERVAL_SECONDS`) instead of GoAccess's own real-time mode, because real-time mode needs a WebSocket that the gateway would have to proxy, and a report a few minutes old is enough for counting visitors.

- `--persist --restore` keeps the totals in `visitors/database`, and GoAccess remembers how far it read each log file, so a rerun does not count lines twice and the history survives the log being rolled.
- `--ignore-crawlers` leaves search engines and other robots out, because the user asked how many *people* visit. On the first run, 74 of 100 requests were from robots.
- The excluded ranges are the home network, Docker's networks, Tailscale and localhost, so the user's own checks are not counted.
- The report is written to `next.html` and renamed, so the gateway never serves half a file. GoAccess picks its output format from the file's extension, which is why the temporary name ends in `.html`.
- A location database is passed only when it exists, so the first report does not wait for the first download.
