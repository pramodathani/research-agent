# deploy/website/Caddyfile

- `admin off` closes Caddy's admin API on port 2019. Nothing here reloads the configuration live; a change takes effect with `docker compose restart website`.
- `{$WEBSITE_DOMAIN}` comes from the compose file's environment, so the domain is written once, in `.env` or the compose default.
- Pages, data and scripts get `Cache-Control: no-cache`, so a republished study shows on the next reload. GitHub Pages cached for 10 minutes, which once made a stale dark stylesheet look like a bug.
- No Content-Security-Policy is set, because companion pages load ECharts from jsDelivr and fonts from Google, and a policy would have to list them for every study.
- The log is JSON, which GoAccess reads with `--log-format=CADDY`. Caddy leaves Cookie and Authorization headers out of its logs by default. Rolling at 100 MiB and keeping 20 files for a year bounds the log to about 2 GB.
- `www.` redirects to the bare domain, so each page has one address.
