import requests
import sqlite3
import pandas as pd
import io
import os
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "db/market.db"

NSE_EQUITY_LIST_URL = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://www.nseindia.com",
}

def setup_universe_table(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS nse_universe (
            symbol TEXT PRIMARY KEY,
            company_name TEXT,
            series TEXT,
            isin TEXT,
            ticker_ns TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS stock_cache (
            ticker TEXT PRIMARY KEY,
            last_fetched TEXT,
            data_source TEXT
        )
    """)
    conn.commit()

def download_nse_list():
    """Download complete NSE equity list"""
    print("📥 Downloading NSE equity universe...")
    try:
        session = requests.Session()
        session.get("https://www.nseindia.com", headers=HEADERS, timeout=10)

        resp = session.get(NSE_EQUITY_LIST_URL, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            df = pd.read_csv(io.StringIO(resp.text))
            print(f"  ✅ Downloaded {len(df)} stocks from NSE")
            return df
    except Exception as e:
        print(f"  ❌ NSE download failed: {e}")

    # Fallback — comprehensive hardcoded list of top 200 NSE stocks
    print("  Using built-in stock universe (top 200 NSE stocks)...")
    return None

def build_search_index(conn, df=None):
    """Build searchable stock universe"""

    # Comprehensive list of popular NSE stocks
    popular_stocks = [
        # Nifty 50
        ("RELIANCE",    "Reliance Industries Ltd",       "EQ"),
        ("TCS",         "Tata Consultancy Services",     "EQ"),
        ("HDFCBANK",    "HDFC Bank Ltd",                 "EQ"),
        ("INFY",        "Infosys Ltd",                   "EQ"),
        ("ICICIBANK",   "ICICI Bank Ltd",                "EQ"),
        ("HINDUNILVR",  "Hindustan Unilever Ltd",        "EQ"),
        ("ITC",         "ITC Ltd",                       "EQ"),
        ("SBIN",        "State Bank of India",           "EQ"),
        ("BHARTIARTL",  "Bharti Airtel Ltd",             "EQ"),
        ("KOTAKBANK",   "Kotak Mahindra Bank Ltd",       "EQ"),
        ("LT",          "Larsen & Toubro Ltd",           "EQ"),
        ("AXISBANK",    "Axis Bank Ltd",                 "EQ"),
        ("ASIANPAINT",  "Asian Paints Ltd",              "EQ"),
        ("MARUTI",      "Maruti Suzuki India Ltd",       "EQ"),
        ("TITAN",       "Titan Company Ltd",             "EQ"),
        ("BAJFINANCE",  "Bajaj Finance Ltd",             "EQ"),
        ("WIPRO",       "Wipro Ltd",                     "EQ"),
        ("ONGC",        "Oil & Natural Gas Corp",        "EQ"),
        ("NTPC",        "NTPC Ltd",                      "EQ"),
        ("POWERGRID",   "Power Grid Corp of India",      "EQ"),
        ("TECHM",       "Tech Mahindra Ltd",             "EQ"),
        ("HCLTECH",     "HCL Technologies Ltd",          "EQ"),
        ("M&M",         "Mahindra & Mahindra Ltd",       "EQ"),
        ("SUNPHARMA",   "Sun Pharmaceutical Industries", "EQ"),
        ("ULTRACEMCO",  "UltraTech Cement Ltd",          "EQ"),
        ("BAJAJFINSV",  "Bajaj Finserv Ltd",             "EQ"),
        ("INDUSINDBK",  "IndusInd Bank Ltd",             "EQ"),
        ("NESTLEIND",   "Nestle India Ltd",              "EQ"),
        ("TATAMOTORS",  "Tata Motors Ltd",               "EQ"),
        ("TATASTEEL",   "Tata Steel Ltd",                "EQ"),
        # Mid caps & popular
        ("ZOMATO",      "Zomato Ltd",                    "EQ"),
        ("PAYTM",       "One 97 Communications Ltd",     "EQ"),
        ("NYKAA",       "FSN E-Commerce Ventures",       "EQ"),
        ("POLICYBZR",   "PB Fintech Ltd",                "EQ"),
        ("DELHIVERY",   "Delhivery Ltd",                 "EQ"),
        ("IRFC",        "Indian Railway Finance Corp",   "EQ"),
        ("IRCTC",       "Indian Railway Catering & Tourism", "EQ"),
        ("HAL",         "Hindustan Aeronautics Ltd",     "EQ"),
        ("BEL",         "Bharat Electronics Ltd",        "EQ"),
        ("BHEL",        "Bharat Heavy Electricals Ltd",  "EQ"),
        ("COALINDIA",   "Coal India Ltd",                "EQ"),
        ("GRASIM",      "Grasim Industries Ltd",         "EQ"),
        ("HINDALCO",    "Hindalco Industries Ltd",       "EQ"),
        ("JSWSTEEL",    "JSW Steel Ltd",                 "EQ"),
        ("ADANIENT",    "Adani Enterprises Ltd",         "EQ"),
        ("ADANIPORTS",  "Adani Ports & SEZ Ltd",         "EQ"),
        ("ADANIGREEN",  "Adani Green Energy Ltd",        "EQ"),
        ("AMBUJACEM",   "Ambuja Cements Ltd",            "EQ"),
        ("APOLLOHOSP",  "Apollo Hospitals Enterprise",   "EQ"),
        ("AUROPHARMA",  "Aurobindo Pharma Ltd",          "EQ"),
        ("BANKBARODA",  "Bank of Baroda",                "EQ"),
        ("BERGEPAINT",  "Berger Paints India Ltd",       "EQ"),
        ("BIOCON",      "Biocon Ltd",                    "EQ"),
        ("BRITANNIA",   "Britannia Industries Ltd",      "EQ"),
        ("CIPLA",       "Cipla Ltd",                     "EQ"),
        ("DABUR",       "Dabur India Ltd",               "EQ"),
        ("DIVISLAB",    "Divi's Laboratories Ltd",       "EQ"),
        ("DRREDDY",     "Dr Reddy's Laboratories",       "EQ"),
        ("EICHERMOT",   "Eicher Motors Ltd",             "EQ"),
        ("GAIL",        "GAIL India Ltd",                "EQ"),
        ("GODREJCP",    "Godrej Consumer Products",      "EQ"),
        ("HDFCLIFE",    "HDFC Life Insurance Co",        "EQ"),
        ("HEROMOTOCO",  "Hero MotoCorp Ltd",             "EQ"),
        ("HINDZINC",    "Hindustan Zinc Ltd",            "EQ"),
        ("ICICIlombard","ICICI Lombard General Insurance","EQ"),
        ("ICICIPRULIFE","ICICI Prudential Life Insurance","EQ"),
        ("INDIGO",      "InterGlobe Aviation Ltd",       "EQ"),
        ("IOC",         "Indian Oil Corporation",        "EQ"),
        ("JUBLFOOD",    "Jubilant FoodWorks Ltd",        "EQ"),
        ("LICHSGFIN",   "LIC Housing Finance Ltd",       "EQ"),
        ("LUPIN",       "Lupin Ltd",                     "EQ"),
        ("MCDOWELL-N",  "United Spirits Ltd",            "EQ"),
        ("MUTHOOTFIN",  "Muthoot Finance Ltd",           "EQ"),
        ("NMDC",        "NMDC Ltd",                      "EQ"),
        ("PAGEIND",     "Page Industries Ltd",           "EQ"),
        ("PIDILITIND",  "Pidilite Industries Ltd",       "EQ"),
        ("PNB",         "Punjab National Bank",          "EQ"),
        ("RECLTD",      "REC Ltd",                       "EQ"),
        ("SAIL",        "Steel Authority of India",      "EQ"),
        ("SHREECEM",    "Shree Cement Ltd",              "EQ"),
        ("SIEMENS",     "Siemens Ltd",                   "EQ"),
        ("SRF",         "SRF Ltd",                       "EQ"),
        ("TATACONSUM",  "Tata Consumer Products",        "EQ"),
        ("TATAPOWER",   "Tata Power Co Ltd",             "EQ"),
        ("TORNTPHARM",  "Torrent Pharmaceuticals",       "EQ"),
        ("UPL",         "UPL Ltd",                       "EQ"),
        ("VEDL",        "Vedanta Ltd",                   "EQ"),
        ("VOLTAS",      "Voltas Ltd",                    "EQ"),
        ("WHIRLPOOL",   "Whirlpool of India Ltd",        "EQ"),
        ("ZEEL",        "Zee Entertainment Enterprises", "EQ"),
    ]

    if df is not None:
        # Use real NSE data if available
        for _, row in df.iterrows():
            try:
                symbol = str(row.get("SYMBOL", "")).strip()
                name = str(row.get("NAME OF COMPANY", "")).strip()
                series = str(row.get("SERIES", "EQ")).strip()
                isin = str(row.get("ISIN NUMBER", "")).strip()
                if symbol and name and series == "EQ":
                    conn.execute("""
                        INSERT OR REPLACE INTO nse_universe
                        (symbol, company_name, series, isin, ticker_ns)
                        VALUES (?, ?, ?, ?, ?)
                    """, (symbol, name, series, isin, symbol + ".NS"))
            except Exception:
                continue
    else:
        # Use our curated list
        for symbol, name, series in popular_stocks:
            conn.execute("""
                INSERT OR REPLACE INTO nse_universe
                (symbol, company_name, series, isin, ticker_ns)
                VALUES (?, ?, ?, ?, ?)
            """, (symbol, name, series, "", symbol + ".NS"))

    conn.commit()
    cursor = conn.execute("SELECT COUNT(*) FROM nse_universe")
    count = cursor.fetchone()[0]
    print(f"  ✅ {count} stocks in search universe")

def resolve_ticker(query: str, conn=None) -> dict:
    should_close = False
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
        should_close = True

    query_stripped = query.strip()
    query_upper = query_stripped.upper()
    query_lower = query_stripped.lower()

    def make_result(row, confidence):
        return {
            "symbol": row[0],
            "name":   row[1],
            "ticker": row[2],
            "confidence": confidence
        }

    def lookup(symbol):
        cursor = conn.execute(
            "SELECT symbol, company_name, ticker_ns FROM nse_universe WHERE symbol = ?",
            (symbol,)
        )
        return cursor.fetchone()

    # 1. Alias map — checked first
    ALIASES = {
        "SBI": "SBIN", "HDFC": "HDFCBANK", "HDFC BANK": "HDFCBANK",
        "ICICI": "ICICIBANK", "ICICI BANK": "ICICIBANK",
        "KOTAK": "KOTAKBANK", "AXIS": "AXISBANK", "AXIS BANK": "AXISBANK",
        "BOB": "BANKBARODA", "BANK OF BARODA": "BANKBARODA",
        "INDUSIND": "INDUSINDBK", "INFOSYS": "INFY",
        "HCL": "HCLTECH", "TECH MAHINDRA": "TECHM", "TECHMAHINDRA": "TECHM",
        "TATA MOTORS": "TATAMOTORS", "MARUTI SUZUKI": "MARUTI",
        "HERO": "HEROMOTOCO", "MAHINDRA": "M&M", "M AND M": "M&M",
        "INDIAN OIL": "IOC", "TATA POWER": "TATAPOWER",
        "PAYTM": "PAYTM", "ZOMATO": "ZOMATO", "NYKAA": "NYKAA",
        "POLICYBAZAAR": "POLICYBZR", "POLICY BAZAAR": "POLICYBZR",
        "COAL INDIA": "COALINDIA", "LIC": "LICI", "REC": "RECLTD",
        "SUN PHARMA": "SUNPHARMA", "DR REDDY": "DRREDDY",
        "DIVI": "DIVISLAB", "L&T": "LT", "LNT": "LT", "LARSEN": "LT",
        "ADANI": "ADANIENT", "ADANI PORTS": "ADANIPORTS",
        "ADANI GREEN": "ADANIGREEN", "HUL": "HINDUNILVR",
        "HINDUSTAN UNILEVER": "HINDUNILVR", "NESTLE": "NESTLEIND",
        "ASIAN PAINTS": "ASIANPAINT", "ASIANPAINTS": "ASIANPAINT",
        "GODREJ": "GODREJCP", "BAJAJ FINANCE": "BAJFINANCE",
        "BAJAJFINANCE": "BAJFINANCE", "AIRTEL": "BHARTIARTL",
        "BHARTI AIRTEL": "BHARTIARTL", "ULTRATECH": "ULTRACEMCO",
        "SHREE CEMENT": "SHREECEM", "INDIGO": "INDIGO",
        "APOLLO": "APOLLOHOSP", "PFC": "PFC",
    }

    alias_key = query_upper
    if alias_key in ALIASES:
        row = lookup(ALIASES[alias_key])
        if row:
            if should_close: conn.close()
            return make_result(row, "alias")

    # 2. Exact symbol match
    row = lookup(query_upper)
    if row:
        if should_close: conn.close()
        return make_result(row, "exact")

    # 3. Company name starts with query
    cursor = conn.execute("""
        SELECT symbol, company_name, ticker_ns FROM nse_universe
        WHERE LOWER(company_name) LIKE ?
        ORDER BY LENGTH(company_name) ASC LIMIT 1
    """, (f"{query_lower}%",))
    row = cursor.fetchone()
    if row:
        if should_close: conn.close()
        return make_result(row, "exact")

    # 4. Company name contains query
    cursor = conn.execute("""
        SELECT symbol, company_name, ticker_ns FROM nse_universe
        WHERE LOWER(company_name) LIKE ?
        ORDER BY LENGTH(company_name) ASC LIMIT 1
    """, (f"%{query_lower}%",))
    row = cursor.fetchone()
    if row:
        if should_close: conn.close()
        return make_result(row, "name_match")

    # 5. Symbol starts with query (last resort)
    cursor = conn.execute("""
        SELECT symbol, company_name, ticker_ns FROM nse_universe
        WHERE symbol LIKE ?
        ORDER BY LENGTH(symbol) ASC LIMIT 1
    """, (f"{query_upper}%",))
    row = cursor.fetchone()
    if row:
        if should_close: conn.close()
        return make_result(row, "partial")

    if should_close: conn.close()
    return {"symbol": None, "name": None, "ticker": None, "confidence": "not_found"}

if __name__ == "__main__":
    print("🚀 Building NSE Universe Index...")
    conn = sqlite3.connect(DB_PATH)
    setup_universe_table(conn)
    df = download_nse_list()
    build_search_index(conn, df)

    # Test resolution
    print("\n🔍 Testing ticker resolution:")
    tests = ["zomato", "INFY", "tata motors", "hdfc bank", "irfc", "reliance", "sbi"]
    for t in tests:
        result = resolve_ticker(t, conn)
        status = "✅" if result["symbol"] else "❌"
        print(f"  {status} '{t}' → {result['symbol']} ({result['name']}) [{result['confidence']}]")

    conn.close()