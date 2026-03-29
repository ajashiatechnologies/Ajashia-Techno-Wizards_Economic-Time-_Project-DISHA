import sqlite3
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from data.vectorstore import query_knowledge

load_dotenv()

DB_PATH = "db/market.db"

# Simulated bulk deal / insider trade data
# In production: fetched from NSE bulk deal CSV daily
BULK_DEALS = [
    {
        "ticker": "HDFCBANK.NS",
        "date": "2024-03-15",
        "entity": "Government of Singapore",
        "type": "BUY",
        "quantity": 5200000,
        "price": 1598.0,
        "value_cr": 830.96
    },
    {
        "ticker": "RELIANCE.NS",
        "date": "2024-03-10",
        "entity": "Promoter Group Entity",
        "type": "BUY",
        "quantity": 1800000,
        "price": 2820.0,
        "value_cr": 507.6
    },
    {
        "ticker": "INFY.NS",
        "date": "2024-03-08",
        "entity": "Oppenheimer Funds",
        "type": "SELL",
        "quantity": 3100000,
        "price": 1742.0,
        "value_cr": 539.02
    },
    {
        "ticker": "TCS.NS",
        "date": "2024-03-05",
        "entity": "Tata Sons (Promoter)",
        "type": "BUY",
        "quantity": 900000,
        "price": 3875.0,
        "value_cr": 348.75
    },
    {
        "ticker": "SBIN.NS",
        "date": "2024-03-15",
        "entity": "Govt of Singapore",
        "type": "BUY",
        "quantity": 23000000,
        "price": 748.0,
        "value_cr": 1720.4
    },
    {
        "ticker": "BAJFINANCE.NS",
        "date": "2024-03-12",
        "entity": "Bajaj Finserv (Promoter)",
        "type": "BUY",
        "quantity": 600000,
        "price": 6750.0,
        "value_cr": 405.0
    },
    {
        "ticker": "WIPRO.NS",
        "date": "2024-03-01",
        "entity": "Azim Premji Trust (Promoter)",
        "type": "SELL",
        "quantity": 4500000,
        "price": 475.0,
        "value_cr": 213.75
    },
    {
        "ticker": "AXISBANK.NS",
        "date": "2024-03-18",
        "entity": "Schroders Investment",
        "type": "BUY",
        "quantity": 7200000,
        "price": 1042.0,
        "value_cr": 750.24
    }
]

def get_recent_prices(ticker: str, days: int = 30) -> list:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("""
        SELECT date, open, high, low, close, volume
        FROM stock_prices
        WHERE ticker = ?
        ORDER BY date DESC
        LIMIT ?
    """, (ticker, days))
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "date": r[0], "open": r[1], "high": r[2],
            "low": r[3], "close": r[4], "volume": r[5]
        }
        for r in rows
    ]

def get_bulk_deals(ticker: str = None) -> list:
    if ticker:
        return [d for d in BULK_DEALS if d["ticker"] == ticker]
    return BULK_DEALS

def score_signal_strength(deals: list) -> dict:
    """Score signal strength from bulk deals"""
    if not deals:
        return {"score": 50, "label": "Neutral", "reason": "No recent bulk deals"}

    buy_value = sum(d["value_cr"] for d in deals if d["type"] == "BUY")
    sell_value = sum(d["value_cr"] for d in deals if d["type"] == "SELL")
    total = buy_value + sell_value

    if total == 0:
        return {"score": 50, "label": "Neutral", "reason": "No deal value data"}

    buy_ratio = buy_value / total

    if buy_ratio >= 0.7:
        score = 75 + int(buy_ratio * 20)
        label = "Bullish"
    elif buy_ratio >= 0.5:
        score = 55 + int(buy_ratio * 20)
        label = "Mildly Bullish"
    elif buy_ratio >= 0.3:
        score = 35 + int(buy_ratio * 20)
        label = "Mildly Bearish"
    else:
        score = int(buy_ratio * 40)
        label = "Bearish"

    return {
        "score": min(score, 95),
        "label": label,
        "buy_value_cr": round(buy_value, 2),
        "sell_value_cr": round(sell_value, 2),
        "reason": f"Buy/Sell ratio: {round(buy_ratio*100)}% buy activity"
    }

def run_signal_agent(ticker: str, query: str = "") -> dict:
    """Main signal agent function"""
    deals = get_bulk_deals(ticker)
    prices = get_recent_prices(ticker, 30)
    signal_score = score_signal_strength(deals)

    # Get RAG context
    rag_results = query_knowledge(
        query or f"bulk deals insider trades {ticker}",
        ticker=ticker,
        n_results=1
    )
    rag_context = ""
    if rag_results["documents"][0]:
        rag_context = rag_results["documents"][0][0][:500]

    # Price trend
    price_trend = "insufficient data"
    if len(prices) >= 5:
        recent_close = prices[0]["close"]
        older_close = prices[4]["close"]
        change_pct = ((recent_close - older_close) / older_close) * 100
        price_trend = f"{'+' if change_pct > 0 else ''}{round(change_pct, 2)}% over last 5 sessions"

    return {
        "agent": "signal",
        "ticker": ticker,
        "bulk_deals": deals[:3],
        "signal_strength": signal_score,
        "price_trend_5d": price_trend,
        "rag_context": rag_context,
        "data_points": len(deals)
    }

if __name__ == "__main__":
    result = run_signal_agent("HDFCBANK.NS", "insider buying activity")
    print(json.dumps(result, indent=2))