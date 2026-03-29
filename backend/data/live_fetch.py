import sqlite3
import requests
import pandas as pd
from datetime import datetime, timedelta
import time
import json

DB_PATH = "db/market.db"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://finance.yahoo.com",
}

TICKERS = {
    "RELIANCE.NS":   "RELIANCE",
    "HDFCBANK.NS":   "HDFCBANK",
    "INFY.NS":       "INFY",
    "TCS.NS":        "TCS",
    "ICICIBANK.NS":  "ICICIBANK",
    "WIPRO.NS":      "WIPRO",
    "SBIN.NS":       "SBIN",
    "BAJFINANCE.NS": "BAJFINANCE",
    "LT.NS":         "LT",
    "AXISBANK.NS":   "AXISBANK",
}

def fetch_nse_quote(symbol: str) -> dict:
    """Fetch current quote from NSE India"""
    try:
        session = requests.Session()
        # First hit NSE homepage to get cookies
        session.get("https://www.nseindia.com", headers=HEADERS, timeout=10)
        time.sleep(1)

        url = f"https://www.nseindia.com/api/quote-equity?symbol={symbol}"
        resp = session.get(url, headers=HEADERS, timeout=10)

        if resp.status_code == 200:
            data = resp.json()
            price_info = data.get("priceInfo", {})
            return {
                "symbol": symbol,
                "last_price": price_info.get("lastPrice", 0),
                "open": price_info.get("open", 0),
                "high": price_info.get("intraDayHighLow", {}).get("max", 0),
                "low": price_info.get("intraDayHighLow", {}).get("min", 0),
                "prev_close": price_info.get("previousClose", 0),
                "change_pct": price_info.get("pChange", 0),
                "volume": data.get("marketDeptOrderBook", {}).get("tradeInfo", {}).get("totalTradedVolume", 0)
            }
    except Exception as e:
        print(f"  NSE fetch failed for {symbol}: {e}")
    return {}

def fetch_via_stooq(nse_ticker: str) -> pd.DataFrame:
    """
    Stooq.com — free, no auth, works from India
    Returns OHLCV DataFrame
    """
    # Stooq uses different symbol format
    symbol = nse_ticker.replace(".NS", ".NS").lower()
    # Convert to stooq format: RELIANCE.NS -> reliance.ns
    stooq_symbol = nse_ticker.lower().replace(".ns", ".ns")

    url = f"https://stooq.com/q/d/l/?s={stooq_symbol}&i=d"
    try:
        df = pd.read_csv(url)
        if df.empty or "Close" not in df.columns:
            return pd.DataFrame()
        df.columns = [c.lower() for c in df.columns]
        df = df.rename(columns={"vol": "volume"})
        df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
        df = df.sort_values("date")
        # Last 6 months
        cutoff = (datetime.now() - timedelta(days=180)).strftime("%Y-%m-%d")
        df = df[df["date"] >= cutoff]
        return df
    except Exception as e:
        print(f"  Stooq failed for {stooq_symbol}: {e}")
        return pd.DataFrame()

def update_prices_live():
    """Try to fetch real prices, fall back to existing data if fails"""
    conn = sqlite3.connect(DB_PATH)
    print("\n📡 Fetching LIVE price data from Stooq...")

    success_count = 0
    for ns_ticker, nse_symbol in TICKERS.items():
        print(f"  Fetching {ns_ticker}...", end=" ")
        df = fetch_via_stooq(ns_ticker)

        if df.empty:
            print("❌ failed — keeping existing data")
            continue

        inserted = 0
        for _, row in df.iterrows():
            try:
                conn.execute("""
                    INSERT OR REPLACE INTO stock_prices
                    (ticker, date, open, high, low, close, volume)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ns_ticker,
                    row["date"],
                    float(row["open"]),
                    float(row["high"]),
                    float(row["low"]),
                    float(row["close"]),
                    int(row.get("volume", 0))
                ))
                inserted += 1
            except Exception:
                continue

        conn.commit()
        print(f"✅ {inserted} real days inserted")
        success_count += 1
        time.sleep(0.5)  # be polite to stooq

    conn.close()
    print(f"\n  {success_count}/{len(TICKERS)} stocks updated with real data")
    return success_count

def verify_data_quality():
    """Show what data we have and its source"""
    conn = sqlite3.connect(DB_PATH)
    print("\n🔍 Data quality check:")
    cursor = conn.execute("""
        SELECT ticker,
               COUNT(*) as days,
               MIN(date) as from_date,
               MAX(date) as to_date,
               AVG(close) as avg_price
        FROM stock_prices
        GROUP BY ticker
        ORDER BY ticker
    """)
    for row in cursor.fetchall():
        print(f"  {row[0]}: {row[1]} days | {row[2]} → {row[3]} | avg ₹{round(row[4], 2)}")
    conn.close()

if __name__ == "__main__":
    print("🚀 DISHA Live Data Fetcher")
    updated = update_prices_live()
    verify_data_quality()

    if updated == 0:
        print("\n⚠️  All live fetches failed — simulated data still in DB")
        print("   This is fine for demo — the AI analysis works on any price data")
    else:
        print(f"\n✅ {updated} stocks now have REAL market data!")