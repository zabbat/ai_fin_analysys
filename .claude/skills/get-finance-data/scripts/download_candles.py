"""
Download candlestick (OHLCV) data for a given ticker.

Usage:
    python download_candles.py <ticker>
    python download_candles.py <market>:<ticker>
    python download_candles.py <ticker> micro
    python download_candles.py <market>:<ticker> micro

Default: 5 years of daily data.
With "micro": 3 months of hourly data.

Examples:
    python download_candles.py AAPL
    python download_candles.py LSE:VOD
    python download_candles.py AAPL micro
    python download_candles.py TSE:7203 micro

The market prefix is optional. When provided, it is mapped to a
yfinance-compatible suffix (e.g. LSE:VOD -> VOD.L).
"""

import sys
import os
from datetime import date
import yfinance as yf

# Map common market prefixes to yfinance ticker suffixes
MARKET_SUFFIXES = {
    "NYSE": "",
    "NASDAQ": "",
    "LSE": ".L",
    "LON": ".L",
    "TSE": ".T",
    "TYO": ".T",
    "HKG": ".HK",
    "HKEX": ".HK",
    "SSE": ".SS",
    "SZSE": ".SZ",
    "ASX": ".AX",
    "TSX": ".TO",
    "FRA": ".F",
    "ETR": ".DE",
    "XETRA": ".DE",
    "EPA": ".PA",
    "AMS": ".AS",
    "BIT": ".MI",
    "BME": ".MC",
    "KRX": ".KS",
    "KOSDAQ": ".KQ",
    "NSE": ".NS",
    "BSE": ".BO",
    "JSE": ".JO",
    "SAU": ".SR",
    "NZX": ".NZ",
    "STO": ".ST",
    "HEL": ".HE",
    "CPH": ".CO",
    "OSL": ".OL",
    "WSE": ".WA",
    "IST": ".IS",
    "TAL": ".TL",
    "SGX": ".SI",
    "KLS": ".KL",
    "BKK": ".BK",
    "IDX": ".JK",
}


# Map yfinance exchange codes to clean folder names
EXCHANGE_CODES = {
    "NYQ": "NYSE", "NYS": "NYSE", "NYSE": "NYSE",
    "NMS": "NASDAQ", "NGM": "NASDAQ", "NCM": "NASDAQ", "NAS": "NASDAQ",
    "LSE": "LSE", "LON": "LSE",
    "TOR": "TSX",
    "JPX": "TSE", "TOK": "TSE",
    "HKG": "HKG",
    "SHH": "SSE", "SHZ": "SZSE",
    "ASX": "ASX",
    "FRA": "FRA", "GER": "XETRA",
    "PAR": "EPA",
    "AMS": "AMS",
    "MIL": "BIT",
    "MCE": "BME",
    "KSC": "KRX", "KOE": "KOSDAQ",
    "NSI": "NSE", "BOM": "BSE",
    "JNB": "JSE",
    "SAU": "SAU",
    "NZE": "NZX",
    "STO": "STO",
    "HEL": "HEL",
    "CPH": "CPH",
    "OSL": "OSL",
    "WSE": "WSE",
    "IST": "IST",
    "SGX": "SGX", "SES": "SGX",
    "KLS": "KLS",
    "BKK": "BKK",
    "JKT": "IDX",
}


def resolve_exchange(symbol: str) -> str:
    """Look up the real exchange for a yfinance symbol."""
    try:
        info = yf.Ticker(symbol).info
        code = info.get("exchange", "")
        return EXCHANGE_CODES.get(code, code)
    except Exception:
        return "US"


def parse_ticker(raw: str) -> tuple[str, str, str]:
    """Parse <market>:<ticker> into (exchange, ticker, yfinance_symbol)."""
    if ":" in raw:
        market, ticker = raw.split(":", 1)
        market = market.upper().strip()
        ticker = ticker.upper().strip()
        suffix = MARKET_SUFFIXES.get(market)
        if suffix is None:
            print(f"Unknown market prefix: {market}", file=sys.stderr)
            print(f"Known markets: {', '.join(sorted(MARKET_SUFFIXES.keys()))}", file=sys.stderr)
            sys.exit(1)
        return market, ticker, f"{ticker}{suffix}"
    symbol = raw.upper().strip()
    exchange = resolve_exchange(symbol)
    return exchange, symbol, symbol


def main():
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print(f"Usage: {sys.argv[0]} [<market>:]<ticker> [micro]", file=sys.stderr)
        sys.exit(1)

    exchange, ticker, symbol = parse_ticker(sys.argv[1])
    micro = len(sys.argv) == 3 and sys.argv[2].lower() == "micro"

    if micro:
        period = "3mo"
        interval = "1h"
        label = "3mo_hourly"
        print(f"Downloading 3 months of hourly candle data for {symbol}...")
    else:
        period = "5y"
        interval = "1d"
        label = "5y_daily"
        print(f"Downloading 5 years of daily candle data for {symbol}...")

    data = yf.download(symbol, period=period, interval=interval, progress=False)

    if data.empty:
        print(f"No data returned for {symbol}. Check the ticker is valid.", file=sys.stderr)
        sys.exit(1)

    # Flatten multi-level columns if present (yfinance sometimes returns them)
    if hasattr(data.columns, "levels") and len(data.columns.levels) > 1:
        data.columns = data.columns.get_level_values(0)

    # Save to CSV — output/<exchange>/<ticker>/
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    output_dir = os.path.join(project_root, "output", exchange, ticker)
    os.makedirs(output_dir, exist_ok=True)
    today = date.today().strftime("%Y%m%d")
    output_path = os.path.join(output_dir, f"{symbol.replace('.', '_')}_{label}_{today}.csv")
    data.to_csv(output_path)

    print(f"Saved {len(data)} rows to {output_path}")
    print()
    print(data.head(10).to_string())
    print(f"\n... ({len(data)} total rows)")


if __name__ == "__main__":
    main()
