# doctor/checks/research_analyst_databases_check.py

Added on 2026-10-31. It logs in exactly as the Research Analysts' code does, with the addresses `ResearchAnalystDatabaseAddresses` builds, so a passing check means a sandbox can connect too. It asks rather than writes: TimescaleDB for the timescaledb extension's version and `has_database_privilege(current_user, current_database(), 'CREATE')`, MongoDB for `connectionStatus` and the writer's roles, and ChromaDB for its heartbeat. Writing a test row was left to the one-off sandbox test of 2026-10-31, so that running the doctor never changes the databases.

It uses the synchronous drivers (psycopg2, pymongo and httpx), which the gateway already depends on, because the doctor runs outside the event loop. Each connection has a five-second timeout, so a stopped container fails the check quickly.
