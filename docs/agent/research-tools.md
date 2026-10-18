# Research tools

Every study starts the same way: the analyst reads the paper closely, looks for the work around it, and finds out what Indian data can stand in for the paper's data. Phase 3 of the [plan](https://claude.ai/code/artifact/696bd95f-6d96-40f4-91ea-48f2ac1f6fbc) gave the analysts tools for those first steps, and a shared place to write down what `tradingmachine` and UBI could not give them. The table below lists the three parts.

| Part | What it gives the analyst |
|---|---|
| [Papers](#papers) | `read_paper` reads a PDF's text with page numbers, `view_paper_page` shows one page as a picture, and `search_papers` searches academic papers |
| [Market data](#market-data) | The tradingmachine MCP server, for looking around UBI's data a little at a time, and `export_instruments` and `export_prices`, for saving whole segments to files |
| [The gaps register](#the-gaps-register) | One shared table of what tradingmachine and UBI lack, which every analyst reads and adds to with `record_gap` |

The diagram below shows where each kind of request goes. Every one of these tools runs in the gateway, outside the analyst's sandbox, so UBI's credentials never reach the analyst.

<figure class="diagram">
--8<-- "docs/assets/diagrams/research-tools.svg"
<figcaption>The orange dots are a paper search going to SearXNG, an export going through the market data reader to UBI, and an MCP call going through the client manager and the tradingmachine MCP server to UBI. The blue dots are the papers coming back, the prices being written to the study's data folder, and the MCP tool's answer coming back.</figcaption>
</figure>

## Papers

A paper arrives as a PDF, usually one you put in the study's `paper/` folder or sent in Chat. Three tools work with papers, and the table below describes them.

| Tool | What it does | Limits |
|---|---|---|
| `read_paper` | Extracts a PDF's text with `pdftotext -layout`, which keeps tables as columns of text, and puts a marker such as `----- page 7 -----` before each page so the analyst can cite pages | About 18,000 characters per call, which is five or six pages of a typical paper |
| `view_paper_page` | Draws one page as a picture with `pdftoppm` and shows it to the model, for a table or figure that the text scrambles | 130 dots per inch by default, from 60 to 300; the picture is saved in the analyst's `scratch/screenshots/` folder |
| `search_papers` | Asks SearXNG's science category, which searches arXiv, Semantic Scholar, Google Scholar, Europe PMC and OpenAIRE at once | 10 papers by default and at most 30 |

### Reading a long paper in parts

`read_paper` takes `first_page` and `last_page`. The answer starts with the paper's page count and the pages that follow, and it always contains at least one whole page. When the next page would take it past the length limit, it stops and ends with a line that says where to carry on, such as the one below.

```text
[Stopped after page 6 to keep within the length limit; continue with first_page=7.]
```

A 28-page paper such as Jegadeesh and Titman (1993) is therefore read in about five calls. When a table looks wrong as text, the analyst looks at the page itself with `view_paper_page`, as the Jegadeesh and Titman study did when it typed in the paper's Table I.

Both reading tools need `pdftotext`, `pdfinfo` and `pdftoppm`, which come in the `poppler-utils` package, and they say so if it is missing. Because they run in the gateway rather than in the sandbox, each checks the analyst's read rules before it opens the file, so a hidden secret file cannot be read by naming it as a paper.

### Searching for papers

`search_papers` lists each paper with its title, up to four authors, its year, its journal and DOI when known, its link with the search engines that found it, and the first 400 characters of its abstract. The whole answer is labelled as outside data, as [Extensions](extensions.md#untrusted-text) explains, because a title or abstract could contain text written to steer an AI. The tool's description suggests adding "India" or "NSE" to a query to find studies of the same effect in Indian markets. A paywalled paper comes back with only its abstract, and you supply its PDF.

## Market data

An analyst reaches Indian market data in two ways, and the table below says which suits which work.

| Way | Suits | Answer |
|---|---|---|
| The tradingmachine MCP server, through `tool_search` and `call_mcp_tool` | Looking around: finding an instrument's exact name, a quote, a few candles, running one of tradingmachine's analyses, or reading tradingmachine's and UBI's documentation | Text in the conversation; a long table keeps only its last rows |
| `export_instruments` and `export_prices` | A study's real data: every share in a segment, or years of candles for thousands of shares | A Parquet or CSV file in the study's folder, and a short summary in the conversation |

### The tradingmachine MCP server

`mcp_servers.json` starts the user's tradingmachine MCP server, `~/Projects/tradingmachine_mcp`, for every analyst. It is a separate program that the gateway starts over stdio, and it reads UBI's address and credentials from tradingmachine's own `.env`, not from anything the gateway passes it. The server itself only reads: it cannot place, change or cancel an order. Two of its tools, `get_portfolio` and `get_order_book`, read the live trading account, so research-agent hides them with `disabled_tools`, as [Extensions](extensions.md#hiding-a-servers-tools) explains. The table below lists the 12 tools the analysts are given.

| Tool | What it does |
|---|---|
| `connection_status` | Reports whether UBI's access token is valid and when it expires |
| `list_segments` | Lists every exchange segment and the fields that name an instrument in it |
| `search_instruments` | Finds securities in one segment whose trading symbol contains some text |
| `list_contracts` | Lists the futures or option contracts on one underlying, soonest expiry first |
| `describe_instrument` | Gives an instrument's identity, lot size, tick size and the brokers that carry it |
| `get_quote` | Gives an instrument's full live quote, including the last price and market depth |
| `get_candles` | Gives an instrument's price candles for a range, keeping only the last rows |
| `list_analyses` | Lists the analysis methods `run_analysis` can run |
| `describe_analysis` | Gives one analysis method's full description, parameters and defaults |
| `run_analysis` | Runs one analysis method on an instrument's candles |
| `search_documentation` | Finds the pages of tradingmachine's and UBI's documentation that best match some words |
| `read_documentation` | Reads one documentation page, or one piece of a long page |

These descriptions are the server's own, as `bin/research-agent mcp list` printed them on 18 October 2026, when it reported `tradingmachine (stdio): ready, 12 tools`. On the same day, a check through research-agent's own MCP manager found that `connection_status` reported UBI connected, INFY's daily candles came back, and a call to `get_portfolio` was refused.

### Exporting to files

A study needs far more data than a tool's answer can carry, so two tools write it to a file instead. Both write only where the analyst may write, normally the study's `data/` folder inside its project folder, and the file's ending chooses the format: `.parquet`, which keeps column types and is about a tenth of the size, or `.csv`, for small tables a person may want to open. Both ask UBI through the gateway's **market data reader**, described [below](#how-the-gateway-reaches-ubi).

`export_instruments` saves every instrument UBI lists in one segment, such as every NSE share (exchange `nse`, segment `equities`) or every NSE index (segment `equity_indices`), from UBI's `/api/instruments/master`. This is where a study's universe starts. It lists only the instruments that exist now. It may run for 5 minutes.

`export_prices` saves candles for many instruments of one segment into one file. The table below lists its arguments.

| Argument | Meaning |
|---|---|
| `exchange`, `segment` | The segment, as for `export_instruments` |
| `symbols` | The symbols to export |
| `symbols_file` | A `.csv` or `.parquet` file with a `symbol` column, such as a universe the analyst saved; it must pass the read rules |
| `interval` | `day` (the default), `week`, `month`, `minute`, `5minute`, `15minute` or `60minute` |
| `from_date`, `to_date` | The first and last day, as `YYYY-MM-DD` |
| `adjusted` | Whether prices are adjusted for splits and bonuses; true by default |
| `output_path` | The file to write, ending in `.parquet` or `.csv` |

The steps below follow one export.

1. The tool checks that the output path may be written and ends in a supported format, before it asks UBI anything.
2. It reads the segment's instrument master and looks up the symbols asked for, from `symbols` and `symbols_file` together. With neither, it takes the whole segment, leaving out the exchange's test symbols, whose names contain `NSETEST`.
3. It asks UBI's batch prices route, `POST /api/instruments/prices`, for 200 instruments at a time, as the Jegadeesh and Titman study did.
4. Each candle becomes one row, with the instrument's symbol and id in front. UBI gives each candle's `time` in UTC, and a daily candle's time is midnight in India, which reads as the evening before in UTC. Day, week and month candles therefore also get a `date` column holding the Indian trading date.
5. The tool writes the file and answers with how many candles of how many instruments were saved, the range of times, the columns, and the instruments that had no candles with UBI's reason for each, naming the first 20. A symbol that is not in the segment at all is named as "not listed in this segment".
6. For a whole segment, the answer also says how many instruments the segment lists and how many test symbols were left out, so the analyst can tell a left-out test symbol from a share without prices.

An export may run for 30 minutes. On 18 October 2026 the daily candles of every NSE share for 2026, 449,460 candles of 2,555 shares, were saved in 24 seconds.

### How the gateway reaches UBI

The market data reader, in the `market_data` package, is the one place where research-agent's own code talks to UBI. It builds tradingmachine's client from the `.env` file that `tradingmachine_environment_file` names in `research_agent.toml`, rather than letting tradingmachine look for a `.env` in the gateway's folder, where it would find research-agent's own. The sandbox hides that file as it hides every `.env` under `~/Projects`, and [Security](../architecture/security.md#market-data-from-the-gateway) explains how its values are kept out of the sandboxes and Claude Code. If the setting is missing, the export tools answer that market data is not available.

The reader runs one UBI request at a time, shared by every analyst, as the tradingmachine MCP server does, because UBI holds a single access token and the brokers' rate limits are shared. It uses only routes that read; the batch prices route is a POST only because the list of instruments travels in the request's body.

### What UBI cannot give

UBI's data is good for the recent past but not enough on its own for a study that needs decades of history. The acceptance run below surveyed it for NSE shares on 18 October 2026, and the table below lists what it found. `export_prices`' own description reminds the analysts of the first two limits.

| Limit | What the survey found | Gap in the register |
|---|---|---|
| Short history | Daily candles start on 3 December 2019, about 83 months, which leaves about 60 usable months for a strategy that ranks on 12 months and holds for 12, against the paper's 300 | 1 |
| Only shares listed today | Shares that have delisted, and the old symbols of renamed shares, are absent from the master, such as HDFC and ZOMATO, so a universe built from UBI carries survivorship bias | 2 |
| Shares with no candles | Of the 3,454 symbols in the master, 849 had no daily candles, counting the 22 test symbols that a whole-segment export leaves out | 3 |
| Renames split history | A renamed share's history is kept under its new symbol only, and the old symbol is gone, as with ETERNAL, formerly ZOMATO | 4 |
| Prices without dividends | Prices are adjusted for splits and bonuses, not for dividends, so returns are price returns only | 7 |
| Histories that stop early | Some shares that are still listed have candles that end long before today, such as LMW on 9 October 2024, GMRAIRPORT on 10 December 2024 and ETERNAL on 8 April 2025 | 23, new |

A study that needs more history therefore builds a second data track, as the Jegadeesh and Titman study did from NSE's bhavcopy archives, which the analysts can download with code they run in the sandbox.

## The gaps register

Each study finds things that tradingmachine and UBI cannot do. Kept in each study's own files, the same gap would be found and worked around again by every analyst, so there is one register for all of them: `workspace/shared/tradingmachine_gaps.md`. You read it to decide what to add to the library.

The register is a Markdown table with the five columns below.

| Column | What it holds |
|---|---|
| `#` | The gap's number |
| Gap | What was missing, with a concrete example |
| Found by | The analyst and the date in India, such as `phase3-check, 2026-10-18` |
| How it was worked around | What the study did instead |
| Possible fix | What a change to tradingmachine or UBI might look like |

The register started from the 22 gaps the Jegadeesh and Titman study recorded on 7 October 2026, so they are not rediscovered. The starting copy ships with the code as the template `src/research_agent/workspace/templates/tradingmachine_gaps.md`, and the gateway writes the live register from it when the register does not exist yet. git ignores the live register, because what the analysts add is research data, like the studies themselves.

The analysts read the register with `read_file` and add to it only with `record_gap`, whose description tells them to read the register first and reuse an existing workaround rather than add the same gap again. `record_gap` takes the gap, the workaround and the possible fix, appends them as the next numbered row with the analyst's name and today's date, and answers with the new number. The analysts cannot edit the register directly, because `workspace/shared/` is outside their writable folders, so earlier rows stay as they were written. A lock keeps two analysts adding at the same moment from getting the same number, and each entry is flattened to one line with any `|` replaced, so the table keeps its shape.

## Tested on 18 October 2026

The research tools were tried end to end with a test analyst, `phase3-check`, on 18 October 2026. The steps below are what happened.

1. The analyst read the Jegadeesh and Titman PDF, 28 pages, with `read_paper`, and wrote `paper/summary.md` in about two minutes.
2. The summary had the right figures from Table I for the strategy that ranks on six months and holds for six: a monthly return of 0.0095 with a t-statistic of 3.07, and 0.0110 with a t-statistic of 3.61 when a week is skipped between ranking and holding. The analyst checked Table I against the page's picture, and noted that the journal's page number is the PDF's page number plus 63.
3. It then surveyed UBI for NSE shares with the MCP tools and the export tools, and wrote `data/survey.md` with the findings in the [table above](#what-ubi-cannot-give).
4. It read the gaps register, confirmed gaps 1, 2, 3, 4, 5 and 7, and recorded a new one with `record_gap`: gap 23, still-listed shares whose daily history stops early.
5. The run also showed that `export_prices` did not say it leaves out the 22 `NSETEST` symbols: the analyst saw "of 3432" against a master of 3,454 and counted the test symbols as shares without prices. A whole-segment export now names them, as step 6 of the [export steps](#exporting-to-files) says.

The test analyst was then retired, and its files were kept.
