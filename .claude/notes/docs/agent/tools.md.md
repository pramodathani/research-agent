# agent/tools.md

## Phase 2, 2026-10-18

The tool count went from 37 to 44, counted from the `name = '...'` lines of `src/research_agent/tools/*_tool.py`: the four job tools, find_files, search_text and screenshot_page. The groups table gained "Long jobs" and "Code search", and screenshot_page joined "Pictures". The terminal section now says the sandbox writes the project folder and starts there, that the only variables it always gets are git's author and committer, and why bash_background now points long work at job_start. A short section summarises the code search and picture tools and links to the workbench page for detail, and the browser section explains that screenshot_page, not the browser, opens local pages.

## Phase 3, 2026-10-18

The tool count went from 44 to 50, counted from the tools that `ResearchAnalystBuilder._executor` builds: 45 in its list, then `tool_search` and `call_mcp_tool` when the MCP manager has connections, then `delegate_task`, `ask_user` and `present_plan`. The six new tools are read_paper, view_paper_page, search_papers, export_instruments, export_prices and record_gap, in three new groups. The page now says that the two MCP tools are given only when `mcp_servers.json` names a server, and that UBI is read from the gateway while the sandbox still hides tradingmachine's `.env`. The timeout sentence names the tools with their own limits, because export_prices may run for 30 minutes. A short section summarises the research tools and links to their page.
