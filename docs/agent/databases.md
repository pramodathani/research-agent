# The Research Analysts' databases

The Research Analysts have three databases of their own, where their code keeps each study's data, findings and results: TimescaleDB for numbers over time, MongoDB for documents, and ChromaDB for text searchable by meaning. They run as containers from this project's `docker-compose.yml`, apart from UBI, whose databases stay read-only. Each study's git repository remains the source of truth, and its code can rebuild what it stored; the databases are where the results are kept together, so studies can be compared and earlier findings found.

The diagram below shows how the Research Analysts' code reaches them. The gateway reads the writer's passwords from `.env`, which every sandbox hides, and starts each sandbox with three addresses that already hold the login.

<figure class="diagram">
--8<-- "docs/assets/diagrams/research-analyst-databases.svg"
<figcaption>The blue dot from .env is the passwords becoming addresses when a sandbox starts; the orange dots are the project's code writing to each database, and the blue dot coming back from TimescaleDB is a query's rows.</figcaption>
</figure>

## The three databases

The table below lists each database, where it listens and what it is for.

| Database | Address on this computer | Use it for |
|---|---|---|
| TimescaleDB 2.30 on PostgreSQL 18 | `127.0.0.1:5005`, database `research_analysts` | Numbers over time, as hypertables: cleaned prices and returns, monthly strategy returns and results tables |
| MongoDB 8.0 | `127.0.0.1:5003`, database `research_analysts` | Documents: findings, each study's specification and parameters, reviewer verdicts and raw downloads |
| ChromaDB 1.5 | `127.0.0.1:5004` | Text searchable by meaning: findings, and passages of the papers the Research Analysts have read |

Each listens only on this computer. Their data lives in the Docker volumes `research_agent_research_analyst_timescaledb`, `research_agent_research_analyst_mongodb` and `research_agent_research_analyst_chromadb`.

## The shared results and findings

Three places are shared by every study, in fixed shapes that the `research-analyst-databases` skill gives, so that results and findings from different papers can be compared. The table below lists them.

| Place | Database | What it holds |
|---|---|---|
| `results.strategy_returns` | TimescaleDB | One row per strategy per month for every study: the return before and after costs and the benchmark's return |
| `findings` | MongoDB | One document per finding: the project, paper, stage, kind (a result, a difference from the paper, a data problem, a decision or a caveat), title, text and evidence files |
| `findings` | ChromaDB | The same findings' text, with the MongoDB document's id, so a Research Analyst starting a new study can search earlier findings by meaning |

A Research Analyst writes its strategy returns when the Results stage is done and again at each monthly upkeep, and writes a finding whenever its stage summary would mention one. Anything else a study stores goes into its own schema in TimescaleDB, named after its project folder, and its own collections, whose names start with that name and two underscores.

For example, this query compares every study's strategies by their average monthly return after costs:

```sql
SELECT project, strategy, universe,
       avg(return_after_costs) AS average_monthly_return,
       count(*) AS months
FROM results.strategy_returns
GROUP BY project, strategy, universe
ORDER BY average_monthly_return DESC;
```

## The writer login

The Research Analysts' code logs in as `research_analyst_writer`, which may do only what a project needs. The table below lists what it can and cannot do.

| Database | The writer can | The writer cannot |
|---|---|---|
| TimescaleDB | Connect to `research_analysts`, create schemas, tables, hypertables and indexes, and read and write them | Create roles or databases, install untrusted extensions such as `file_fdw` or `dblink`, or make itself an administrator; PostgreSQL lets it install the extensions marked trusted, such as `pgcrypto`, which are safe by design |
| MongoDB | Read, write and index any collection in `research_analysts` (`readWrite` and `dbAdmin` there) | Touch any other database, or create users |
| ChromaDB | Everything; ChromaDB has no logins | Nothing is refused, so it relies on listening only on this computer |

Every Research Analyst shares the one login, so the databases themselves do not keep projects apart. The `research-analyst-databases` skill asks each project to write only to the shared places above and to its own schema and collections.

The administrator accounts, `research_analysts_admin` in TimescaleDB and in MongoDB, are used only by Docker when it creates the databases. Their passwords are in `.env` too and never reach a sandbox.

## How the addresses reach the code

Every sandbox, including the sandbox of a long job, starts with three environment variables:

| Variable | Example |
|---|---|
| `RESEARCH_ANALYST_TIMESCALEDB_URL` | `postgresql://research_analyst_writer:…@127.0.0.1:5005/research_analysts` |
| `RESEARCH_ANALYST_MONGODB_URL` | `mongodb://research_analyst_writer:…@127.0.0.1:5003/research_analysts?authSource=research_analysts` |
| `RESEARCH_ANALYST_CHROMADB_URL` | `http://127.0.0.1:5004` |

The gateway builds them from `[research_analyst_databases]` in `research_agent.toml` and from `RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD` and `RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD` in `.env`. If either password is missing, or the section is switched off, no sandbox gets any of the three, and the `research-analyst-databases` skill is hidden, because it requires them. The journal masks every value in `.env` whose name contains PASSWORD, so a password that a Research Analyst prints by mistake, even inside an address, is not written to the journal.

## Setting them up

The containers start with the rest of the project's containers:

```bash
docker compose up -d --wait
bin/research-agent doctor
```

The doctor's "Research Analysts' databases" check logs in to each one as the writer, as the Research Analysts' code will, and reports TimescaleDB's version and the writer's right to create schemas, and MongoDB's version and the writer's roles.

On a new machine, add the four passwords to `.env` before the first `docker compose up`, because the writer is created only when a database's volume is empty: `RESEARCH_ANALYST_TIMESCALEDB_ADMIN_PASSWORD`, `RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD`, `RESEARCH_ANALYST_MONGODB_ADMIN_PASSWORD` and `RESEARCH_ANALYST_MONGODB_WRITER_PASSWORD`. The scripts that create it are `deploy/research_analyst_databases/timescaledb/100_create_writer.sh` and `deploy/research_analyst_databases/mongodb/create_writer.js`. Changing a password later means changing it inside the database as well as in `.env`.
