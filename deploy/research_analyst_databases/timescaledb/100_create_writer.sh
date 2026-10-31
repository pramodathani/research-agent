#!/bin/bash
set -euo pipefail

psql \
    --variable=ON_ERROR_STOP=1 \
    --username="$POSTGRES_USER" \
    --dbname="$POSTGRES_DB" \
    --set=database="$POSTGRES_DB" \
    --set=writer="$RESEARCH_ANALYST_WRITER_USERNAME" \
    --set=password="$RESEARCH_ANALYST_TIMESCALEDB_WRITER_PASSWORD" <<'SQL'
CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE ROLE :"writer" LOGIN PASSWORD :'password' NOSUPERUSER NOCREATEDB NOCREATEROLE;
REVOKE ALL ON DATABASE :"database" FROM PUBLIC;
GRANT CONNECT, CREATE, TEMPORARY ON DATABASE :"database" TO :"writer";
GRANT USAGE, CREATE ON SCHEMA public TO :"writer";
SQL
