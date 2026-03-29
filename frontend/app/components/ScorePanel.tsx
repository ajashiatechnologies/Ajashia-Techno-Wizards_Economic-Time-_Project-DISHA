"use client";
import { useState, useRef, useEffect } from "react";
import { fetchScore, searchStocks, LANGUAGES } from "@/lib/api";

export default function ScorePanel() {
  const [search, setSearch]         = useState("");
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const [ticker, setTicker]         = useState("HDFCBANK");
  const [lang, setLang]             = useState("en");
  const [result, setResult]         = useState<any>(null);
  const [loading, setLoading]       = useState(false);
  const [showDrop, setShowDrop]     = useState(false);
  const searchRef                   = useRef<HTMLDivElement>(null);

  // Close dropdown on outside click
  useEffect(() => {
    function handle(e: MouseEvent) {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) {
        setShowDrop(false);
      }
    }
    document.addEventListener("mousedown", handle);
    return () => document.removeEventListener("mousedown", handle);
  }, []);

  async function handleSearch(val: string) {
    setSearch(val);
    if (val.length < 2) { setSuggestions([]); setShowDrop(false); return; }
    const data = await searchStocks(val);
    setSuggestions(data.results || []);
    setShowDrop(true);
  }

  function selectStock(s: any) {
    setTicker(s.symbol);
    setSearch(`${s.symbol} — ${s.name}`);
    setSuggestions([]);
    setShowDrop(false);
  }

  async function handleFetch() {
    if (!ticker) return;
    setLoading(true);
    try {
      const data = await fetchScore(ticker, lang);
      setResult(data);
    } finally {
      setLoading(false);
    }
  }

  const scoreColor = (s: number) =>
    s >= 75 ? "text-emerald-400" : s >= 60 ? "text-teal-400" :
    s >= 45 ? "text-yellow-400" : s >= 30 ? "text-orange-400" : "text-red-400";

  const barColor = (s: number) =>
    s >= 75 ? "bg-emerald-500" : s >= 60 ? "bg-teal-500" :
    s >= 45 ? "bg-yellow-500" : s >= 30 ? "bg-orange-500" : "bg-red-500";

  return (
    <div className="max-w-2xl mx-auto flex flex-col gap-4">

      {/* Controls */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-4 flex flex-col gap-3">
        <p className="text-xs text-gray-500">Search any NSE stock or use popular ones below</p>

        <div className="flex gap-3 flex-wrap items-start">
          {/* Live search */}
          <div className="relative flex-1 min-w-48" ref={searchRef}>
            <input
              value={search}
              onChange={(e) => handleSearch(e.target.value)}
              placeholder="Search: HDFC Bank, Zomato, TCS..."
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-emerald-600"
            />
            {showDrop && suggestions.length > 0 && (
              <div className="absolute top-10 left-0 right-0 bg-gray-800 border border-gray-700 rounded-lg z-20 overflow-hidden shadow-xl">
                {suggestions.map((s) => (
                  <button
                    key={s.symbol}
                    onClick={() => selectStock(s)}
                    className="w-full text-left px-3 py-2 hover:bg-gray-700 flex items-center justify-between"
                  >
                    <div>
                      <span className="font-medium text-white text-sm">{s.symbol}</span>
                      <span className="text-gray-400 ml-2 text-xs">{s.name}</span>
                    </div>
                    <span className="text-xs text-gray-500">{s.market || "NSE"}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Language */}
          <select
            value={lang}
            onChange={(e) => setLang(e.target.value)}
            className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white"
          >
            {LANGUAGES.map((l) => (
              <option key={l.code} value={l.code}>{l.flag} {l.name}</option>
            ))}
          </select>

          <button
            onClick={handleFetch}
            disabled={loading || !ticker}
            className="bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 px-5 py-2 rounded-lg text-sm font-medium transition-colors whitespace-nowrap"
          >
            {loading ? "Calculating..." : "Get DISHA Score"}
          </button>
        </div>

        {/* Quick picks */}
        <div className="flex gap-2 flex-wrap">
          {["HDFCBANK","TCS","INFY","SBIN","RELIANCE","IRCTC","HAL","BAJFINANCE"].map((t) => (
            <button
              key={t}
              onClick={() => { setTicker(t); setSearch(t); }}
              className={`text-xs px-3 py-1 rounded-full border transition-colors ${
                ticker === t
                  ? "bg-emerald-700 border-emerald-600 text-white"
                  : "bg-gray-800 border-gray-700 text-gray-400 hover:text-white"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {/* Score Card */}
      {result && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-6 flex flex-col gap-5">
          {/* Header */}
          <div className="flex items-start justify-between">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-xl font-bold">{result.ticker?.replace(".NS","")}</h2>
                {result.is_live && (
                  <span className="text-xs bg-emerald-900 text-emerald-300 px-2 py-0.5 rounded-full">
                    ● LIVE NSE
                  </span>
                )}
              </div>
              <p className="text-gray-400 text-sm mt-0.5">
                ₹{result.current_price} ·{" "}
                <span className={result.change_30d_pct > 0 ? "text-emerald-400" : "text-red-400"}>
                  {result.change_30d_pct > 0 ? "+" : ""}{result.change_30d_pct}% (30d)
                </span>
              </p>
            </div>
            <div className="text-right">
              <div className={`text-5xl font-bold ${scoreColor(result.disha_score)}`}>
                {result.disha_score}
              </div>
              <div className="text-gray-400 text-sm">/ 100</div>
              <div className={`text-sm font-medium mt-1 ${scoreColor(result.disha_score)}`}>
                {result.label}
              </div>
            </div>
          </div>

          {/* Component bars */}
          <div className="flex flex-col gap-2">
            <p className="text-xs text-gray-500 uppercase tracking-wider">Score breakdown</p>
            {Object.entries(result.components || {}).map(([key, val]: any) => (
              <div key={key} className="flex items-center gap-3">
                <span className="text-xs text-gray-400 w-40 capitalize">
                  {key.replace("_score","").replace("_"," ")}
                </span>
                <div className="flex-1 bg-gray-800 rounded-full h-2">
                  <div className={`h-2 rounded-full transition-all ${barColor(val)}`}
                    style={{ width: `${val}%` }} />
                </div>
                <span className="text-xs text-gray-300 w-8 text-right">{val}</span>
              </div>
            ))}
          </div>

          {/* Factors */}
          {result.factors?.length > 0 && (
            <div className="flex flex-col gap-2">
              <p className="text-xs text-gray-500 uppercase tracking-wider">Key factors</p>
              {result.factors.map((f: any, i: number) => (
                <div key={i} className={`flex items-start gap-2 text-sm p-3 rounded-lg ${
                  f.type === "positive"
                    ? "bg-emerald-950 border border-emerald-900"
                    : "bg-red-950 border border-red-900"
                }`}>
                  <span className="mt-0.5">{f.type === "positive" ? "↑" : "↓"}</span>
                  <div className="flex-1">
                    <span className="font-medium">{f.label}</span>
                    <span className="text-gray-400 ml-2 text-xs">{f.detail}</span>
                  </div>
                  <span className={`text-xs font-mono ${
                    f.type === "positive" ? "text-emerald-400" : "text-red-400"
                  }`}>
                    {f.score_contribution}
                  </span>
                </div>
              ))}
            </div>
          )}

          {/* VaaniLayer */}
          <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
            <p className="text-xs text-emerald-400 font-medium mb-2">
              VaaniLayer™ — {result.language_name}
            </p>
            <p className="text-sm text-gray-200 leading-relaxed whitespace-pre-wrap">
              {result.explanation}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}