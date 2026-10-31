# tools/search_text_tool.py

Added on 2026-10-18 for Phase 2, as the Research Analysts' equivalent of Claude Code's Grep. ripgrep, which Claude Code bundles, is not installed on the machine and so is not available inside the sandbox; a Python search over the walker's files is fast enough for a study's few hundred files and needs nothing installed. Files over a megabyte and files with a zero byte in their first kilobyte are skipped, which leaves out downloaded data and binaries. Matches are listed as `path:line: text`, at most 100, with each line cut to 200 characters.

Every file searched now passes the Research Analyst's read rules, through the file walker, since a leak of hidden files was found on 2026-10-18; see file_walker.py.
