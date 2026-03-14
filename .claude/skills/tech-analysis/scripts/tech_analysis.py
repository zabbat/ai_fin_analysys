"""
Technical analysis for a given stock ticker.

Usage:
    python tech_analysis.py "<ticker>"
    python tech_analysis.py "<market>:<ticker>"

Checks for existing 5y daily CSV data, downloads if missing,
computes technical indicators, and outputs a markdown report + chart.
"""

import sys
import os
import glob
from datetime import date

import pandas as pd
import numpy as np
import yfinance as yf
import mplfinance as mpf

# ---------------------------------------------------------------------------
# Project root & paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(
    os.path.dirname(
        os.path.dirname(
            os.path.dirname(
                os.path.dirname(os.path.abspath(__file__))
            )
        )
    )
)
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "output")

# ---------------------------------------------------------------------------
# Market suffixes
# ---------------------------------------------------------------------------
MARKET_SUFFIXES = {
    "NYSE": "", "NASDAQ": "",
    "LSE": ".L", "LON": ".L",
    "TSE": ".T", "TYO": ".T",
    "HKG": ".HK", "HKEX": ".HK",
    "SSE": ".SS", "SZSE": ".SZ",
    "ASX": ".AX", "TSX": ".TO",
    "FRA": ".F", "ETR": ".DE", "XETRA": ".DE",
    "EPA": ".PA", "AMS": ".AS",
    "BIT": ".MI", "BME": ".MC",
    "KRX": ".KS", "KOSDAQ": ".KQ",
    "NSE": ".NS", "BSE": ".BO",
    "JSE": ".JO", "SAU": ".SR",
    "NZX": ".NZ", "STO": ".ST",
    "HEL": ".HE", "CPH": ".CO",
    "OSL": ".OL", "WSE": ".WA",
    "IST": ".IS", "TAL": ".TL",
    "SGX": ".SI", "KLS": ".KL",
    "BKK": ".BK", "IDX": ".JK",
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
            sys.exit(1)
        return market, ticker, f"{ticker}{suffix}"
    symbol = raw.upper().strip()
    exchange = resolve_exchange(symbol)
    return exchange, symbol, symbol


def safe(symbol: str) -> str:
    return symbol.replace(".", "_")


# ---------------------------------------------------------------------------
# Data retrieval
# ---------------------------------------------------------------------------
def find_csv(exchange: str, ticker: str, symbol: str) -> str | None:
    out_dir = os.path.join(OUTPUT_DIR, exchange, ticker)
    pattern = os.path.join(out_dir, f"{safe(symbol)}_5y_daily_*.csv")
    matches = sorted(glob.glob(pattern), reverse=True)
    return matches[0] if matches else None


def download_data(exchange: str, ticker: str, symbol: str) -> str:
    print(f"Downloading 5y daily data for {symbol}...")
    data = yf.download(symbol, period="5y", progress=False)
    if data.empty:
        print(f"No data returned for {symbol}.", file=sys.stderr)
        sys.exit(1)
    if hasattr(data.columns, "levels") and len(data.columns.levels) > 1:
        data.columns = data.columns.get_level_values(0)
    out_dir = os.path.join(OUTPUT_DIR, exchange, ticker)
    os.makedirs(out_dir, exist_ok=True)
    today = date.today().strftime("%Y%m%d")
    path = os.path.join(out_dir, f"{safe(symbol)}_5y_daily_{today}.csv")
    data.to_csv(path)
    print(f"Saved {len(data)} rows to {path}")
    return path


def load_data(csv_path: str) -> pd.DataFrame:
    preview = pd.read_csv(csv_path, nrows=0)
    date_col = "Datetime" if "Datetime" in preview.columns else "Date"
    df = pd.read_csv(csv_path, parse_dates=[date_col], index_col=date_col)
    col_map = {c.lower(): c for c in df.columns}
    df = df.rename(columns={col_map[k]: k.capitalize() for k in ("open", "high", "low", "close", "volume") if k in col_map})
    df = df.sort_index()
    return df


# ---------------------------------------------------------------------------
# Technical indicators
# ---------------------------------------------------------------------------
def compute_sma(series: pd.Series, window: int) -> pd.Series:
    return series.rolling(window=window).mean()


def compute_ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def compute_rsi(series: pd.Series, period: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def compute_macd(series: pd.Series):
    ema12 = compute_ema(series, 12)
    ema26 = compute_ema(series, 26)
    macd_line = ema12 - ema26
    signal_line = compute_ema(macd_line, 9)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def compute_bollinger(series: pd.Series, window: int = 20, num_std: float = 2.0):
    middle = compute_sma(series, window)
    std = series.rolling(window=window).std()
    upper = middle + num_std * std
    lower = middle - num_std * std
    return upper, middle, lower


def find_support_resistance(df: pd.DataFrame, lookback: int = 252, window: int = 10, cluster_pct: float = 0.02):
    """Find support and resistance levels from local extrema."""
    recent = df.tail(lookback)
    highs = recent["High"].values
    lows = recent["Low"].values
    n = len(recent)

    resistance_levels = []
    support_levels = []

    for i in range(window, n - window):
        if highs[i] == max(highs[i - window:i + window + 1]):
            resistance_levels.append(highs[i])
        if lows[i] == min(lows[i - window:i + window + 1]):
            support_levels.append(lows[i])

    def cluster(levels):
        if not levels:
            return []
        levels = sorted(levels)
        clusters = []
        current = [levels[0]]
        for lv in levels[1:]:
            if (lv - current[0]) / current[0] <= cluster_pct:
                current.append(lv)
            else:
                clusters.append((np.mean(current), len(current)))
                current = [lv]
        clusters.append((np.mean(current), len(current)))
        clusters.sort(key=lambda x: -x[1])
        return [c[0] for c in clusters]

    return cluster(support_levels), cluster(resistance_levels)


def compute_obv(df: pd.DataFrame) -> pd.Series:
    direction = np.sign(df["Close"].diff())
    obv = (direction * df["Volume"]).fillna(0).cumsum()
    return obv


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------
def price_vs(label: str, value: float, price: float) -> dict:
    pct = (price - value) / value * 100
    signal = "Above" if price > value else "Below"
    return {"Indicator": label, "Value": f"{value:.2f}", "vs Price": f"{signal} ({pct:+.1f}%)"}


def generate_report(symbol: str, df: pd.DataFrame) -> str:
    close = df["Close"]
    last = close.iloc[-1]
    prev = close.iloc[-2]
    daily_chg = (last - prev) / prev * 100

    # MAs
    sma20 = compute_sma(close, 20).iloc[-1]
    sma50 = compute_sma(close, 50).iloc[-1]
    sma200 = compute_sma(close, 200).iloc[-1]
    ema12 = compute_ema(close, 12).iloc[-1]
    ema26 = compute_ema(close, 26).iloc[-1]

    # Golden/Death cross
    sma50_series = compute_sma(close, 50)
    sma200_series = compute_sma(close, 200)
    cross_diff = sma50_series - sma200_series
    cross_note = ""
    if len(cross_diff.dropna()) > 5:
        recent_diff = cross_diff.dropna().tail(5)
        if recent_diff.iloc[-1] > 0 and recent_diff.iloc[0] < 0:
            cross_note = "**Golden Cross** detected (SMA50 crossed above SMA200 recently)."
        elif recent_diff.iloc[-1] < 0 and recent_diff.iloc[0] > 0:
            cross_note = "**Death Cross** detected (SMA50 crossed below SMA200 recently)."

    # RSI
    rsi_series = compute_rsi(close)
    rsi_val = rsi_series.iloc[-1]
    rsi_prev = rsi_series.iloc[-6]
    rsi_signal = "Overbought" if rsi_val > 70 else ("Oversold" if rsi_val < 30 else "Neutral")
    rsi_trend = "Rising" if rsi_val > rsi_prev else "Falling"

    # MACD
    macd_line, signal_line, histogram = compute_macd(close)
    macd_val = macd_line.iloc[-1]
    sig_val = signal_line.iloc[-1]
    hist_val = histogram.iloc[-1]
    hist_prev = histogram.iloc[-2]
    if hist_val > 0 and hist_prev <= 0:
        macd_signal = "Bullish Crossover"
    elif hist_val < 0 and hist_prev >= 0:
        macd_signal = "Bearish Crossover"
    elif hist_val > 0:
        macd_signal = "Bullish"
    else:
        macd_signal = "Bearish"

    # Bollinger
    bb_upper, bb_middle, bb_lower = compute_bollinger(close)
    bbu = bb_upper.iloc[-1]
    bbm = bb_middle.iloc[-1]
    bbl = bb_lower.iloc[-1]
    bb_width = bbu - bbl
    pct_b = (last - bbl) / bb_width * 100 if bb_width > 0 else 50
    bb_width_prev = bb_upper.iloc[-21] - bb_lower.iloc[-21] if len(bb_upper) > 21 else bb_width
    squeeze = "Yes" if bb_width < bb_width_prev * 0.8 else "No"

    # Support / Resistance
    supports, resistances = find_support_resistance(df)
    sup_near = sorted([s for s in supports if s < last], reverse=True)[:3]
    res_near = sorted([r for r in resistances if r > last])[:3]

    # Volume
    vol = df["Volume"]
    vol_current = vol.iloc[-1]
    vol_avg20 = vol.tail(20).mean()
    vol_avg50 = vol.tail(50).mean()
    vol_ratio = vol_current / vol_avg20 if vol_avg20 > 0 else 1
    vol_recent = vol.tail(10).mean()
    vol_older = vol.tail(30).head(20).mean()
    vol_trend = "Increasing" if vol_recent > vol_older * 1.05 else ("Decreasing" if vol_recent < vol_older * 0.95 else "Stable")

    obv = compute_obv(df)
    obv_trend = "Rising" if obv.iloc[-1] > obv.iloc[-21] else "Falling"

    # Summary
    bullish = 0
    bearish = 0
    if last > sma50: bullish += 1
    else: bearish += 1
    if last > sma200: bullish += 1
    else: bearish += 1
    if rsi_val < 30: bullish += 1
    elif rsi_val > 70: bearish += 1
    if hist_val > 0: bullish += 1
    else: bearish += 1
    if last > bbm: bullish += 1
    else: bearish += 1

    if bullish >= 4:
        outlook = "Bullish"
        summary = f"{symbol} shows a bullish technical setup."
    elif bearish >= 4:
        outlook = "Bearish"
        summary = f"{symbol} shows a bearish technical setup."
    else:
        outlook = "Neutral"
        summary = f"{symbol} shows a mixed/neutral technical picture."

    reasons = []
    if last > sma200:
        reasons.append("trading above the 200-day SMA")
    else:
        reasons.append("trading below the 200-day SMA")
    if rsi_signal != "Neutral":
        reasons.append(f"RSI is {rsi_signal.lower()}")
    if "Crossover" in macd_signal:
        reasons.append(f"MACD shows a {macd_signal.lower()}")
    summary += " " + "Price is " + ", ".join(reasons) + "."

    today_str = date.today().strftime("%Y-%m-%d")

    # Build markdown
    lines = [
        f"# Technical Analysis: {symbol}",
        f"**Date:** {today_str}",
        f"**Last Close:** ${last:.2f} | **Change:** {daily_chg:+.2f}%",
        "",
        "## Summary",
        f"**Outlook: {outlook}**",
        "",
        summary,
        "",
    ]

    if cross_note:
        lines.append(cross_note)
        lines.append("")

    # Price & MAs
    lines.append("## Price & Moving Averages")
    lines.append("")
    lines.append("| Indicator | Value | vs Price |")
    lines.append("|-----------|-------|----------|")
    for row in [
        price_vs("SMA(20)", sma20, last),
        price_vs("SMA(50)", sma50, last),
        price_vs("SMA(200)", sma200, last),
        price_vs("EMA(12)", ema12, last),
        price_vs("EMA(26)", ema26, last),
    ]:
        lines.append(f"| {row['Indicator']} | {row['Value']} | {row['vs Price']} |")
    lines.append("")

    # RSI
    lines.append("## RSI (14)")
    lines.append("")
    lines.append(f"- **Current:** {rsi_val:.1f}")
    lines.append(f"- **Signal:** {rsi_signal}")
    lines.append(f"- **Trend:** {rsi_trend}")
    lines.append("")

    # MACD
    lines.append("## MACD")
    lines.append("")
    lines.append(f"- **MACD Line:** {macd_val:.4f}")
    lines.append(f"- **Signal Line:** {sig_val:.4f}")
    lines.append(f"- **Histogram:** {hist_val:.4f}")
    lines.append(f"- **Signal:** {macd_signal}")
    lines.append("")

    # Bollinger
    lines.append("## Bollinger Bands (20, 2)")
    lines.append("")
    lines.append(f"- **Upper:** {bbu:.2f}")
    lines.append(f"- **Middle:** {bbm:.2f}")
    lines.append(f"- **Lower:** {bbl:.2f}")
    lines.append(f"- **%B:** {pct_b:.1f}%")
    lines.append(f"- **Squeeze:** {squeeze}")
    lines.append("")

    # Support & Resistance
    lines.append("## Support & Resistance")
    lines.append("")
    lines.append("| Type | Price |")
    lines.append("|------|-------|")
    for r in reversed(res_near):
        lines.append(f"| Resistance | {r:.2f} |")
    lines.append(f"| **Current Price** | **{last:.2f}** |")
    for s in sup_near:
        lines.append(f"| Support | {s:.2f} |")
    lines.append("")

    # Volume
    lines.append("## Volume")
    lines.append("")
    lines.append(f"- **Current:** {vol_current:,.0f}")
    lines.append(f"- **20-day Avg:** {vol_avg20:,.0f}")
    lines.append(f"- **50-day Avg:** {vol_avg50:,.0f}")
    lines.append(f"- **vs Avg:** {vol_ratio:.2f}x")
    lines.append(f"- **Trend:** {vol_trend}")
    lines.append(f"- **OBV Trend:** {obv_trend}")
    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Chart generation
# ---------------------------------------------------------------------------
def generate_chart(symbol: str, df: pd.DataFrame, out_path: str):
    close = df["Close"]
    df_plot = df.tail(120).copy()

    sma20 = compute_sma(close, 20).reindex(df_plot.index)
    sma50 = compute_sma(close, 50).reindex(df_plot.index)
    sma200 = compute_sma(close, 200).reindex(df_plot.index)
    bb_upper, _, bb_lower = compute_bollinger(close)
    bb_upper = bb_upper.reindex(df_plot.index)
    bb_lower = bb_lower.reindex(df_plot.index)

    addplots = [
        mpf.make_addplot(sma20, color="blue", width=0.8, label="SMA20"),
        mpf.make_addplot(sma50, color="orange", width=1.0, label="SMA50"),
        mpf.make_addplot(sma200, color="red", width=1.2, label="SMA200"),
        mpf.make_addplot(bb_upper, color="gray", linestyle="dashed", width=0.5),
        mpf.make_addplot(bb_lower, color="gray", linestyle="dashed", width=0.5),
    ]

    # Support / resistance lines
    supports, resistances = find_support_resistance(df)
    last = close.iloc[-1]
    sup_near = sorted([s for s in supports if s < last], reverse=True)[:3]
    res_near = sorted([r for r in resistances if r > last])[:3]
    sr_levels = sup_near + res_near
    sr_colors = ["green"] * len(sup_near) + ["red"] * len(res_near)

    hlines_kwargs = {}
    if sr_levels:
        hlines_kwargs = dict(
            hlines=dict(
                hlines=sr_levels,
                colors=sr_colors,
                linestyle="dashed",
                linewidths=0.7,
            )
        )

    mpf.plot(
        df_plot,
        type="candle",
        style="charles",
        title=f"{symbol} – Technical Analysis",
        volume=True,
        addplot=addplots,
        savefig=dict(fname=out_path, dpi=150, bbox_inches="tight"),
        **hlines_kwargs,
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} [<market>:]<ticker>", file=sys.stderr)
        sys.exit(1)

    exchange, ticker, symbol = parse_ticker(sys.argv[1])

    # Find or download data
    csv_path = find_csv(exchange, ticker, symbol)
    if csv_path is None:
        csv_path = download_data(exchange, ticker, symbol)
    else:
        print(f"Using existing data: {csv_path}")

    df = load_data(csv_path)
    print(f"Loaded {len(df)} rows.")

    out_dir = os.path.join(OUTPUT_DIR, exchange, ticker)
    os.makedirs(out_dir, exist_ok=True)
    sym_safe = safe(symbol)

    # Generate report
    report = generate_report(symbol, df)
    md_path = os.path.join(out_dir, f"{sym_safe}-analysis.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"Report saved: {md_path}")

    # Generate chart
    png_path = os.path.join(out_dir, f"{sym_safe}-analysis.png")
    generate_chart(symbol, df, png_path)
    print(f"Chart saved: {png_path}")

    # Print report to stdout
    print()
    print(report)


if __name__ == "__main__":
    main()
