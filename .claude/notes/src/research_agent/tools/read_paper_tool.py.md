# tools/read_paper_tool.py

Added on 2026-10-18 for Phase 3. In the Jegadeesh and Titman study Claude Code read the PDF with its own Read tool in two calls of 14 pages; research-agent's `read_file` reads only text, so Research Analysts needed their own way to read papers.

`pdftotext -layout` is used rather than pypdf, which the attachments use for documents, because it keeps a table's columns lined up, which matters when copying a paper's numbers. Each page comes under a `----- page N -----` marker, so the Research Analyst can cite pages as ResearchRules.md asks. The answer is cut at 18,000 characters, after a whole page, with a line saying where to continue, because the tool registry trims every tool's output at 20,000 and a trim in the middle would lose that line; a 28-page paper takes five or six calls. The PDF is checked against the read rules first, because the tool runs in the gateway, outside the sandbox.

Verified on 2026-10-18 on the Jegadeesh and Titman PDF: the first call read pages 1 to 6 of 28 and named page 7 as the next.

The first line said "pages 1 to 28 follow" even when the answer stopped after page 6, which the docs pass noticed on 2026-10-18; it now says which page the reading starts from, and the closing line says where it stopped.
