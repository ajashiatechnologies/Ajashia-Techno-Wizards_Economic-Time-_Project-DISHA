import sqlite3
import json
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "db/market.db"

# Sample portfolio — in production user uploads CAMS statement
SAMPLE_PORTFOLIO = {
    "user": "Demo User",
    "holdings": [
        {"ticker": "HDFCBANK.NS", "shares": 50, "avg_buy_price": 1520.0},
        {"ticker": "INFY.NS",     "shares": 30, "avg_buy_price": 1680.0},
        {"ticker": "RELIANCE.NS", "shares": 20, "avg_buy_price": 2700.0},
        {"ticker": "TCS.NS",      "shares": 10, "avg_buy_price": 3750.0},
        {"ticker": "SBIN.NS",     "shares": 100,"avg_buy_price": 720.0}
    ]
}

def get_current_price(ticker: str) -> float:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute("""
        SELECT close FROM stock_prices
        WHERE ticker = ?
        ORDER BY date DESC LIMIT 1
    """, (ticker,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 0

def get_sector(ticker: str) -> str:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute(
        "SELECT sector FROM stock_info WHERE ticker = ?", (ticker,)
    )
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else "Unknown"

def analyze_portfolio(portfolio: dict = None) -> dict:
    holdings = (portfolio or SAMPLE_PORTFOLIO)["holdings"]

    total_invested = 0
    current_value = 0
    sector_exposure = {}
    holding_details = []

    for h in holdings:
        ticker = h["ticker"]
        shares = h["shares"]
        avg_price = h["avg_buy_price"]
        current_price = get_current_price(ticker)

        invested = shares * avg_price
        current = shares * current_price
        pnl = current - invested
        pnl_pct = round((pnl / invested) * 100, 2) if invested > 0 else 0

        sector = get_sector(ticker)
        sector_exposure[sector] = sector_exposure.get(sector, 0) + current

        total_invested += invested
        current_value += current

        holding_details.append({
            "ticker": ticker,
            "shares": shares,
            "avg_buy_price": avg_price,
            "current_price": round(current_price, 2),
            "invested": round(invested, 2),
            "current_value": round(current, 2),
            "pnl": round(pnl, 2),
            "pnl_pct": pnl_pct,
            "sector": sector
        })

    total_pnl = current_value - total_invested
    total_pnl_pct = round((total_pnl / total_invested) * 100, 2) if total_invested > 0 else 0

    # Sector concentration
    sector_pct = {
        s: round((v / current_value) * 100, 2)
        for s, v in sector_exposure.items()
    } if current_value > 0 else {}

    # Detect over-concentration
    warnings = []
    for sector, pct in sector_pct.items():
        if pct > 50:
            warnings.append(
                f"⚠️ High concentration: {pct}% in {sector} sector"
            )

    # Top performer and laggard
    sorted_holdings = sorted(holding_details, key=lambda x: x["pnl_pct"])
    top = sorted_holdings[-1] if sorted_holdings else None
    bottom = sorted_holdings[0] if sorted_holdings else None

    return {
        "agent": "portfolio",
        "summary": {
            "total_invested": round(total_invested, 2),
            "current_value": round(current_value, 2),
            "total_pnl": round(total_pnl, 2),
            "total_pnl_pct": total_pnl_pct,
            "num_holdings": len(holdings)
        },
        "holdings": holding_details,
        "sector_allocation": sector_pct,
        "warnings": warnings,
        "top_performer": top,
        "worst_performer": bottom
    }

if __name__ == "__main__":
    result = analyze_portfolio()
    print(json.dumps(result, indent=2))