# tools/local_file_server.py

Added on 2026-10-18, the same day as screenshot_page, after the Phase 2 docs pass asked whether a local page could show a hidden file. screenshot_page runs Chrome in the gateway, outside the sandbox that hides secrets, and a page opened as a `file://` address may load other files, so a page a Research Analyst wrote could embed a hidden `.env` in an iframe and photograph it.

Served from this server instead, a local page is an ordinary `http://127.0.0.1` page. Chrome never lets such a page load `file://` addresses, and every file it asks for through the server, by any path, including one climbing out with `../`, passes the Research Analyst's read rules or gets 404. The server listens on a free port only while one screenshot is taken. A test serves a page and gets 404 for a hidden `.env` beside it.
