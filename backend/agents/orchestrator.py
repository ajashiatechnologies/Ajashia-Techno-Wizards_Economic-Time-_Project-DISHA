import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage

from agents.signal_agent import run_signal_agent
from agents.chart_agent import run_chart_agent
from agents.portfolio_agent import analyze_portfolio
from data.vectorstore import query_knowledge

load_dotenv()

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
    temperature=0.3
)

SYSTEM_PROMPT = """You are DISHA — an expert AI investment analyst covering both Indian (NSE/BSE) and US (NYSE/NASDAQ) markets.

You have access to real market data, technical indicators, bulk deal signals, live news sentiment, and company documents.

Your answers must be:
- Specific and data-driven (use actual numbers from the context provided)
- Cited (mention the source: NSE live price, Screener.in PE, ET Markets news, bulk deal date, technical indicator)
- Actionable (tell the investor what to watch or consider next)
- In simple language (avoid heavy jargon — many users are first-time investors)
- Comparative when asked about multiple stocks

Never give generic advice. Every response must reference specific data points.
For Indian stocks: prices are in INR (₹). For US stocks: prices are in USD ($).
Always add a brief risk disclaimer at the end."""

# US stock aliases
US_TICKER_MAP = {
    "apple": "AAPL", "aapl": "AAPL",
    "microsoft": "MSFT", "msft": "MSFT",
    "google": "GOOGL", "googl": "GOOGL", "alphabet": "GOOGL",
    "amazon": "AMZN", "amzn": "AMZN",
    "meta": "META", "facebook": "META",
    "nvidia": "NVDA", "nvda": "NVDA",
    "tesla": "TSLA", "tsla": "TSLA",
    "netflix": "NFLX", "nflx": "NFLX",
    "jpmorgan": "JPM", "jpm": "JPM",
    "walmart": "WMT", "wmt": "WMT",
    "berkshire": "BRK.B", "brk": "BRK.B",
    "visa": "V", "mastercard": "MA",
    "salesforce": "CRM", "crm": "CRM",
    "palantir": "PLTR", "pltr": "PLTR",
    "snowflake": "SNOW", "snow": "SNOW",
    "amd": "AMD", "intel": "INTC", "intc": "INTC",
    "qualcomm": "QCOM", "qcom": "QCOM",
}

def is_us_ticker(symbol: str) -> bool:
    """Check if a resolved symbol is a US stock"""
    return ".NS" not in symbol and len(symbol) <= 5 and symbol.isalpha() and \
        symbol not in ["LT", "ITC", "BEL", "PFC", "HAL", "PNB", "IOC",
                       "SRF", "MRF", "DCM", "HEG", "VIP", "ITI"]

def classify_intent(query: str) -> dict:
    """
    Classify intent + resolve ANY ticker mentioned
    Handles: Indian stocks, US stocks, company names, abbreviations
    """
    from data.nse_universe import resolve_ticker
    from data.on_demand import ensure_stock_data
    import sqlite3

    query_lower = query.lower()
    tickers_found = []
    is_us_query = False

    # 1. Check US stocks first
    for keyword, us_symbol in US_TICKER_MAP.items():
        if keyword in query_lower:
            tickers_found.append(us_symbol)
            is_us_query = True

    # 2. Check Indian stocks via resolver
    if not tickers_found:
        conn = sqlite3.connect("db/market.db")
        words = query_lower.split()

        for i in range(len(words)):
            # Try 2-word combinations first (higher priority)
            if i + 1 < len(words):
                phrase = words[i] + " " + words[i + 1]
                result = resolve_ticker(phrase, conn)
                if result["symbol"] and result["confidence"] in ("exact", "alias", "name_match"):
                    ticker = result["ticker"]
                    if ticker and ticker not in tickers_found:
                        tickers_found.append(ticker)

            # Try single words
            result = resolve_ticker(words[i], conn)
            if result["symbol"] and result["confidence"] in ("exact", "alias"):
                ticker = result["ticker"]
                if ticker and ticker not in tickers_found:
                    tickers_found.append(ticker)

        conn.close()

    # 3. Remove duplicates
    tickers_found = list(dict.fromkeys(tickers_found))

    # 4. Default fallback
    if not tickers_found:
        tickers_found = ["HDFCBANK.NS"]

    # 5. Ensure data exists for found tickers (fetch live if needed)
    for ticker in tickers_found[:2]:
        try:
            ensure_stock_data(ticker)
        except Exception:
            pass

    # 6. Intent classification
    needs_chart = any(w in query_lower for w in [
        "chart", "technical", "breakout", "rsi", "pattern",
        "price", "support", "resistance", "trend", "macd",
        "moving average", "sma", "ema", "bollinger"
    ])
    needs_signal = any(w in query_lower for w in [
        "insider", "bulk", "fii", "dii", "institutional",
        "promoter", "buying", "selling", "signal", "accumulation"
    ])
    needs_portfolio = any(w in query_lower for w in [
        "portfolio", "holding", "my stocks", "my investment",
        "pnl", "profit", "loss", "allocation", "diversif",
        "rebalance", "overweight", "underweight"
    ])
    needs_rag = any(w in query_lower for w in [
        "result", "earnings", "revenue", "management",
        "guidance", "quarter", "report", "said", "commentary",
        "annual", "declared", "announced", "forecast"
    ])
    needs_news = any(w in query_lower for w in [
        "news", "latest", "today", "recent", "what happened",
        "update", "headline", "buzz", "sentiment"
    ])
    needs_compare = any(w in query_lower for w in [
        "compare", "vs", "versus", "better", "which", "between"
    ])

    return {
        "tickers":         tickers_found,
        "primary":         tickers_found[0],
        "needs_chart":     needs_chart,
        "needs_signal":    needs_signal,
        "needs_portfolio": needs_portfolio,
        "needs_rag":       needs_rag or (
            not needs_chart and not needs_signal
            and not needs_portfolio and not needs_news
        ),
        "needs_news":      needs_news,
        "needs_compare":   needs_compare,
        "is_us_query":     is_us_query,
    }

def get_news_context(ticker: str) -> str:
    """Get live ET news for a ticker"""
    try:
        from data.news_fetch import get_live_news
        news = get_live_news(ticker, max_items=3)
        if not news:
            return ""
        lines = []
        for n in news:
            lines.append(
                f"[{n['sentiment']}] {n['title']} (Source: ET Markets)"
            )
        return "\n".join(lines)
    except Exception:
        return ""

def run_orchestrator(query: str, language: str = "en") -> str:
    """
    Main orchestrator — routes query to agents, fetches live data,
    synthesizes multi-source response via Groq LLM
    """
    intent = classify_intent(query)
    context_parts = []
    primary = intent["primary"]

    # ── Run relevant agents ──────────────────────────────────

    if intent["needs_signal"] and not intent["is_us_query"]:
        try:
            signal_data = run_signal_agent(primary, query)
            context_parts.append(
                f"SIGNAL INTELLIGENCE (NSE Bulk Deals & FII/DII):\n"
                f"{json.dumps(signal_data, indent=2)}"
            )
        except Exception:
            pass

    if intent["needs_chart"]:
        try:
            chart_data = run_chart_agent(primary, query)
            context_parts.append(
                f"TECHNICAL ANALYSIS:\n{json.dumps(chart_data, indent=2)}"
            )
        except Exception:
            pass

    if intent["needs_portfolio"]:
        try:
            portfolio_data = analyze_portfolio()
            context_parts.append(
                f"PORTFOLIO DATA:\n{json.dumps(portfolio_data, indent=2)}"
            )
        except Exception:
            pass

    if intent["needs_rag"] and not intent["is_us_query"]:
        try:
            rag_results = query_knowledge(query, ticker=primary, n_results=2)
            if rag_results["documents"][0]:
                rag_text = "\n\n".join(rag_results["documents"][0])
                context_parts.append(f"COMPANY DOCUMENTS:\n{rag_text}")
        except Exception:
            pass

    if intent["needs_news"] or intent["needs_rag"]:
        try:
            news_ctx = get_news_context(primary)
            if news_ctx:
                context_parts.append(f"LIVE ET MARKETS NEWS:\n{news_ctx}")
        except Exception:
            pass

    # ── For compare queries, get data for second ticker too ──
    if intent["needs_compare"] and len(intent["tickers"]) >= 2:
        second = intent["tickers"][1]
        try:
            chart2 = run_chart_agent(second, query)
            context_parts.append(
                f"TECHNICAL ANALYSIS ({second}):\n{json.dumps(chart2, indent=2)}"
            )
        except Exception:
            pass

    # ── Live price context ───────────────────────────────────
    try:
        import sqlite3
        conn = sqlite3.connect("db/market.db")
        cursor = conn.execute("""
            SELECT s.close, s.date, i.company_name, i.pe_ratio, i.sector
            FROM stock_prices s
            LEFT JOIN stock_info i ON s.ticker = i.ticker
            WHERE s.ticker = ?
            ORDER BY s.date DESC LIMIT 1
        """, (primary,))
        row = cursor.fetchone()
        conn.close()

        if row:
            currency = "$" if intent["is_us_query"] else "₹"
            context_parts.append(
                f"LIVE MARKET DATA:\n"
                f"Stock: {row[2] or primary}\n"
                f"Current Price: {currency}{row[0]:.2f} (as of {row[1]})\n"
                f"P/E Ratio: {row[3] or 'N/A'}\n"
                f"Sector: {row[4] or 'N/A'}\n"
                f"Data Source: NSE India API + Screener.in"
            )
    except Exception:
        pass

    # ── Language instruction ─────────────────────────────────
    lang_map = {
        "hi": "Respond entirely in Hindi (हिन्दी). Use financial terms naturally in Hindi.",
        "ta": "Respond entirely in Tamil (தமிழ்). Use financial terms naturally in Tamil.",
        "te": "Respond entirely in Telugu (తెలుగు). Use financial terms naturally in Telugu.",
        "mr": "Respond entirely in Marathi (मराठी). Use financial terms naturally in Marathi.",
        "gu": "Respond entirely in Gujarati (ગુજરાતી). Use financial terms naturally in Gujarati.",
        "bn": "Respond entirely in Bengali (বাংলা). Use financial terms naturally in Bengali.",
        "kn": "Respond entirely in Kannada (ಕನ್ನಡ). Use financial terms naturally in Kannada.",
        "ml": "Respond entirely in Malayalam (മലയാളം). Use financial terms naturally in Malayalam.",
        "en": "Respond in clear, simple English.",
    }
    lang_instruction = lang_map.get(language, lang_map["en"])

    context = "\n\n---\n\n".join(context_parts)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"""{lang_instruction}

User Question: {query}

Market Data & Intelligence Available:
{context}

Instructions:
- Reference specific numbers from the data above
- Cite your sources (NSE price, PE from Screener, ET news, technical indicator)
- If comparing stocks, use a structured comparison
- End with a 1-line risk disclaimer
""")
    ]

    response = llm.invoke(messages)
    return response.content

if __name__ == "__main__":
    print("Testing DISHA Orchestrator...\n")

    tests = [
        ("What is the DISHA score for HDFC Bank?", "en"),
        ("Compare Infosys vs Wipro", "en"),
        ("NVIDIA latest news", "en"),
        ("SBI technical analysis", "ta"),
    ]

    for query, lang in tests:
        print(f"\n{'='*50}")
        print(f"Query: {query} [{lang}]")
        print(f"{'='*50}")
        answer = run_orchestrator(query, lang)
        print(answer[:500] + "..." if len(answer) > 500 else answer)