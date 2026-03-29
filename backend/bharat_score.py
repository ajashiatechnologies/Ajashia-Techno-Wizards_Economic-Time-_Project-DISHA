import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage

from agents.signal_agent import run_signal_agent
from agents.chart_agent import run_chart_agent
from agents.portfolio_agent import get_current_price

load_dotenv()

llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"),
    temperature=0.2
)

# VaaniLayer — 9 language prompts
VAANI_PROMPTS = {
    "en": "Explain this stock score in simple English for a retail investor.",
    "hi": "इस स्टॉक स्कोर को एक सामान्य निवेशक के लिए सरल हिन्दी में समझाएं।",
    "ta": "இந்த பங்கு மதிப்பெண்ணை ஒரு சாதாரண முதலீட்டாளருக்கு எளிய தமிழில் விளக்கவும்.",
    "te": "ఈ స్టాక్ స్కోర్‌ను సాధారణ పెట్టుబడిదారుకు సులభమైన తెలుగులో వివరించండి.",
    "mr": "हा स्टॉक स्कोर एका सामान्य गुंतवणूकदारासाठी सोप्या मराठीत समजावून सांगा.",
    "gu": "આ સ્ટૉક સ્કોર એક સામાન્ય રોકાણકાર માટે સરળ ગુજરાતીમાં સમજાવો.",
    "bn": "এই স্টক স্কোরটি একজন সাধারণ বিনিয়োগকারীর জন্য সহজ বাংলায় ব্যাখ্যা করুন।",
    "kn": "ಈ ಸ್ಟಾಕ್ ಸ್ಕೋರ್ ಅನ್ನು ಸಾಮಾನ್ಯ ಹೂಡಿಕೆದಾರರಿಗೆ ಸರಳ ಕನ್ನಡದಲ್ಲಿ ವಿವರಿಸಿ.",
    "ml": "ഈ സ്റ്റോക്ക് സ്കോർ ഒരു സാധാരണ നിക്ഷേപകന് ലളിതമായ മലയാളത്തിൽ വിശദീകരിക്കുക.",
}

LANGUAGE_NAMES = {
    "en": "English", "hi": "Hindi", "ta": "Tamil",
    "te": "Telugu", "mr": "Marathi", "gu": "Gujarati",
    "bn": "Bengali", "kn": "Kannada", "ml": "Malayalam"
}

def compute_disha_score(ticker: str) -> dict:
    """Compute weighted DISHA Score from all agent outputs"""

    # Get all agent data
    signal_data = run_signal_agent(ticker)
    chart_data = run_chart_agent(ticker)

    # Extract component scores
    signal_score = signal_data.get("signal_strength", {}).get("score", 50)
    technical_score = chart_data.get("technical_score", 50)

    # Fundamental score from PE ratio (stored in seed data)
    import sqlite3
    conn = sqlite3.connect("db/market.db")
    cursor = conn.execute(
        "SELECT pe_ratio FROM stock_info WHERE ticker = ?", (ticker,)
    )
    row = cursor.fetchone()
    conn.close()
    pe = row[0] if row else 25

    # PE scoring: lower PE = better value
    if pe <= 0:
        fundamental_score = 50
    elif pe < 15:
        fundamental_score = 85
    elif pe < 25:
        fundamental_score = 70
    elif pe < 35:
        fundamental_score = 55
    else:
        fundamental_score = 40

    # Momentum score from 30d price change
    change_30d = chart_data.get("change_30d_pct", 0)
    if change_30d > 10:
        momentum_score = 85
    elif change_30d > 5:
        momentum_score = 75
    elif change_30d > 0:
        momentum_score = 62
    elif change_30d > -5:
        momentum_score = 45
    else:
        momentum_score = 30

    # Weighted fusion — this is the DISHA Score formula
    weights = {
        "signal":      0.30,   # Smart money / insider activity
        "technical":   0.25,   # Chart patterns and indicators
        "fundamental": 0.25,   # Valuation (PE ratio)
        "momentum":    0.20,   # Price momentum
    }

    disha_score = round(
        signal_score      * weights["signal"] +
        technical_score   * weights["technical"] +
        fundamental_score * weights["fundamental"] +
        momentum_score    * weights["momentum"]
    )

    # Score label
    if disha_score >= 75:
        label = "Strong Buy"
        color = "green"
    elif disha_score >= 60:
        label = "Positive"
        color = "teal"
    elif disha_score >= 45:
        label = "Neutral"
        color = "amber"
    elif disha_score >= 30:
        label = "Caution"
        color = "orange"
    else:
        label = "Avoid"
        color = "red"

    # Build factors list for explanation
    factors = []

    # Positive factors
    if signal_score >= 70:
        deal = signal_data.get("bulk_deals", [{}])[0] if signal_data.get("bulk_deals") else {}
        entity = deal.get("entity", "Institutional investor")
        val = deal.get("value_cr", 0)
        factors.append({
            "type": "positive",
            "label": "Smart money buying",
            "detail": f"{entity} bought ₹{val}cr worth of shares",
            "score_contribution": f"+{round(signal_score * weights['signal'])}"
        })
    elif signal_score < 40:
        factors.append({
            "type": "negative",
            "label": "Institutional selling",
            "detail": signal_data.get("signal_strength", {}).get("reason", ""),
            "score_contribution": f"-{round((50 - signal_score) * weights['signal'])}"
        })

    if chart_data.get("indicators", {}).get("macd", {}).get("signal") == "bullish":
        factors.append({
            "type": "positive",
            "label": "Bullish MACD",
            "detail": f"MACD positive at {chart_data['indicators']['macd']['macd']}",
            "score_contribution": f"+{round(technical_score * weights['technical'])}"
        })

    rsi = chart_data.get("indicators", {}).get("rsi", 50)
    if rsi > 70:
        factors.append({
            "type": "negative",
            "label": "Overbought RSI",
            "detail": f"RSI at {rsi} — potential pullback risk",
            "score_contribution": "-5"
        })
    elif rsi < 35:
        factors.append({
            "type": "positive",
            "label": "Oversold — potential bounce",
            "detail": f"RSI at {rsi} — reversal opportunity",
            "score_contribution": "+5"
        })

    if pe > 0 and pe < 20:
        factors.append({
            "type": "positive",
            "label": "Attractive valuation",
            "detail": f"P/E ratio of {pe} — below market average",
            "score_contribution": f"+{round(fundamental_score * weights['fundamental'])}"
        })
    elif pe > 35:
        factors.append({
            "type": "negative",
            "label": "Expensive valuation",
            "detail": f"P/E ratio of {pe} — premium priced",
            "score_contribution": f"-{round((60 - fundamental_score) * weights['fundamental'])}"
        })

    if change_30d > 5:
        factors.append({
            "type": "positive",
            "label": "Strong momentum",
            "detail": f"Up {change_30d}% in last 30 days",
            "score_contribution": f"+{round(momentum_score * weights['momentum'])}"
        })
    elif change_30d < -5:
        factors.append({
            "type": "negative",
            "label": "Weak momentum",
            "detail": f"Down {abs(change_30d)}% in last 30 days",
            "score_contribution": f"-{round((50 - momentum_score) * weights['momentum'])}"
        })

    return {
        "ticker": ticker,
        "disha_score": disha_score,
        "label": label,
        "color": color,
        "components": {
            "signal_score": signal_score,
            "technical_score": technical_score,
            "fundamental_score": fundamental_score,
            "momentum_score": momentum_score
        },
        "weights": weights,
        "factors": factors,
        "current_price": chart_data.get("current_price", 0),
        "change_30d_pct": change_30d
    }

def generate_vaani_explanation(score_data: dict, language: str = "en") -> str:
    """VaaniLayer — generate native language explanation of DISHA Score"""

    lang_instruction = VAANI_PROMPTS.get(language, VAANI_PROMPTS["en"])
    lang_name = LANGUAGE_NAMES.get(language, "English")

    prompt = f"""
{lang_instruction}

Stock: {score_data['ticker']}
DISHA Score: {score_data['disha_score']}/100 ({score_data['label']})
Current Price: ₹{score_data['current_price']}
30-day change: {score_data['change_30d_pct']}%

Key factors:
{json.dumps(score_data['factors'], indent=2)}

Component scores:
- Smart money signal: {score_data['components']['signal_score']}/100
- Technical analysis: {score_data['components']['technical_score']}/100
- Fundamental value: {score_data['components']['fundamental_score']}/100
- Price momentum: {score_data['components']['momentum_score']}/100

Write 3-4 sentences in {lang_name} explaining:
1. What the score means for this stock
2. The main reason for the score (cite the strongest factor)
3. What the investor should watch next

Keep it simple — like explaining to a friend, not a finance textbook.
End with one line risk disclaimer in {lang_name}.
"""

    messages = [
        SystemMessage(content=f"You are DISHA, a friendly Indian investment assistant. Always respond in {lang_name} only."),
        HumanMessage(content=prompt)
    ]

    response = llm.invoke(messages)
    return response.content

def get_disha_score(ticker: str, language: str = "en") -> dict:
    """Main entry point — returns score + VaaniLayer explanation"""
    score_data = compute_disha_score(ticker)
    explanation = generate_vaani_explanation(score_data, language)

    return {
        **score_data,
        "explanation": explanation,
        "language": language,
        "language_name": LANGUAGE_NAMES.get(language, "English")
    }

if __name__ == "__main__":
    print("🎯 Testing DISHA Score Engine...\n")

    # Test English
    print("=" * 50)
    print("ENGLISH:")
    result = get_disha_score("HDFCBANK.NS", "en")
    print(f"DISHA Score: {result['disha_score']}/100 — {result['label']}")
    print(f"Components: {result['components']}")
    print(f"\nExplanation:\n{result['explanation']}")

    # Test Tamil — VaaniLayer demo
    print("\n" + "=" * 50)
    print("TAMIL (VaaniLayer):")
    result_ta = get_disha_score("HDFCBANK.NS", "ta")
    print(f"\nExplanation:\n{result_ta['explanation']}")

    print("\n✅ DISHA Score + VaaniLayer working!")