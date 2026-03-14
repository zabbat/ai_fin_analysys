---
name: get-finance-data
description: Fetches and processes financial data such as stock prices, market indicators, and economic metrics. Use when the user needs to retrieve, analyze, or work with financial market data.
---

## Usage

This skill downloads OHLCV (Open, High, Low, Close, Volume) candlestick data for a given stock ticker.

- **Default**: 5 years of daily data.
- **With `micro`**: 3 months of hourly data.

### Argument format

```
(<market>:)<ticker> (micro)
```

- `<ticker>` — required. The stock symbol (e.g. `AAPL`, `MSFT`, `VOD`).
- `<market>` — optional. The exchange prefix (e.g. `LSE`, `TSE`, `HKG`). If omitted, defaults to US markets (NYSE/NASDAQ).
- `micro` — optional. When provided, downloads 3 months of hourly data instead of 5 years daily.

If the ticker is ambiguous (e.g. `VOD` exists on both NASDAQ and LSE), prompt the user to specify the market.

### Examples

| Input              | Resolves to | Description                        |
|--------------------|-------------|------------------------------------|
| `AAPL`             | `AAPL`      | Apple – 5y daily                   |
| `LSE:VOD`          | `VOD.L`     | Vodafone on London SE – 5y daily   |
| `AAPL micro`       | `AAPL`      | Apple – 3mo hourly                 |
| `TSE:7203 micro`   | `7203.T`    | Toyota on Tokyo SE – 3mo hourly    |

### Steps

1. Ensure `yfinance` and `pandas` are installed (`pip install yfinance pandas`).
2. Run the download script:
   ```
   python scripts/download_candles.py "<market>:<ticker>"
   ```
   Or with micro:
   ```
   python scripts/download_candles.py "<market>:<ticker>" micro
   ```
3. The script saves a CSV to `output/<exchange>/<ticker>/<SYMBOL>_<range>_<step>_<YYYYMMDD>.csv` (e.g. `output/US/AAPL/AAPL_5y_daily_20260314.csv`).
4. Output includes the first 10 rows for quick verification.

### Known markets

NYSE, NASDAQ, LSE, TSE, HKG, SSE, SZSE, ASX, TSX, FRA, XETRA, EPA, AMS, BIT, BME, KRX, KOSDAQ, NSE, BSE, JSE, SAU, NZX, STO, HEL, CPH, OSL, WSE, IST, SGX, KLS, BKK, IDX.
