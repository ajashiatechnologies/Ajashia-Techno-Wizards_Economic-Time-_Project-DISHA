import sqlite3

DB_PATH = "db/market.db"

# Stocks that NSE CSV misses or lists differently
MISSING_STOCKS = [
    ("ZOMATO",      "Zomato Limited",                    "EQ", "ZOMATO.NS"),
    ("TATAMOTORS",  "Tata Motors Limited",               "EQ", "TATAMOTORS.NS"),
    ("PAYTM",       "One 97 Communications Limited",     "EQ", "PAYTM.NS"),
    ("NYKAA",       "FSN E-Commerce Ventures Limited",   "EQ", "NYKAA.NS"),
    ("DELHIVERY",   "Delhivery Limited",                 "EQ", "DELHIVERY.NS"),
    ("POLICYBZR",   "PB Fintech Limited",                "EQ", "POLICYBZR.NS"),
    ("ADANIGREEN",  "Adani Green Energy Limited",        "EQ", "ADANIGREEN.NS"),
    ("ADANIENT",    "Adani Enterprises Limited",         "EQ", "ADANIENT.NS"),
    ("ADANIPORTS",  "Adani Ports and SEZ Limited",       "EQ", "ADANIPORTS.NS"),
    ("LICI",        "Life Insurance Corporation of India","EQ","LICI.NS"),
    ("IRCTC",       "Indian Railway Catering and Tourism","EQ","IRCTC.NS"),
    ("HAL",         "Hindustan Aeronautics Limited",     "EQ", "HAL.NS"),
    ("BEL",         "Bharat Electronics Limited",        "EQ", "BEL.NS"),
    ("RECLTD",      "REC Limited",                       "EQ", "RECLTD.NS"),
    ("PFC",         "Power Finance Corporation Limited", "EQ", "PFC.NS"),
    ("IRFC",        "Indian Railway Finance Corporation","EQ", "IRFC.NS"),
]

conn = sqlite3.connect(DB_PATH)
for symbol, name, series, ticker_ns in MISSING_STOCKS:
    conn.execute("""
        INSERT OR REPLACE INTO nse_universe
        (symbol, company_name, series, isin, ticker_ns)
        VALUES (?, ?, ?, ?, ?)
    """, (symbol, name, series, "", ticker_ns))

conn.commit()
print(f"✅ Inserted {len(MISSING_STOCKS)} missing stocks")

# Verify zomato
row = conn.execute(
    "SELECT symbol, company_name FROM nse_universe WHERE symbol = 'ZOMATO'"
).fetchone()
print(f"Zomato check: {row}")
conn.close()