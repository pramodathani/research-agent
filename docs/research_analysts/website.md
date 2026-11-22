# Your website

Every finished study gets a companion page that reads like a research paper and lets a reader explore every variant of the study. Those pages used to be published on GitHub Pages. They are now served from this machine at [https://tradingmachine.co.in](https://tradingmachine.co.in), for two reasons: the address is your own, and you can see how many people visit and where they come from, which GitHub Pages never showed.

The pages look exactly as before, because their design lives in the `companion-site` skill, which did not change. Only the last step changed: instead of turning on GitHub Pages, the Research Analyst calls `publish_site`.

| Address | What is there |
|---|---|
| `https://tradingmachine.co.in/` | The home page, listing every published study as a card, newest first, in Google's Material Design 3 style with Google's own product colours, light and dark modes, and links to your GitHub, LinkedIn, ORCID and SSRN profiles |
| `https://tradingmachine.co.in/papers/<study>/` | One study's companion page; `<study>` is its repository's name without `Research-Paper-`, in lower case |
| `https://www.tradingmachine.co.in/...` | Redirects to the same address without `www.` |

## How it works

The diagram below shows the two paths through the website. Along the top, a visitor's request passes the home router to the web server, which answers from the published website folder. Down the side, each request becomes a line in the access log, which turns into a private visitor report for you.

<figure class="diagram">
--8<-- "docs/assets/diagrams/website.svg"
<figcaption>The orange dots are visits, log lines, location lookups and a study being published. The blue dots are pages going back to visitors, and the visitor report coming to you.</figcaption>
</figure>

Three containers in `docker-compose.yml` run the website. They run as your own user, so every file they write belongs to you, and they restart with Docker.

| Service | Image | What it does |
|---|---|---|
| `website` | `caddy:2.8.4-alpine` | Serves `workspace/website/public` over HTTPS, gets and renews free Let's Encrypt certificates by itself, and logs every request |
| `website_visitors` | `allinurl/goaccess:1.9.3` | Every 10 minutes, reads the new lines of the log and rewrites the visitor report |
| `website_locations` | `curlimages/curl:8.10.1` | Once a month, downloads the free DB-IP Lite databases that turn an address into a town, a country and a network |

The web server listens on `192.168.1.2`, this machine's address on the home network, and not on every address, because Tailscale already holds port 443 on its own address. The router forwards ports 80 and 443 from the internet to `192.168.1.2`.

## Publishing a study

Publishing waits for the Publish gate, like making the repository public. `publish_site` is one of the tools you approve every time, with no "Always allow". Before its card appears, and again just before it runs, it checks the points below.

1. The project has passed its Publish gate.
2. The site folder is inside the project and has an `index.html` with a `<title>`.
3. The study's repository exists and is public, because the page links to its code.
4. No file is a link, no file has a name that usually holds credentials, such as `.env`, and no text file contains a secret. The [secret scan](publishing.md#the-secret-scan) is the same one that guards pushes.
5. The site is under 100 MB and 5,000 files.

The card says how many files will be published, to which address, and whether they replace an earlier version. Once approved, the site is copied beside the old version, checked again, and swapped in with a rename, so a reader never sees half a page. The home page is rebuilt, and the repository's homepage on GitHub is set to the page's address. At each monthly upkeep the Research Analyst publishes again, which replaces the page at the same address.

The Projects page shows a **Published page** button on each published project, and a **Your website** panel with the website's address.

## Visitors

The **Visitors** button in the Your website panel opens the visitor report. Like a site preview, its address carries a key made from the gateway's access token, so only someone with the link can open it, and it is reached over Tailscale. The table below lists what it shows.

| Panel | What it tells you |
|---|---|
| Unique visitors per day | People, counted as one address with one browser on one day |
| Requested files | Which papers and pages were read most |
| Visitor hostnames and IPs | Each visitor's address, with its town, country and network |
| Geo location | Visitors by continent and country |
| ASN | The networks visitors came from, such as a university, a brokerage or a mobile carrier |
| Referring sites | Where visitors followed a link from, such as a search engine or a forum |
| Operating systems and browsers | What visitors read the pages on |
| Not found URLs | Addresses that do not exist, which are mostly bots probing for weaknesses |

A visit does not reveal a person's name. The network name is usually the best clue to who a visitor is: a reader at a university or an asset manager shows that organisation's network, while a reader at home shows their internet provider.

Search engines and other robots are left out of the counts, and so are visits from the home network and Tailscale, so your own checks do not count. The report keeps its history in its own database, so the numbers survive restarts and the log being rolled over.

The report is styled in Google's Material Design 3 style, like the home page, and follows your device's light or dark setting. GoAccess builds the page, and `deploy/website/visitor_report.css` is copied into it each time it is rebuilt. After changing that file, run `docker compose restart website_visitors` so the next report uses it.

### Visitors to one page

A row of chips under the report's title switches between the whole website and a single page: **Home page**, and one chip per published study, labelled with the study's title up to its colon. A page's report has the same panels as the whole website's, counted only from that page's visits, so it shows which countries, networks and referring sites a study's readers come from. Each page report lives at `/visitors/<key>/<page>/`, behind the same key as the main report.

| Page | What its report counts |
|---|---|
| Home page | Requests for the home page itself, `/` |
| A study | Every request under `/papers/<study>/`, including the page's own images and scripts |

A new study gets its own chip at the next report after it is published, within about 10 minutes, and a study that is taken down loses its chip. The page reports count every log file the web server keeps, which is up to a year of visits; the main report keeps its history in its own database.

The log and the report name visitors' addresses, which are personal data. They stay on this machine, in `~/.local/state/research-agent/website`, hidden from every Research Analyst's sandbox along with the certificates' private keys. The home page tells visitors that the site keeps a standard server log for counting visits.

## Running it

The commands below start, check and stop the website. They are run from the research-agent folder.

```bash
docker compose up -d website website_visitors website_locations
docker compose logs --tail 20 website
research-agent doctor
docker compose stop website website_visitors website_locations
```

`research-agent doctor` has a **Website** check, which fetches the home page with a full certificate check and looks at the visitor report's age.

### The watchdog

On 22 November 2026 the web server came back after a reboot looking healthy, but its container had no network, so the website was unreachable for about six hours. A watchdog now guards against this. Two minutes after boot, and every five minutes after that, a systemd user timer runs `deploy/website/watch_website.sh`. If the website container is running but nothing answers on `http://192.168.1.2/`, the script recreates the container. A container you stopped on purpose is left alone.

```bash
systemctl --user list-timers research-agent-website-watchdog.timer
journalctl --user -u research-agent-website-watchdog
```

On a new machine it is installed like the main service:

```bash
systemctl --user link $PWD/deploy/research-agent-website-watchdog.service $PWD/deploy/research-agent-website-watchdog.timer
systemctl --user enable --now research-agent-website-watchdog.timer
```

!!! note "Opening the website from home"

    Home devices reach the website by its name because the router's **NAT loopback** is on: a request from inside the home to the public address is turned around to this machine. Without it, `tradingmachine.co.in` led to the router's own login page from inside the home, while visitors on the internet were not affected. It was switched on on 31 October 2026, under Network Setting → NAT → General → "Enable NAT loopback". If it is ever switched off again, a line `192.168.1.2 tradingmachine.co.in www.tradingmachine.co.in` in `/etc/hosts` has the same effect for one computer.

### What the router needs

Three router settings keep the website reachable. On 31 October 2026, when the website was set up, the port forwarding was shown to work, because Let's Encrypt and four outside test servers reached the website; the other two settings were not checked.

| Setting | Value |
|---|---|
| A reserved address for this machine | `192.168.1.2`, so it does not change when the router restarts |
| Port forwarding | TCP ports 80 and 443 to `192.168.1.2` |
| NAT loopback | On, so home devices reach the website by name (Network Setting → NAT → General) |
| Remote administration | Off, or on another port, so the internet sees the website and not the router's login page |

### The firewall

The router puts this machine in its DMZ, so every port would reach it from the internet. `deploy/firewall/block_outside_access.sh` closes all of them except the website. It is run once with `sudo` and lasts across restarts. Afterwards the machine can be reached as the table below shows.

| From | What it can reach |
|---|---|
| The internet | The website only, on ports 80 and 443 |
| The home network, 192.168.1.0/24 | Everything, as before |
| Your Tailscale devices | Everything, as before |

ufw alone cannot block the databases, because Docker's own rules for published container ports come before ufw's. The script therefore also adds rules to Docker's `DOCKER-USER` chain, through `/etc/ufw/after.rules`. It saves the old rules in `/etc/ufw/backup-<time>/` first.

If the static IP or the domain changes, change `[website]` in `research_agent.toml` and `RESEARCH_AGENT_WEBSITE_DOMAIN` or `RESEARCH_AGENT_WEBSITE_ADDRESS` in `.env`, as [Configuration](../get-started/configuration.md#website) describes, and run `docker compose up -d website`.
