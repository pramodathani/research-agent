# docker-compose.yml

The user asked on 2026-10-17 for web search to run on SearXNG in Docker on this machine. The sibling projects each use their own band of host ports (UBI 1000s, tradingmachine 2000s, instruments_explorer 3000s), so research-agent uses the 4000s, starting with SearXNG on 4001. The port is bound to 127.0.0.1 only, so the search server is not reachable from the network.

The image is pinned to `searxng/searxng:2026.10.2-19ffbcd30`, a release two weeks old on 2026-10-17, so that an upstream change cannot alter search behaviour without a deliberate update. `SEARXNG_SECRET` comes from `RESEARCH_AGENT_SEARXNG_SECRET` in `.env`, which Docker Compose reads for interpolation; the compose file refuses to start without it.

Firecrawl was considered for page fetching and left out for now: on 2026-10-17 plain fetching with trafilatura read three of six Indian finance sites, the other three either needed JavaScript (MSN) or answered HTTP 403 (Moneycontrol, Zee Business). Self-hosted Firecrawl would render JavaScript but has none of the hosted service's anti-bot features, so it would not fix the 403s. On the same sites the browser tools of milestone 7 (headless Chrome with an ordinary identity) read all three, so Firecrawl was not added.

## The Research Analysts' databases (2026-10-31)

On 31 October 2026 the user asked for research-agent's own database containers to store the Research Analysts' data, findings and results, and chose all three of MongoDB, TimescaleDB and ChromaDB. The set-up is ported from data-and-analytics' data analysts' databases (its commits f00d198, 2081679 and 0294cc5), which the user had approved there, rather than designed afresh.

They are `research_analyst_timescaledb`, `research_analyst_mongodb` and `research_analyst_chromadb`, on 5005, 5003 and 5004 of 127.0.0.1, next to SearXNG on 5001, so all of research-agent's containers sit in the 5000 band, as trading-agent's sit in 4000 and data-and-analytics' in 3000. They have their own network, `research_agent_research_analysts_network`, and their own named volumes. The images are pinned to the same versions data-and-analytics uses, TimescaleDB is mounted at `/var/lib/postgresql` because PostgreSQL 18 images keep their data below it, and MongoDB's cache is capped at 2 GB because this is the fourth MongoDB on the machine.

The names say "Research Analyst" rather than "Research Analyst" because the user renamed the agents to Research Analysts on the same day. The administrator and writer passwords come from four `RESEARCH_ANALYST_*_PASSWORD` variables in `.env`, and Compose refuses to start the containers without them. The writer is created by the scripts in `deploy/research_analyst_databases/` only when a volume is first initialised. The names `research_analyst_writer` and `research_analysts` are written here as well as in `[research_analyst_databases]`, because Compose cannot read the TOML file; the two must agree.
