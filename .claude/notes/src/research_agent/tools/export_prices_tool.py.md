# tools/export_prices_tool.py

Added on 2026-10-18 for Phase 3. A study needs years of prices for thousands of shares, which no tool answer can carry; tradingmachine's MCP `get_candles` returns only the last rows of a table, so the data goes to a file instead.

It follows the Jegadeesh and Titman study's `TradingmachinePriceSource`, which worked: look the symbols up in UBI's instrument master, then ask the batch prices route 200 instruments at a time, and leave out the exchange's `NSETEST` symbols when exporting a whole segment. Instruments without candles are named with UBI's reason, as are symbols not listed in the segment, so the Research Analyst can report coverage.

The candles' `time` is midnight India time written in UTC, which reads as 18:30 the evening before. Day, week and month candles therefore also get a `date` column with the Indian trading date, so a Research Analyst does not shift every date by a day. The description states UBI's known limits from the study's gap list: daily history from about December 2019, only instruments listed now (survivorship bias), and no dividend adjustment.

Verified live on 2026-10-18: every NSE share's daily candles for 2026 took 24 seconds, 449,460 candles of 2,555 shares, with 877 shares having none in the range (the study found 817 of 3,423 shares without prices); a file outside the project was refused. The tool's timeout is 30 minutes, for whole segments over long ranges.

In the Phase 3 acceptance run on 2026-10-18 the Research Analyst exported the whole NSE share segment and noticed the answer said "of 3432" while the master lists 3,454; the difference was the 22 `NSETEST` symbols the tool leaves out, which the answer did not mention, so the Research Analyst counted them as unpriced. A whole-segment answer now says how many test symbols were left out and how many were asked for.

The summary's date range uses the `date` column when there is one, since 2026-10-18, so daily data reads as starting on its first trading day rather than at 18:30 UTC the evening before.
