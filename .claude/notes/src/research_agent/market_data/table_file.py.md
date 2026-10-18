# market_data/table_file.py

The export tools write Parquet by default, as the Jegadeesh and Titman study cached its tradingmachine prices, because a year of every NSE share's daily candles is 7.5 MB as Parquet and several times that as CSV, and Parquet keeps the column types. CSV is accepted for small tables. `pyarrow` was added to research-agent's dependencies on 2026-10-18 for this. The format is checked before any request is made, so a wrong file name costs nothing.
