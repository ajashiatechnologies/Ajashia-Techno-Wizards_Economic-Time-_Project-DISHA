from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import os
import sys
import sqlite3

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

app = FastAPI(
    title="DISHA API",
    description="Data-driven Investment Signal & Holdings Adviser — Indian & US Markets",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Request models ───────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message:  str
    language: str = "en"

class ScoreRequest(BaseModel):
    ticker:   str
    language: str = "en"

class PortfolioHolding(BaseModel):
    ticker:        str
    shares:        float
    avg_buy_price: float

class PortfolioRequest(BaseModel):
    holdings: list[PortfolioHolding]

# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "product":         "DISHA",
        "version":         "2.0.0",
        "tagline":         "Your AI investment compass — India & US markets",
        "status":          "running",
        "groq_key_loaded": bool(os.getenv("GROQ_API_KEY")),
        "finnhub_loaded":  bool(os.getenv("FINNHUB_KEY")),
        "markets_covered": ["NSE", "BSE", "NYSE", "NASDAQ"],
    }

@app.get("/health")
def health():
    return {"status": "ok"}

# ── Stock search ─────────────────────────────────────────────────────────────

@app.get("/api/search")
def search_stocks(q: str = Query(..., min_length=1)):
    """Search any stock — 2250+ NSE + popular US stocks"""
    conn    = sqlite3.connect("db/market.db")
    q_upper = q.strip().upper()
    q_lower = q.strip().lower()

    cursor = conn.execute("""
        SELECT symbol, company_name, ticker_ns
        FROM nse_universe
        WHERE symbol LIKE ? OR LOWER(company_name) LIKE ?
        ORDER BY
            CASE WHEN symbol = ?       THEN 0
                 WHEN symbol LIKE ?    THEN 1
                 ELSE 2 END,
            LENGTH(company_name)
        LIMIT 8
    """, (f"%{q_upper}%", f"%{q_lower}%", q_upper, f"{q_upper}%"))

    results = [
        {"symbol": r[0], "name": r[1], "ticker": r[2], "market": "NSE"}
        for r in cursor.fetchall()
    ]
    conn.close()

    US_STOCKS = {
        "AAPL": "Apple Inc",             "MSFT": "Microsoft Corporation",
        "GOOGL": "Alphabet Inc",          "AMZN": "Amazon.com Inc",
        "META": "Meta Platforms Inc",     "NVDA": "NVIDIA Corporation",
        "TSLA": "Tesla Inc",              "NFLX": "Netflix Inc",
        "JPM": "JPMorgan Chase & Co",    "V": "Visa Inc",
        "WMT": "Walmart Inc",            "AMD": "Advanced Micro Devices",
        "INTC": "Intel Corporation",     "CRM": "Salesforce Inc",
        "PLTR": "Palantir Technologies", "SNOW": "Snowflake Inc",
    }
    for symbol, name in US_STOCKS.items():
        if q_upper in symbol or q_lower in name.lower():
            results.append({
                "symbol": symbol, "name": name,
                "ticker": symbol, "market": "NASDAQ/NYSE"
            })

    return {"results": results[:10], "query": q}

# ── Stock info (with real 1d change + 52w) ───────────────────────────────────

@app.get("/api/stock/{symbol}")
def get_stock_info(symbol: str):
    """
    Full stock info for any symbol.
    Returns real 1-day % change from NSE + 52-week high/low.
    Removes misleading simulated 30-day change.
    """
    from data.on_demand import ensure_stock_data
    from data.nse_universe import resolve_ticker

    conn     = sqlite3.connect("db/market.db")
    resolved = resolve_ticker(symbol, conn)
    conn.close()

    ticker = resolved["ticker"] or (symbol.upper() + ".NS")
    result = ensure_stock_data(ticker)

    conn = sqlite3.connect("db/market.db")

    info = conn.execute("""
        SELECT company_name, sector, market_cap, pe_ratio,
               change_1d, week52_high, week52_low
        FROM stock_info WHERE ticker = ?
    """, (ticker,)).fetchone()

    latest = conn.execute("""
        SELECT date, close FROM stock_prices
        WHERE ticker = ? ORDER BY date DESC LIMIT 1
    """, (ticker,)).fetchone()

    conn.close()

    return {
        "ticker":        ticker,
        "symbol":        resolved["symbol"] or symbol.upper(),
        "company_name":  info[0] if info else symbol.upper(),
        "sector":        info[1] if info else "Unknown",
        "pe_ratio":      info[3] if info else None,
        "current_price": latest[1] if latest else 0,
        "change_1d":     info[4] if info else None,   # Real NSE 1-day change
        "week52_high":   info[5] if info else None,   # Real 52-week high
        "week52_low":    info[6] if info else None,   # Real 52-week low
        "data_date":     latest[0] if latest else None,
        "data_status":   result["status"],
        "is_live":       result.get("status") == "live",
        "source":        result.get("source", "unknown"),
    }

@app.get("/api/stocks")
def get_all_stocks():
    """List all stocks in the database"""
    conn   = sqlite3.connect("db/market.db")
    cursor = conn.execute(
        "SELECT ticker, company_name, sector, pe_ratio FROM stock_info ORDER BY company_name"
    )
    rows = cursor.fetchall()
    conn.close()
    return {
        "stocks": [
            {"ticker": r[0], "name": r[1], "sector": r[2], "pe_ratio": r[3]}
            for r in rows
        ],
        "count": len(rows)
    }

# ── Price history ────────────────────────────────────────────────────────────

@app.get("/api/price/{ticker}")
def get_price(ticker: str, days: int = 90):
    """OHLCV history — auto-fetches if not cached"""
    from data.on_demand import ensure_stock_data

    US = {"AAPL","MSFT","GOOGL","AMZN","META","NVDA","TSLA","NFLX","JPM","V",
          "WMT","AMD","INTC","CRM","PLTR","SNOW","NFLX"}

    t = ticker.upper()
    if ".NS" not in t and t not in US:
        t = t + ".NS"

    ensure_stock_data(t)

    conn   = sqlite3.connect("db/market.db")
    cursor = conn.execute("""
        SELECT date, open, high, low, close, volume
        FROM stock_prices WHERE ticker = ?
        ORDER BY date ASC
    """, (t,))
    rows = cursor.fetchall()
    conn.close()

    prices = [
        {"date": r[0], "open": r[1], "high": r[2],
         "low": r[3], "close": r[4], "volume": r[5]}
        for r in rows
    ][-days:]

    return {"ticker": t, "days": len(prices), "prices": prices}

# ── DISHA Score ──────────────────────────────────────────────────────────────

@app.post("/api/score")
def get_score(req: ScoreRequest):
    """DISHA Score with VaaniLayer explanation"""
    try:
        from bharat_score import get_disha_score
        from data.on_demand import ensure_stock_data

        ticker = req.ticker.upper()
        if ".NS" not in ticker and len(ticker) <= 6:
            ticker += ".NS"

        ensure_stock_data(ticker)
        result = get_disha_score(ticker, req.language)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Chat ─────────────────────────────────────────────────────────────────────

@app.post("/api/chat")
def chat(req: ChatRequest):
    """Multi-agent chat — Indian + US stocks, portfolio, news"""
    try:
        from agents.orchestrator import run_orchestrator
        response = run_orchestrator(req.message, req.language)
        return {"response": response, "language": req.language}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Signals ──────────────────────────────────────────────────────────────────

@app.get("/api/signals")
def get_signals(ticker: str = None):
    """Bulk deal signals — optionally filtered by ticker"""
    from agents.signal_agent import BULK_DEALS
    deals = BULK_DEALS
    if ticker:
        t     = ticker.upper()
        t     = t if ".NS" in t else t + ".NS"
        deals = [d for d in deals if d["ticker"] == t]
    return {"signals": deals, "count": len(deals)}

# ── News ─────────────────────────────────────────────────────────────────────

@app.get("/api/news")
def get_news(ticker: str = None):
    """Live ET Markets news with sentiment"""
    try:
        from data.news_fetch import get_live_news
        news = get_live_news(ticker, max_items=15)
        return {"news": news, "ticker": ticker, "count": len(news), "source": "ET Markets RSS"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ── Portfolio ────────────────────────────────────────────────────────────────

@app.get("/api/portfolio")
def get_portfolio():
    """Demo portfolio analysis"""
    from agents.portfolio_agent import analyze_portfolio
    return analyze_portfolio()

@app.post("/api/portfolio/custom")
def analyze_custom_portfolio(req: PortfolioRequest):
    """Analyze user-submitted portfolio"""
    from agents.portfolio_agent import analyze_portfolio
    from data.on_demand import ensure_stock_data

    custom = {
        "user": "Custom Portfolio",
        "holdings": [
            {
                "ticker": h.ticker.upper() + (
                    ".NS" if ".NS" not in h.ticker.upper() else ""
                ),
                "shares":        h.shares,
                "avg_buy_price": h.avg_buy_price
            }
            for h in req.holdings
        ]
    }
    for h in custom["holdings"]:
        try:
            ensure_stock_data(h["ticker"])
        except Exception:
            pass

    return analyze_portfolio(custom)

# ── Compare ──────────────────────────────────────────────────────────────────

@app.get("/api/compare")
def compare_stocks(tickers: str):
    """
    Compare multiple stocks side by side.
    ?tickers=HDFCBANK,ICICIBANK,AXISBANK
    """
    from bharat_score import compute_disha_score
    from data.on_demand import ensure_stock_data

    results = []
    for t in tickers.split(",")[:4]:
        ticker = t.strip().upper()
        ticker = ticker if ".NS" in ticker else ticker + ".NS"
        try:
            ensure_stock_data(ticker)
            score = compute_disha_score(ticker)
            results.append(score)
        except Exception as e:
            results.append({"ticker": ticker, "error": str(e)})

    return {"comparison": results, "count": len(results)}