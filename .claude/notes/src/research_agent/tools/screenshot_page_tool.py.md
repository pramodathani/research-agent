# tools/screenshot_page_tool.py

Added on 2026-10-18 for Phase 2. In the Jegadeesh and Titman study, Claude Code checked its charts and the companion site by rendering them with headless Chrome and looking at the pictures, and the user's feedback on the site was mostly visual. The browser tools cannot do this for local pages, by design: their address guard refuses local addresses so that a web page cannot make the Research Analyst's browser reach the machine's services, such as UBI's.

This tool is the narrow exception. It opens only a file the Research Analyst may read, or an address on 127.0.0.1 or localhost, so a Research Analyst can photograph its own site served by a preview job. The page may still load scripts and fonts from the internet, because the companion sites load ECharts and fonts from CDNs. Each call starts a fresh headless Chrome and closes it, so nothing is shared with the Research Analyst's own browser profile, and the picture is saved in `scratch/screenshots/` so the web page can show it in the tool's card. A width of about 400 shows the phone layout, which the user checks too.

Verified by a test on 2026-10-18 that photographs a local page at a phone's width in real Chrome and refuses an internet address.

Since 2026-10-18 a local file is served to Chrome by local_file_server.py rather than opened as a `file://` address, so a page the Research Analyst wrote cannot embed a hidden file; see that file's note.
