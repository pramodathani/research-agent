# tools/file_walker.py

find_files and search_text share this one walker so they skip the same folders: `.git`, virtual environments, `node_modules` and the Python tools' caches. A study's `.venv` alone holds tens of thousands of files that no analyst means to search, and listing them would bury the study's own files and use up the model's context. It is shared because the mechanism is identical in both tools; everything else about them is written out in each. Added on 2026-10-18 for Phase 2.
