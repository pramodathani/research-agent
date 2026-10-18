# tools/search_papers_tool.py

Added on 2026-10-18 for Phase 3. research-agent's SearXNG runs on its default settings, whose science category already asks arXiv, Semantic Scholar, Google Scholar, Europe PMC and OpenAIRE; a test query that day returned 54 results from all five, including Indian momentum studies. A separate tool, rather than a `science` category on web_search, lets the description teach the model how to search for papers (by authors and title, for the work around a paper, and for Indian studies), and lets each result show the authors, year, journal and DOI that science engines return.

Paywalled papers come back with only their abstract, which is why the description reminds the model that the user supplies such PDFs, as ResearchRules.md says. Results are wrapped as outside data, like web_search's.
