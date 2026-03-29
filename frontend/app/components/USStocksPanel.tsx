"use client";
import { useState, useEffect } from "react";
import { fetchStockInfo, fetchScore, US_STOCKS, LANGUAGES } from "@/lib/api";

export default function USStocksPanel() {
  const [stocks, setStocks]   = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<any>(null);
  const [score, setScore]     = useState<any>(null);
  const [lang, setLang]       = useState("en");
  const [scoreLoading, setScoreLoading] = useState(false);

  async function loadAllUS() {
    setLoading(true);
    const results = await Promise.allSettled(
      US_STOCKS.slice(0, 6).map(s => fetchStockInfo(s.symbol))
    );
    const data = results
      .filter(r => r.status === "fulfilled")
      .map((r: any) => r.value);
    setStocks(data);
    setLoading(false);
  }

  useEffect(() => {
    loadAllUS();
  }, []);

  async function getScore(symbol: string) {
    setScoreLoading(true);
    const data = await fetchScore(symbol, lang);
    setScore(data);
    setScoreLoading(false);
  }

  const scoreColor = (s: number) =>
    s >= 75 ? "text-emerald-400" : s >= 60 ? "text-teal-400" :
    s >= 45 ? "text-yellow-400" : "text-red-400";

  return (
    <div className="max-w-4xl mx-auto flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-bold text-lg">US Stock Intelligence</h2>
          <p className="text-xs text-gray-400">
            NYSE & NASDAQ · Live prices via Finnhub · DISHA Score in any language
          </p>
        </div>
        <select value={lang} onChange={(e) => setLang(e.target.value)}
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white">
          {LANGUAGES.map(l => (
            <option key={l.code} value={l.code}>{l.flag} {l.name}</option>
          ))}
        </select>
      </div>

      {/* US stock grid */}
      {loading ? (
        <div className="text-center text-gray-500 py-20">Loading US markets...</div>
      ) : (
        <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
          {US_STOCKS.map((us) => {
            const info = stocks.find(s => s?.symbol === us.symbol) || {};
            return (
              <button
                key={us.symbol}
                onClick={() => { setSelected(us); getScore(us.symbol); }}
                className={`text-left bg-gray-900 border rounded-xl p-4 transition-colors hover:border-emerald-700 ${
                  selected?.symbol === us.symbol
                    ? "border-emerald-600"
                    : "border-gray-800"
                }`}
              >
                <div className="flex items-start justify-between">
                  <div>
                    <p className="font-bold text-white">{us.symbol}</p>
                    <p className="text-xs text-gray-400 mt-0.5">{us.name}</p>
                  </div>
                  <span className="text-xs text-blue-400 bg-blue-950 px-1.5 py-0.5 rounded">
                    {info.is_live ? "● LIVE" : "USD"}
                  </span>
                </div>
                <p className="text-lg font-bold mt-2">
                  ${info.current_price?.toFixed(2) || "—"}
                </p>
                <p className="text-xs text-gray-500 mt-0.5">{us.sector}</p>
              </button>
            );
          })}
        </div>
      )}

      {/* DISHA Score for selected US stock */}
      {selected && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-bold text-lg">{selected.symbol} — DISHA Score</h3>
              <p className="text-xs text-gray-400">{selected.name}</p>
            </div>
            {score && (
              <div className="text-right">
                <div className={`text-4xl font-bold ${scoreColor(score.disha_score)}`}>
                  {score.disha_score}
                </div>
                <p className={`text-sm ${scoreColor(score.disha_score)}`}>{score.label}</p>
              </div>
            )}
          </div>

          {scoreLoading && (
            <div className="text-center text-gray-500 py-6">
              Computing DISHA Score...
            </div>
          )}

          {score && !scoreLoading && (
            <>
              {/* Component bars */}
              <div className="flex flex-col gap-2">
                {Object.entries(score.components || {}).map(([key, val]: any) => (
                  <div key={key} className="flex items-center gap-3">
                    <span className="text-xs text-gray-400 w-36 capitalize">
                      {key.replace("_score","").replace("_"," ")}
                    </span>
                    <div className="flex-1 bg-gray-800 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full ${
                          val >= 70 ? "bg-emerald-500" : val >= 50 ? "bg-yellow-500" : "bg-red-500"
                        }`}
                        style={{ width: `${val}%` }}
                      />
                    </div>
                    <span className="text-xs text-gray-300 w-8 text-right">{val}</span>
                  </div>
                ))}
              </div>

              {/* VaaniLayer */}
              <div className="bg-gray-800 rounded-lg p-4 border border-gray-700">
                <p className="text-xs text-emerald-400 font-medium mb-2">
                  VaaniLayer™ — {score.language_name}
                </p>
                <p className="text-sm text-gray-200 leading-relaxed">
                  {score.explanation}
                </p>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}