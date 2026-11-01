# gateway/routes/visitor_report_routes.py

`Referrer-Policy: no-referrer` stops the keyed address leaking to another site if the report links out. The report is served only through the gateway, which is reachable only from this machine and over Tailscale, and never by the public web server.

The page route `/visitors/{key}/{page}/` ends in a slash, like the site report, so the reports' relative links work: the page chips link to `../` for all pages and to `../<page>/` for another page. A bad key is checked before the page name, and every refusal is the same 404, so nobody without the key can learn which pages have reports.
