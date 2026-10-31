---
name: nse-market-data
description: Where to get Indian market data for a study and what each source's catches are, UBI through tradingmachine first and NSE's public archives when a study needs more history, delisted shares or corporate actions. Use it at the Adapt to India and Data stages.
---

# NSE market data

The user's rule is to use UBI's historical prices through tradingmachine first. A study downloads and stores its own data only when UBI cannot give what it needs. Before either, read `workspace/shared/tradingmachine_gaps.md`, because an earlier study may already have met your problem.

## 1. UBI through tradingmachine

| Tool | Use it for |
|---|---|
| `export_instruments` | A segment's instrument master, such as `nse` / `equities`, saved as Parquet or CSV |
| `export_prices` | Daily or intraday candles for a list of symbols or a whole segment, saved as Parquet or CSV |
| `data_and_analytics.backtesting.exported_prices.ExportedPrices` | Turning an `export_prices` file into monthly returns in Python |

What UBI gives and lacks for NSE shares, measured on 18 October 2026:

- Daily history starts on **3 December 2019**, about 83 months.
- The master lists today's symbols only, so shares delisted before late 2019 are missing, which makes UBI's data survivorship-biased.
- 849 of the 3,454 symbols have no candles at all, including rights entitlements, partly-paid shares and many ETFs.
- The master has no ISIN or security type, so funds and rights entitlements cannot be told apart from shares by a field.
- Renamed shares split their history: the new symbol starts at the rename.
- Some still-listed shares' candles stop early, and there were no share candles at all from 15 February to 7 March 2022.
- Closes are adjusted for splits and bonuses (`price_factor`) but not for dividends, so returns from them are price returns.
- A whole-segment export leaves out the 22 `NSETEST` exchange test symbols.

UBI is enough for a recent-period study of liquid shares. A study that needs the paper's long history, delisted shares or total returns needs the second source.

## 2. NSE's public archives

These files let a study build daily total returns for every NSE share from 1995 onwards, including shares that were later delisted.

| Data | Address | Format and catches |
|---|---|---|
| Daily share bhavcopy up to 5 July 2024 | `https://nsearchives.nseindia.com/content/historical/EQUITIES/{year}/{MON}/cm{DD}{MON}{year}bhav.csv.zip` | `SYMBOL, SERIES, OPEN, HIGH, LOW, CLOSE, LAST, PREVCLOSE, TOTTRDQTY, TOTTRDVAL, TIMESTAMP`, with `ISIN` added later; `{MON}` is upper case, such as `JAN` |
| Daily share bhavcopy from 8 July 2024 | `https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{YYYYMMDD}_F_0000.csv.zip` | UDiFF format: `TckrSymb, SctySrs, ClsPric, PrvsClsgPric, TtlTrfVal, ISIN`; keep rows whose `FinInstrmTp` is `STK` |
| Corporate actions | `https://www.nseindia.com/api/corporates-corporateActions?index=equities&from_date={DD-MM-YYYY}&to_date={DD-MM-YYYY}` | JSON from the API behind NSE's corporate actions page, fetched a year at a time; descriptions such as `Bonus 1:1`, `Face Value Split (Sub-Division) - From Rs 10/- Per Share To Re 1/- Per Share` or `Dividend - Rs 2 Per Share`; complete only from 2005 |
| Daily index closes and dividend yields from July 2012 | `https://nsearchives.nseindia.com/content/indices/ind_close_all_{DDMMYYYY}.csv` | Every NSE index; the NIFTY 500 appears under several historical names |

### Downloading

- **Requests.** Send a browser `User-Agent`, `Accept` and `Referer: https://www.nseindia.com/`. The corporate actions API also needs the cookies NSE sets when `https://www.nseindia.com/companies-listing/corporate-filings-actions` is loaded first, so open that page in the same HTTP session before calling the API.
- **Politeness.** Request one file at a time with a short pause between requests. A date that returns 404 is usually a holiday: record it in a `not_available.txt` so a rerun skips it.
- **Size and time.** About 8,000 daily bhavcopies take an hour and fill about 423 MB. Run downloads as resumable jobs with `job_start`, and make them skip files already on disk, so a stopped job can simply be started again.
- Write one downloader class per source, each saving the files exactly as NSE served them, and a separate parser class that reads them. Parsing never downloads.

### Building returns

1. **Read and join.** Parse both bhavcopy formats into one table with the same column names: date, symbol, series, ISIN, close, previous close and traded value.
2. **Choose the series.** Keep the `EQ`, `BE` and `BZ` series, preferring `EQ` when a share appears in more than one on the same day, because shares move between them.
3. **Follow renames.** Link a share across symbol changes by its ISIN where the file has one.
4. **Adjust for corporate actions.** Bhavcopy prices are not adjusted, and NSE does not adjust `PREVCLOSE` either. Each action in the API's answer has the share's `symbol`, `series`, `isin`, its text in `subject` and its `exDate`. Keep only the subjects that change the price, which are bonuses, splits and dividends, and skip the rest, such as `Interest Payment` or `Extra Ordinary General Meeting`. Parse each kept action into a price factor or a cash dividend: a bonus of a:b gives a factor of b / (a + b), a split from face value F1 to F2 gives F2 / F1, and a dividend gives its rupees per share. On the first trading day on or after the ex-date, the daily return is (close × price factor + dividend) / previous close − 1.
5. **Catch implausible moves.** Treat one-day returns below −50% or above +100% as data errors, which are usually missed corporate actions. Set them to zero and record each one in a file the README can count.
6. **Compound to months.** Monthly returns are the product of one plus each daily return in the month, minus one. A share that stops trading keeps its last month's partial return; say in the README what the study assumes about delisting losses.
7. **Main sample.** Start the main sample in 2005, when the corporate action list becomes complete, and treat earlier years as a less reliable extension.

### Benchmark

No scriptable total return series for the NIFTY 500 was found. Approximate its monthly total return as the month's price return from `ind_close_all` plus a twelfth of the month's average dividend yield, and say so in the README.

## Rules for every source

- Keep raw files in the study's git-ignored `data/` folder, and say in `data/README.md` where each came from and when it was fetched.
- Count coverage with real numbers before building on the data: how many instruments, from which date, and how many are missing.
- Record anything tradingmachine or UBI could not give with `record_gap`.
- Never publish raw exchange data. Publish only derived results.
