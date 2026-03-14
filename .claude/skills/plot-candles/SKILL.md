---
name: plot-candles
description: Plots candlestick charts from previously downloaded OHLCV data. Use when the user wants to visualize or chart stock price data.
---

## Usage

This skill plots a candlestick chart for a given stock ticker using previously downloaded OHLCV data.

### Argument format

```
(<market>:)<ticker>
```

- `<ticker>` — required. The stock symbol (e.g. `AAPL`, `MSFT`, `VOD`).
- `<market>` — optional. The exchange prefix (e.g. `LSE`, `TSE`, `HKG`). If omitted, defaults to US markets (NYSE/NASDAQ).

### Examples

| Input         | Resolves to | Description              |
|---------------|-------------|--------------------------|
| `AAPL`        | `AAPL`      | Apple on NASDAQ          |
| `LSE:VOD`     | `VOD.L`     | Vodafone on London SE    |
| `TSE:7203`    | `7203.T`    | Toyota on Tokyo SE       |
| `HKG:0700`    | `0700.HK`   | Tencent on Hong Kong SE  |

### Steps

1. Run the plot script:
   ```
   python scripts/plot_candles.py "<market>:<ticker>"
   ```
2. The script looks for matching CSV files in `output/<exchange>/<ticker>/` (pattern: `<SYMBOL>_*_*_*.csv`).
3. If no data is found, it prints an error asking the user to download data first with `/get-finance-data`.

### Known markets

NYSE, NASDAQ, LSE, TSE, HKG, SSE, SZSE, ASX, TSX, FRA, XETRA, EPA, AMS, BIT, BME, KRX, KOSDAQ, NSE, BSE, JSE, SAU, NZX, STO, HEL, CPH, OSL, WSE, IST, SGX, KLS, BKK, IDX.
