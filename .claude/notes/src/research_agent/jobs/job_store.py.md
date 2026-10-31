# jobs/job_store.py

The job records are JSON, written whole and renamed into place, like the cron store's, because the gateway writes them and the standard library cannot write TOML. They are kept in the Research Analyst folder's `jobs/`, which the sandbox cannot write, so a job's own command cannot change its record. Added on 2026-10-18 for Phase 2.
