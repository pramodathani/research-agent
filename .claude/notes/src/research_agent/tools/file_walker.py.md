# tools/file_walker.py

find_files and search_text share this one walker so they skip the same folders: `.git`, virtual environments, `node_modules` and the Python tools' caches. A study's `.venv` alone holds tens of thousands of files that no Research Analyst means to search, and listing them would bury the study's own files and use up the model's context. It is shared because the mechanism is identical in both tools; everything else about them is written out in each. Added on 2026-10-18 for Phase 2.

## Read rules for every file (2026-10-18)

The Phase 2 docs pass found that search_text checked the read rules only for the folder searched. The tools run in the gateway, outside the sandbox, so searching a folder holding a hidden `.env`, or following a link to one that the Research Analyst made from its sandbox, printed the secret; the docs agent confirmed it with a fake `.env`. The walker now resolves every file, following links to where they really are, and yields it only if the read rules allow it. The same pass noted that the walk sorted every file in `.venv` before skipping it, so the walker now uses `os.walk` and prunes skipped folders before entering them. A regression test searches and lists a project holding a hidden `.env` and a link to it.
