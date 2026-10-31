---
name: research-analyst-databases
description: How to store a study's data, findings and results in the Research Analysts' own TimescaleDB, MongoDB and ChromaDB, which one to use for what, the shared tables every study writes to, and how to connect from Python. Use it at the Data, Build and test, Results and Upkeep stages.
requires:
  environment: [RESEARCH_ANALYST_TIMESCALEDB_URL, RESEARCH_ANALYST_MONGODB_URL, RESEARCH_ANALYST_CHROMADB_URL]
---

# The Research Analysts' databases

Three databases belong to the Research Analysts and nobody else. Your code may create tables, collections and indexes in them and write whatever a study needs. UBI's databases stay read-only; reach UBI only through `export_instruments` and `export_prices`.

Every sandbox, including the sandbox of a long job, has the three addresses in its environment. Each address already holds the login, so pass it to the client library as it is.

| Variable | Database | Use it for |
|---|---|---|
| `RESEARCH_ANALYST_TIMESCALEDB_URL` | TimescaleDB 2.30 on PostgreSQL 18, database `research_analysts` | Numbers over time: cleaned prices and returns, monthly strategy returns, results tables |
| `RESEARCH_ANALYST_MONGODB_URL` | MongoDB 8.0, database `research_analysts` | Documents: findings, a study's specification and parameters, reviewer verdicts, raw downloads kept as they came |
| `RESEARCH_ANALYST_CHROMADB_URL` | ChromaDB 1.5 | Text searchable by meaning: findings, and passages of the papers you have read |

## The shared places every study writes to

Three places are shared by every study, so the user and other Research Analysts can compare studies and find earlier work. Write to them in exactly the shapes below.

1. **`results.strategy_returns` in TimescaleDB** holds every strategy's monthly returns. Write one row per strategy per month when the Results stage is done, and again at each monthly upkeep.
2. **`findings` in MongoDB** holds one document per finding: a result, a difference from the paper, a data problem or a decision worth remembering. Write one whenever your stage summary would mention it, and at the latest when you call `complete_stage`.
3. **`findings` in ChromaDB** holds the same findings' text, with the MongoDB document's `_id` as its id, so a later study can search them by meaning.

Before starting a new study, search `findings` in ChromaDB for the paper's topic, to learn what earlier studies found.

## Your study's own places

Everything else a study stores goes into places only it writes to. In TimescaleDB that is one schema named after your project folder with hyphens turned into underscores, such as `jt_pilot`. In MongoDB and ChromaDB it is the collections whose names start with that name and two underscores, such as `jt_pilot__downloads`. Reading other studies' data is fine.

## Rules

1. Write only to your study's own places and to the three shared places.
2. Never print an address, write it to a file or commit it, because it holds the password. Read it from the environment each time.
3. Make every write safe to run twice. Use `INSERT ... ON CONFLICT DO UPDATE` in TimescaleDB, `update_one(..., upsert=True)` in MongoDB and `upsert` in ChromaDB, so a monthly upkeep can run the same code again.
4. The study's code must be able to rebuild everything it stores from the original source. The database is where data, findings and results are kept and shared, not the only record of how they were made; the study's repository stays the source of truth.
5. List the schema, tables and collections the study owns in its README, with what each holds and where it comes from.

## Connecting from Python

Install the drivers into the study's own environment, for example `.venv/bin/pip install "psycopg[binary]" pymongo chromadb`, and add them to the study's dependencies.

```python
import datetime
import os
from urllib import parse

import chromadb
import psycopg
import pymongo

with psycopg.connect(
    os.environ['RESEARCH_ANALYST_TIMESCALEDB_URL']
) as connection:
    connection.execute('CREATE SCHEMA IF NOT EXISTS results')
    connection.execute(
        'CREATE TABLE IF NOT EXISTS results.strategy_returns ('
        'month date NOT NULL, '
        'project text NOT NULL, '
        'strategy text NOT NULL, '
        'universe text NOT NULL, '
        'return_before_costs double precision, '
        'return_after_costs double precision, '
        'benchmark_return double precision, '
        'updated_at timestamptz NOT NULL DEFAULT now(), '
        'PRIMARY KEY (project, strategy, universe, month))'
    )
    connection.execute(
        "SELECT create_hypertable('results.strategy_returns', "
        "by_range('month'), if_not_exists => TRUE)"
    )
    connection.execute(
        'INSERT INTO results.strategy_returns '
        '(month, project, strategy, universe, return_before_costs, return_after_costs, benchmark_return) '
        'VALUES (%s, %s, %s, %s, %s, %s, %s) '
        'ON CONFLICT (project, strategy, universe, month) DO UPDATE SET '
        'return_before_costs = EXCLUDED.return_before_costs, '
        'return_after_costs = EXCLUDED.return_after_costs, '
        'benchmark_return = EXCLUDED.benchmark_return, '
        'updated_at = now()',
        (
            datetime.date(2026, 9, 1),
            'jt-pilot',
            'J6-K6-long-short',
            'top500',
            0.0149,
            0.0119,
            0.0071,
        ),
    )

client = pymongo.MongoClient(os.environ['RESEARCH_ANALYST_MONGODB_URL'])
findings = client['research_analysts']['findings']
finding_id = 'jt-pilot:no-january-loss'
finding = {
    'project': 'jt-pilot',
    'paper': 'Jegadeesh and Titman (1993), Returns to Buying Winners and Selling Losers',
    'stage': 'results',
    'kind': 'difference from the paper',
    'title': 'Momentum has no January loss on NSE',
    'text': 'The paper finds momentum loses about 7% each January in the US. On NSE shares from 2007 to 2026 January is not negative; March, July and October are strongest.',
    'evidence': [
        'results/table_seven.csv',
    ],
    'recorded_at': datetime.datetime.now(datetime.UTC),
}
findings.update_one({'_id': finding_id}, {'$set': finding}, upsert=True)

address = parse.urlparse(os.environ['RESEARCH_ANALYST_CHROMADB_URL'])
chroma = chromadb.HttpClient(host=address.hostname, port=address.port)
searchable = chroma.get_or_create_collection('findings')
searchable.upsert(
    ids=[finding_id],
    documents=[finding['title'] + '. ' + finding['text']],
    metadatas=[
        {'project': 'jt-pilot', 'stage': 'results', 'kind': finding['kind']}
    ],
)
earlier = searchable.query(
    query_texts=['seasonality of momentum returns'], n_results=5
)
```

The `_id` of a finding is the project's name, a colon and a short slug of its title, so writing the same finding again replaces it rather than adding a copy. The `kind` is one of `result`, `difference from the paper`, `data problem`, `decision` or `caveat`.

A hypertable's primary key must include its time column, as the example's does. Months are stored as the first day of the month.

With pandas, `DataFrame.to_sql` needs a SQLAlchemy engine. Build it from the same address with the driver named, `sqlalchemy.create_engine(os.environ['RESEARCH_ANALYST_TIMESCALEDB_URL'].replace('postgresql://', 'postgresql+psycopg://', 1))`, and write to a staging table in your own schema before an upsert, because `to_sql` cannot update existing rows.

## What the login cannot do

The login cannot create roles or databases, cannot install untrusted extensions such as `file_fdw` or `dblink`, cannot become an administrator, and cannot write to any MongoDB database other than `research_analysts`. If a study seems to need one of these, ask the user rather than looking for a way around it.
