# AI Financial Analysis

AI-powered toolkit for downloading market data, plotting candlestick charts, and performing technical analysis on stocks across global exchanges.

## Features

- **Data Download** — Fetch 5-year daily or 3-month hourly OHLCV data via yfinance
- **Candlestick Charts** — Plot interactive candlestick charts from downloaded data
- **Technical Analysis** — Generate reports with SMA, EMA, RSI, MACD, Bollinger Bands, support/resistance levels, and an annotated chart

## Supported Markets

NYSE, NASDAQ, LSE, TSE, HKG, SSE, SZSE, ASX, TSX, FRA, XETRA, EPA, AMS, BIT, BME, KRX, KOSDAQ, NSE, BSE, JSE, SAU, NZX, STO, HEL, CPH, OSL, WSE, IST, SGX, KLS, BKK, IDX.

## Requirements

```
pip install yfinance pandas mplfinance
```

## Usage

### Download Data

```bash
python .claude/skills/get-finance-data/scripts/download_candles.py AAPL
python .claude/skills/get-finance-data/scripts/download_candles.py TSE:7203
python .claude/skills/get-finance-data/scripts/download_candles.py AAPL micro  # 3-month hourly
```

### Plot Candlestick Chart

```bash
python .claude/skills/plot-candles/scripts/plot_candles.py AAPL
python .claude/skills/plot-candles/scripts/plot_candles.py LSE:VOD
```

### Technical Analysis

```bash
python .claude/skills/tech-analysis/scripts/tech_analysis.py AAPL
python .claude/skills/tech-analysis/scripts/tech_analysis.py HKG:0700
```

Generates a markdown report and annotated chart in `output/<exchange>/<ticker>/`.

## Project Structure

```
output/              # Analysis output (reports, charts, CSVs)
  <exchange>/
    <ticker>/
.claude/skills/      # Claude Code skills & scripts
  get-finance-data/  # Data download
  plot-candles/      # Candlestick charting
  tech-analysis/     # Technical analysis & reporting
```
