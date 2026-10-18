# agent/research-tools.md

## Phase 3, 2026-10-18

The page was written when Phase 3, research tools, was finished. It covers the five Phase 3 commits (bf9d88c, f8c767f, 48aa991, 1ce215b, 74c762e) in three parts: papers, market data and the gaps register, with the acceptance run as its example. Numbers were read from the code rather than the commit messages: read_paper's `_MOST_CHARACTERS = 18000` and its "at least one page" rule, the page marker format and the stop line (`tools/read_paper_tool.py`); view_paper_page's 130 dpi default and 60 to 300 range; search_papers' default of 10 and limit of 30, four authors and 400 abstract characters; export_prices' `_BATCH_SIZE = 200`, `_EXCLUDED_SYMBOL_FRAGMENTS = ('NSETEST',)`, `_MOST_MISSING_NAMED = 20`, the day/week/month `date` column and `timeout_seconds = 1800`; export_instruments' 300-second timeout; record_gap's flattening of cells and the lock in `workspace/gap_register.py`.

The 12 MCP tool descriptions are the server's first lines as `bin/research-agent mcp list` printed them on 2026-10-18, run during the docs pass, which also reported `tradingmachine (stdio): ready, 12 tools`.

The "What UBI cannot give" table comes from the acceptance run's `workspace/projects/phase3-check/data/survey.md`, read during the docs pass. Two corrections against the summary the docs pass was given: the 849 symbols without candles include the 22 NSETEST symbols (the survey says so), so the page says "counting the 22 test symbols"; and the survey's list of absent symbols mixes shares delisted before 2019 with old symbols of later renames, such as ZOMATO, so the page says "shares that have delisted, and the old symbols of renamed shares" rather than "delisted before 2019".

The section on how the gateway reaches UBI deliberately does not repeat the market data reader's claim that tradingmachine's settings never enter the gateway's environment. The docs pass found that `tradingmachine.utilities.configuration.Configuration` calls `dotenv.load_dotenv` on first use, which copies the file's variables into `os.environ`; the page points to Security, which describes what keeps them from going further, and the problem was reported as a code issue.

The diagram `research-tools.svg` was drawn for this page in the style of `mcp.svg`. It was checked by rendering a copy with the dark theme's colours inlined and looking at frames of a GIF made with `~/.claude/tools/svg_to_gif.py`.
