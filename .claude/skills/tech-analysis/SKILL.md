---
name: tech-analysis
description: Performs technical analysis on stock data and generates a markdown report with chart. Use when the user wants technical indicators, support/resistance levels, or a technical outlook for a stock.
---

## Usage

This skill performs technical analysis on a given stock ticker. It auto-downloads data if needed, computes key indicators, and produces a markdown report and annotated chart.

### Argument format

```
(<market>:)<ticker>
```

- `<ticker>` — required. The stock symbol (e.g. `AAPL`, `MSFT`, `VOD`).
- `<market>` — optional. The exchange prefix (e.g. `LSE`, `TSE`, `HKG`). If omitted, defaults to US markets (NYSE/NASDAQ).

If the ticker is ambiguous (e.g. `VOD` exists on both NASDAQ and LSE), prompt the user to specify the market.

### Examples

| Input         | Resolves to | Description              |
|---------------|-------------|--------------------------|
| `AAPL`        | `AAPL`      | Apple on NASDAQ          |
| `LSE:VOD`     | `VOD.L`     | Vodafone on London SE    |
| `TSE:7203`    | `7203.T`    | Toyota on Tokyo SE       |
| `HKG:0700`    | `0700.HK`   | Tencent on Hong Kong SE  |

### Steps

1. Ensure dependencies are installed (`pip install yfinance pandas mplfinance`).
2. Run the analysis script:
   ```
   python scripts/tech_analysis.py "<market>:<ticker>"
   ```
3. The script checks for existing 5y daily CSV in `data/`. If missing, it downloads automatically.
4. Outputs saved to `output/<exchange>/<ticker>/`:
   - `<SYMBOL>-analysis.md` — markdown report with indicators and outlook
   - `<SYMBOL>-analysis.png` — candlestick chart with SMA, Bollinger Bands, support/resistance lines
   - `<SYMBOL>_5y_daily_<YYYYMMDD>.csv` — downloaded data (if not already present)

### Known markets

NYSE, NASDAQ, LSE, TSE, HKG, SSE, SZSE, ASX, TSX, FRA, XETRA, EPA, AMS, BIT, BME, KRX, KOSDAQ, NSE, BSE, JSE, SAU, NZX, STO, HEL, CPH, OSL, WSE, IST, SGX, KLS, BKK, IDX.
