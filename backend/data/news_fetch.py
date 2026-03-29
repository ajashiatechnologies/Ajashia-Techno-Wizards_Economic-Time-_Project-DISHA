import feedparser
import requests
from datetime import datetime

RSS_FEEDS = [
    "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms",
    "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "https://economictimes.indiatimes.com/markets/stocks/news/rssfeeds/22977381.cms",
]

TICKER_KEYWORDS = {
    "HDFCBANK.NS":   ["hdfc bank", "hdfcbank"],
    "RELIANCE.NS":   ["reliance", "mukesh ambani", "jio"],
    "INFY.NS":       ["infosys", "infy"],
    "TCS.NS":        ["tcs", "tata consultancy"],
    "ICICIBANK.NS":  ["icici bank", "icici"],
    "WIPRO.NS":      ["wipro"],
    "SBIN.NS":       ["sbi", "state bank"],
    "BAJFINANCE.NS": ["bajaj finance"],
    "LT.NS":         ["larsen", "l&t"],
    "AXISBANK.NS":   ["axis bank"],
    "ZOMATO.NS":     ["zomato"],
    "IRCTC.NS":      ["irctc"],
    "HAL.NS":        ["hal", "hindustan aeronautics"],
    "PAYTM.NS":      ["paytm", "one 97"],
    "TATAMOTORS.NS": ["tata motors"],
    "AAPL":          ["apple", "iphone", "tim cook"],
    "MSFT":          ["microsoft", "satya nadella"],
    "NVDA":          ["nvidia", "jensen huang"],
    "TSLA":          ["tesla", "elon musk"],
    "GOOGL":         ["google", "alphabet", "sundar pichai"],
}

POSITIVE_WORDS = [
    "growth", "profit", "surge", "rally", "beat", "record", "strong",
    "buy", "upgrade", "gains", "rises", "jumps", "outperform", "robust",
    "exceeds", "wins", "awarded", "launch", "expansion", "deal", "partnership"
]

NEGATIVE_WORDS = [
    "loss", "decline", "fall", "drop", "miss", "weak", "sell", "downgrade",
    "slump", "crash", "cut", "below", "concern", "risk", "warning",
    "penalty", "fine", "probe", "investigation", "fraud", "resign"
]

def score_sentiment(text: str) -> dict:
    text_lower = text.lower()
    pos = sum(1 for w in POSITIVE_WORDS if w in text_lower)
    neg = sum(1 for w in NEGATIVE_WORDS if w in text_lower)
    total = pos + neg

    if total == 0:
        score = 0.5
        label = "Neutral"
    else:
        score = round(pos / total, 2)
        if score > 0.6:
            label = "Positive"
        elif score < 0.4:
            label = "Negative"
        else:
            label = "Neutral"

    return {"score": score, "label": label, "pos": pos, "neg": neg}

def match_tickers(text: str) -> list:
    text_lower = text.lower()
    matched = []
    for ticker, keywords in TICKER_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            matched.append(ticker)
    return matched

def get_live_news(ticker: str = None, max_items: int = 15) -> list:
    all_items = []

    for url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:20]:
                title   = entry.get("title", "")
                summary = entry.get("summary", "")
                full    = title + " " + summary

                tickers   = match_tickers(full)
                sentiment = score_sentiment(full)

                if ticker and ticker not in tickers:
                    continue

                all_items.append({
                    "title":           title,
                    "summary":         summary[:300] + "..." if len(summary) > 300 else summary,
                    "published":       entry.get("published", ""),
                    "link":            entry.get("link", ""),
                    "tickers":         tickers,
                    "sentiment":       sentiment["label"],
                    "sentiment_score": sentiment["score"],
                })
        except Exception:
            continue

    # Sort by sentiment impact — negative news first (more actionable)
    all_items.sort(key=lambda x: x["sentiment_score"])
    return all_items[:max_items]

if __name__ == "__main__":
    print("📰 Live ET Markets News\n")
    news = get_live_news()
    for n in news[:8]:
        emoji = "🟢" if n["sentiment"] == "Positive" else "🔴" if n["sentiment"] == "Negative" else "🟡"
        print(f"{emoji} {n['title']}")
        print(f"   {n['sentiment']} | Tickers: {n['tickers'] or 'General market'}\n")