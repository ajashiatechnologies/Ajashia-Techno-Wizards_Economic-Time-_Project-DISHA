const BASE_URL = "http://localhost:8000";

export async function fetchStocks() {
  const res = await fetch(`${BASE_URL}/api/stocks`);
  return res.json();
}

export async function fetchPrice(ticker: string, days = 90) {
  const res = await fetch(`${BASE_URL}/api/price/${ticker}?days=${days}`);
  return res.json();
}

export async function fetchScore(ticker: string, language = "en") {
  const res = await fetch(`${BASE_URL}/api/score`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ticker, language }),
  });
  return res.json();
}

export async function sendChat(message: string, language = "en") {
  const res = await fetch(`${BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, language }),
  });
  return res.json();
}

export async function fetchPortfolio() {
  const res = await fetch(`${BASE_URL}/api/portfolio`);
  return res.json();
}

export async function fetchSignals(ticker?: string) {
  const url = ticker
    ? `${BASE_URL}/api/signals?ticker=${ticker}`
    : `${BASE_URL}/api/signals`;
  const res = await fetch(url);
  return res.json();
}

export async function searchStocks(query: string) {
  if (!query || query.length < 1) return { results: [] };
  const res = await fetch(
    `${BASE_URL}/api/search?q=${encodeURIComponent(query)}`
  );
  return res.json();
}

export async function fetchStockInfo(symbol: string) {
  const res = await fetch(`${BASE_URL}/api/stock/${symbol}`);
  return res.json();
}

export async function fetchNews(ticker?: string) {
  const url = ticker
    ? `${BASE_URL}/api/news?ticker=${encodeURIComponent(ticker)}`
    : `${BASE_URL}/api/news`;
  const res = await fetch(url);
  return res.json();
}

export async function compareStocks(tickers: string[]) {
  const res = await fetch(
    `${BASE_URL}/api/compare?tickers=${tickers.join(",")}`
  );
  return res.json();
}

export const LANGUAGES = [
  { code: "en", name: "English",    flag: "🇬🇧" },
  { code: "hi", name: "हिन्दी",     flag: "🇮🇳" },
  { code: "ta", name: "தமிழ்",      flag: "🇮🇳" },
  { code: "te", name: "తెలుగు",     flag: "🇮🇳" },
  { code: "mr", name: "मराठी",      flag: "🇮🇳" },
  { code: "gu", name: "ગુજરાતી",    flag: "🇮🇳" },
  { code: "bn", name: "বাংলা",      flag: "🇮🇳" },
  { code: "kn", name: "ಕನ್ನಡ",      flag: "🇮🇳" },
  { code: "ml", name: "മലയാളം",     flag: "🇮🇳" },
];

export const US_STOCKS = [
  { symbol: "AAPL",  name: "Apple Inc",              sector: "Technology" },
  { symbol: "MSFT",  name: "Microsoft Corporation",  sector: "Technology" },
  { symbol: "NVDA",  name: "NVIDIA Corporation",     sector: "Semiconductors" },
  { symbol: "GOOGL", name: "Alphabet Inc",           sector: "Technology" },
  { symbol: "AMZN",  name: "Amazon.com Inc",         sector: "E-Commerce" },
  { symbol: "META",  name: "Meta Platforms Inc",     sector: "Social Media" },
  { symbol: "TSLA",  name: "Tesla Inc",              sector: "EV / Auto" },
  { symbol: "JPM",   name: "JPMorgan Chase & Co",   sector: "Banking" },
  { symbol: "PLTR",  name: "Palantir Technologies",  sector: "AI / Defense" },
  { symbol: "AMD",   name: "Advanced Micro Devices", sector: "Semiconductors" },
];