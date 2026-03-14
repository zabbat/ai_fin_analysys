"""
Plot candlestick chart from previously downloaded OHLCV data.

Usage:
    python plot_candles.py <ticker>
    python plot_candles.py <market>:<ticker>

Examples:
    python plot_candles.py AAPL
    python plot_candles.py LSE:VOD
    python plot_candles.py TSE:7203

The script looks for CSV files in the data/ directory that match the ticker.
"""

import sys
import os
import glob

import pandas as pd
import mplfinance as mpf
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


def find_csv(exchange: str, ticker: str, symbol: str) -> str | None:
    """Find the most recent CSV file for the given symbol in output/<exchange>/<ticker>/."""
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    data_dir = os.path.join(project_root, "output", exchange, ticker)
    safe_symbol = symbol.replace(".", "_")
    pattern = os.path.join(data_dir, f"{safe_symbol}_*_*_*.csv")
    matches = sorted(glob.glob(pattern), reverse=True)
    return matches[0] if matches else None


def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} [<market>:]<ticker>", file=sys.stderr)
        sys.exit(1)

    exchange, ticker, symbol = parse_ticker(sys.argv[1])
    csv_path = find_csv(exchange, ticker, symbol)

    if csv_path is None:
        print(f"Error: No data found for {symbol}.", file=sys.stderr)
        print(f"Download it first with: /get-finance-data {sys.argv[1]}", file=sys.stderr)
        sys.exit(1)

    print(f"Data found: {csv_path}")

    # Extract range and step from CSV filename (pattern: SYMBOL_range_step_date.csv)
    csv_basename = os.path.splitext(os.path.basename(csv_path))[0]
    parts = csv_basename.rsplit("_", 3)
    if len(parts) >= 3:
        data_range = parts[-3]
        data_step = parts[-2]
    else:
        data_range = "unknown"
        data_step = "unknown"

    # Load data — detect whether index column is "Date" or "Datetime"
    preview = pd.read_csv(csv_path, nrows=0)
    date_col = "Datetime" if "Datetime" in preview.columns else "Date"
    df = pd.read_csv(csv_path, parse_dates=[date_col], index_col=date_col)

    # Ensure required columns exist (case-insensitive mapping)
    col_map = {c.lower(): c for c in df.columns}
    for needed in ("open", "high", "low", "close", "volume"):
        if needed not in col_map:
            print(f"Error: Missing column '{needed}' in CSV.", file=sys.stderr)
            sys.exit(1)

    df = df.rename(columns={col_map[k]: k.capitalize() for k in ("open", "high", "low", "close", "volume")})
    df = df.sort_index()

    # Show last 120 trading days by default
    df_plot = df.tail(120)

    # Build output path: output/<exchange>/<ticker>/
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
    out_dir = os.path.join(project_root, "output", exchange, ticker)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{symbol}_{data_range}_{data_step}_candles.png")

    # Plot
    mpf.plot(
        df_plot,
        type="candle",
        style="charles",
        title=f"{symbol} – {data_range} {data_step}",
        volume=True,
        savefig=dict(fname=out_path, dpi=150, bbox_inches="tight"),
    )

    print(f"Chart saved: {out_path}")


if __name__ == "__main__":
    main()
