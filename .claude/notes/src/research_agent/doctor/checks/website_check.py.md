# doctor/checks/website_check.py

The check connects to `[website] local_address` and sends the domain as the TLS server name (httpx's `sni_hostname` extension), because the public address led to the router from inside the home network until NAT loopback was switched on, and connecting directly keeps the check independent of that router setting. The certificate is still checked against the domain. A visitor report older than 30 minutes is a warning, since GoAccess rewrites it every 10.
