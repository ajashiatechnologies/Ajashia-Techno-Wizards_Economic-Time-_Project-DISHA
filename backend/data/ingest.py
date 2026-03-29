import sqlite3
import json
from datetime import datetime, timedelta
import random

DB_PATH = "db/market.db"

# Realistic seed data for 10 NSE stocks
STOCK_SEED = {
    "RELIANCE.NS": {
        "name": "Reliance Industries Ltd",
        "sector": "Energy",
        "base_price": 2850.0,
        "pe_ratio": 28.5,
        "market_cap": 1920000000000
    },
    "HDFCBANK.NS": {
        "name": "HDFC Bank Ltd",
        "sector": "Banking",
        "base_price": 1620.0,
        "pe_ratio": 18.2,
        "market_cap": 1230000000000
    },
    "INFY.NS": {
        "name": "Infosys Ltd",
        "sector": "IT",
        "base_price": 1750.0,
        "pe_ratio": 22.4,
        "market_cap": 730000000000
    },
    "TCS.NS": {
        "name": "Tata Consultancy Services",
        "sector": "IT",
        "base_price": 3900.0,
        "pe_ratio": 29.1,
        "market_cap": 1410000000000
    },
    "ICICIBANK.NS": {
        "name": "ICICI Bank Ltd",
        "sector": "Banking",
        "base_price": 1080.0,
        "pe_ratio": 17.8,
        "market_cap": 760000000000
    },
    "WIPRO.NS": {
        "name": "Wipro Ltd",
        "sector": "IT",
        "base_price": 480.0,
        "pe_ratio": 19.3,
        "market_cap": 250000000000
    },
    "SBIN.NS": {
        "name": "State Bank of India",
        "sector": "Banking",
        "base_price": 760.0,
        "pe_ratio": 10.2,
        "market_cap": 680000000000
    },
    "BAJFINANCE.NS": {
        "name": "Bajaj Finance Ltd",
        "sector": "NBFC",
        "base_price": 6800.0,
        "pe_ratio": 31.4,
        "market_cap": 410000000000
    },
    "LT.NS": {
        "name": "Larsen & Toubro Ltd",
        "sector": "Infrastructure",
        "base_price": 3200.0,
        "pe_ratio": 32.6,
        "market_cap": 450000000000
    },
    "AXISBANK.NS": {
        "name": "Axis Bank Ltd",
        "sector": "Banking",
        "base_price": 1050.0,
        "pe_ratio": 14.9,
        "market_cap": 325000000000
    }
}

def get_connection():
    return sqlite3.connect(DB_PATH)

def create_tables(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            date TEXT NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume INTEGER,
            UNIQUE(ticker, date)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_info (
            ticker TEXT PRIMARY KEY,
            company_name TEXT,
            sector TEXT,
            market_cap REAL,
            pe_ratio REAL,
            updated_at TEXT
        )
    """)
    conn.commit()
    print("✅ Tables created")

def generate_price_series(base_price, days=180):
    """Generate realistic OHLCV data using random walk"""
    prices = []
    price = base_price
    # Go back 'days' from today
    start_date = datetime.now() - timedelta(days=days)

    for i in range(days):
        date = start_date + timedelta(days=i)
        # Skip weekends
        if date.weekday() >= 5:
            continue

        # Random walk: ±1.5% daily movement
        change_pct = random.gauss(0.0003, 0.015)
        price = price * (1 + change_pct)

        open_p = price * random.uniform(0.995, 1.005)
        close_p = price * random.uniform(0.995, 1.005)
        high_p = max(open_p, close_p) * random.uniform(1.001, 1.015)
        low_p = min(open_p, close_p) * random.uniform(0.985, 0.999)
        volume = random.randint(1000000, 50000000)

        prices.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": round(open_p, 2),
            "high": round(high_p, 2),
            "low": round(low_p, 2),
            "close": round(close_p, 2),
            "volume": volume
        })
    return prices

def seed_prices(conn):
    print("\n📥 Seeding price data (6 months)...")
    for ticker, info in STOCK_SEED.items():
        prices = generate_price_series(info["base_price"], days=180)
        for p in prices:
            try:
                conn.execute("""
                    INSERT OR IGNORE INTO stock_prices
                    (ticker, date, open, high, low, close, volume)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker,
                    p["date"], p["open"], p["high"],
                    p["low"], p["close"], p["volume"]
                ))
            except Exception:
                continue
        conn.commit()
        print(f"  ✅ {ticker} ({info['name']}) — {len(prices)} days seeded")

def seed_info(conn):
    print("\n📊 Seeding company info...")
    for ticker, info in STOCK_SEED.items():
        conn.execute("""
            INSERT OR REPLACE INTO stock_info
            (ticker, company_name, sector, market_cap, pe_ratio, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            ticker,
            info["name"],
            info["sector"],
            info["market_cap"],
            info["pe_ratio"],
            datetime.now().isoformat()
        ))
    conn.commit()
    print(f"  ✅ {len(STOCK_SEED)} companies seeded")

def verify(conn):
    print("\n🔍 Verifying database...")
    cursor = conn.execute(
        "SELECT ticker, COUNT(*) as rows FROM stock_prices GROUP BY ticker"
    )
    for ticker, count in cursor.fetchall():
        print(f"  {ticker}: {count} days of data")

    cursor2 = conn.execute("SELECT COUNT(*) FROM stock_info")
    print(f"\n  Company records: {cursor2.fetchone()[0]}")
    print("\n✅ Database ready!")

if __name__ == "__main__":
    print("🚀 DISHA Data Pipeline starting...")
    random.seed(42)  # reproducible data
    conn = get_connection()
    create_tables(conn)
    seed_prices(conn)
    seed_info(conn)
    verify(conn)
    conn.close()
    print("\n🎯 Done! market.db is ready in db/ folder")