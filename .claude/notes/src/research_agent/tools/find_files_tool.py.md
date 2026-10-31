# tools/find_files_tool.py

Added on 2026-10-18 for Phase 2, to give Research Analysts what Claude Code's Glob gives it: a quick look at a study's files without spending a bash call and its output on `find`. It searches the project folder unless told another folder, follows the same read rules as read_file, and lists at most 200 paths relative to the folder, so the answer stays short.

Every file listed now passes the Research Analyst's read rules, through the file walker, since 2026-10-18; see file_walker.py.
