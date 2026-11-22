# deploy/website/watch_website.sh

On 22 November 2026 the website container came back after a reboot showing "Up", with Caddy healthy inside it, but attached to no network: `docker inspect` showed `NetworkSettings.Networks` as `{}`, `docker port` listed nothing, and Caddy's certificate renewals failed because it could not resolve names. The site was unreachable from the internet and from this machine for about six hours, until `docker compose up -d --force-recreate website` fixed it. Docker had started at 16:41:52, a fraction of a second after NetworkManager gave `eno1` its DHCP lease for `192.168.1.2`, and logged no error for the container, so a race with the address is the likely cause but was not proven. The two sibling containers, which publish no ports, joined their network normally.

Because the cause is not certain, the fix watches for the symptom rather than reordering boot: the script asks the web server for `http://<address>/` and recreates the container only when nothing answers at all (curl's code `000`). Any HTTP answer, including Caddy's usual 308 redirect to HTTPS, counts as healthy, so a certificate problem never triggers a recreate. It uses plain HTTP on the bound address so the check does not depend on NAT loopback, DNS or a valid certificate.

A container that is not running is left alone, so `docker compose stop website` stays stopped; Docker's own `restart: unless-stopped` policy covers crashes. The address is read from `RESEARCH_AGENT_WEBSITE_ADDRESS` in `.env`, with the same default as `docker-compose.yml`.

The script is run by `deploy/research-agent-website-watchdog.timer`, two minutes after boot and every five minutes after, and logs to `journalctl --user -u research-agent-website-watchdog`.
