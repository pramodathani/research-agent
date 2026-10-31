# agent/workbench.md

## Phase 2, 2026-10-18

The page was written when Phase 2, the workbench, was finished. It covers the four Phase 2 commits (50de505, d63e0a3, 27d0726, 7e83baf) in five parts: the project folder, the git author, long jobs, code search, and pictures of local pages. Every number on it was read from the code rather than from the commit messages: the 10-second watcher interval and the 30 reported lines (`jobs/job_watcher.py`), `RuntimeMaxSec=86400` and the unit name (`jobs/job_runner.py`), job_log's default of 50 and limit of 500, find_files' 200 paths, search_text's 100 matches, 1 MB limit, binary check and 200-character lines, the skipped folder names (`tools/file_walker.py`), and screenshot_page's argument defaults and limits.

The "Tested on 18 October 2026" steps are the facts of the live acceptance run as reported to the docs pass: the `returns_toolkit` package with a `.venv` and 10 passing tests, two phase commits authored "Pramod Athani <pramod.athani@gmail.com>", a 150-second job that kept running across a gateway restart, the watcher reporting it within the same second, and the Research Analyst answering 12 seconds later without polling.

The page says checkpoints do not cover the project folder, because `memory/checkpoints.py` tracks only Memory.md, memory/, notes/ and skills/agent/ of the Research Analyst folder. It says a job stopped with job_stop is not reported, because `JobRunner.stop` marks the record reported. It says `[sandbox] passed_environment` wins over `[workbench]`, because `BashSandbox` updates the fixed variables with the passed ones.

The page deliberately does not claim that find_files and search_text apply the hidden-path rules to each file they read. They check only the folder against `PathPolicy.readable`; the docs pass found that search_text therefore reads hidden files and symbolic links to them, and reported it as a code problem rather than documenting a protection that does not hold.
