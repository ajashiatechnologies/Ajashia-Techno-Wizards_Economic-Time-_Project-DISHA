"use client";
import { useState, useEffect } from "react";

const BASE = "http://localhost:8000";

export default function NewsPanel() {
  const [news, setNews] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [suggestions, setSuggestions] = useState<any[]>([]);

  useEffect(() => { load(); }, []);

  async function load(ticker?: string) {
    setLoading(true);
    try {
      const url = ticker ? `${BASE}/api/news?ticker=${ticker}` : `${BASE}/api/news`;
      const data = await fetch(url).then(r => r.json());
      setNews(data.news || []);
    } catch { setNews([]); }
    finally { setLoading(false); }
  }

  async function handleSearch(val: string) {
    setSearch(val);
    if (val.length < 2) { setSuggestions([]); return; }
    const data = await fetch(`${BASE}/api/search?q=${encodeURIComponent(val)}`).then(r => r.json());
    setSuggestions(data.results || []);
  }

  function dot(s: string) {
    return s === "Positive" ? "🟢" : s === "Negative" ? "🔴" : "🟡";
  }

  function style(s: string) {
    if (s === "Positive") return "text-emerald-400 bg-emerald-950 border-emerald-900";
    if (s === "Negative") return "text-red-400 bg-red-950 border-red-900";
    return "text-yellow-400 bg-yellow-950 border-yellow-900";
  }

  const pos = news.filter(n => n.sentiment === "Positive").length;
  const neg = news.filter(n => n.sentiment === "Negative").length;
  const neu = news.filter(n => n.sentiment === "Neutral").length;

  return (
    <div className="max-w-3xl mx-auto flex flex-col gap-4">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h2 className="font-bold text-lg">Live ET Markets News</h2>
          <p className="text-xs text-gray-400">Real-time from Economic Times · {news.length} stories</p>
        </div>
        <button onClick={() => { setSearch(""); setSuggestions([]); load(); }}
          className="text-xs text-gray-400 hover:text-white border border-gray-700 px-3 py-1.5 rounded-lg">
          Show all
        </button>
      </div>

      <div className="relative">
        <input value={search} onChange={e => handleSearch(e.target.value)}
          placeholder="Filter by stock — HDFC Bank, TCS, Reliance..."
          className="w-full bg-gray-900 border border-gray-800 rounded-xl px-4 py-2.5 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-emerald-700"
        />
        {suggestions.length > 0 && (
          <div className="absolute top-11 left-0 right-0 bg-gray-800 border border-gray-700 rounded-lg z-20 overflow-hidden">
            {suggestions.map((s: any) => (
              <button key={s.symbol}
                onClick={() => { setSearch(s.symbol); setSuggestions([]); load(s.ticker); }}
                className="w-full text-left px-3 py-2 hover:bg-gray-700 text-sm">
                <span className="font-medium text-white">{s.symbol}</span>
                <span className="text-gray-400 ml-2 text-xs">{s.name}</span>
              </button>
            ))}
          </div>
        )}
      </div>

      {news.length > 0 && (
        <div className="grid grid-cols-3 gap-3">
          {[["Positive", pos], ["Neutral", neu], ["Negative", neg]].map(([label, count]) => (
            <div key={label as string} className={`rounded-xl border p-3 text-center ${style(label as string)}`}>
              <p className="text-2xl font-bold">{count}</p>
              <p className="text-xs mt-0.5">{label} ({Math.round((count as number / news.length) * 100)}%)</p>
            </div>
          ))}
        </div>
      )}

      {loading && <div className="text-center text-gray-500 py-20">Fetching live ET Markets news...</div>}
      {!loading && news.length === 0 && <div className="text-center text-gray-500 py-20">No news found.</div>}

      {!loading && news.length > 0 && (
        <div className="flex flex-col gap-3">
          {news.map((n: any, i: number) => (
            <div key={i} className="bg-gray-900 border border-gray-800 rounded-xl p-4 hover:border-gray-700 transition-colors">
              <div className="flex items-start gap-3">
                <span className="text-xl mt-0.5 flex-shrink-0">{dot(n.sentiment)}</span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-white leading-snug">
                    {n.title}
                  </p>
                  {n.summary && (
                    <p className="text-xs text-gray-400 mt-1 leading-relaxed">{n.summary}</p>
                  )}
                  <div className="flex items-center gap-2 mt-2 flex-wrap">
                    <span className={"text-xs px-2 py-0.5 rounded-full border " + style(n.sentiment)}>
                      {n.sentiment}
                    </span>
                    {n.tickers && n.tickers.slice(0, 3).map((t: string) => (
                      <span key={t} className="text-xs text-blue-400 bg-blue-950 border border-blue-900 px-2 py-0.5 rounded-full">
                        {t.replace(".NS", "")}
                      </span>
                    ))}
                    {n.link && (
                      <a href={n.link} target="_blank" rel="noopener noreferrer"
                        className="text-xs text-gray-500 hover:text-emerald-400 ml-auto">
                        Read →
                      </a>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
