# gateway/routes/visitor_report_routes.py

`Referrer-Policy: no-referrer` stops the keyed address leaking to another site if the report links out. The report is served only through the gateway, which is reachable only from this machine and over Tailscale, and never by the public web server.
