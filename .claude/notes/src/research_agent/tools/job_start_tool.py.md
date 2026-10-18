# tools/job_start_tool.py

One of the four job tools added on 2026-10-18 for Phase 2; see `jobs/job_runner.py` for why jobs run under systemd. The tool descriptions steer the model: `job_start` says it will get a message when the job ends and should not poll, and `bash_run` remains the tool for anything that finishes in a couple of minutes.
