"use client";
import { useState, useEffect, useRef } from "react";
import { fetchPrice, fetchStockInfo, searchStocks } from "@/lib/api";

export default function MarketPanel() {
  const [search, setSearch]           = useState("");
  const [suggestions, setSuggestions] = useState<any[]>([]);
  const [ticker, setTicker]           = useState("HDFCBANK.NS");
  const [stockInfo, setStockInfo]     = useState<any>(null);
  const [prices, setPrices]           = useState<any[]>([]);
  const [loading, setLoading]         = useState(false);
  const [days, setDays]               = useState(90);
  const chartRef                      = useRef<HTMLCanvasElement>(null);
  const searchRef                     = useRef<HTMLDivElement>(null);

  useEffect(() => { loadStock("HDFCBANK.NS"); }, []);

  useEffect(() => {
    if (prices.length > 0) drawChart();
  }, [prices]);

  async function handleSearch(val: string) {
    setSearch(val);
    if (val.length < 2) { setSuggestions([]); return; }
    const data = await searchStocks(val);
    setSuggestions(data.results || []);
  }

  function selectStock(s: any) {
    setSearch("");
    setSuggestions([]);
    loadStock(s.ticker || s.symbol + ".NS");
  }

  async function loadStock(t: string) {
    setLoading(true);
    setTicker(t);
    try {
      const [info, priceData] = await Promise.all([
        fetchStockInfo(t.replace(".NS","")),
        fetchPrice(t, days)
      ]);
      setStockInfo(info);
      setPrices(priceData.prices || []);
    } finally {
      setLoading(false);
    }
  }

  function drawChart() {
    const canvas = chartRef.current;
    if (!canvas || prices.length === 0) return;

    const ctx = canvas.getContext("2d")!;
    const W = canvas.width  = canvas.offsetWidth;
    const H = canvas.height = 320;

    ctx.clearRect(0, 0, W, H);

    const chartH  = H * 0.72;
    const volH    = H * 0.18;
    const volY    = H * 0.80;
    const pad     = { left: 60, right: 20, top: 20, bottom: 30 };
    const chartW  = W - pad.left - pad.right;

    // Price range
    const highs  = prices.map(p => p.high);
    const lows   = prices.map(p => p.low);
    const maxP   = Math.max(...highs);
    const minP   = Math.min(...lows);
    const range  = maxP - minP || 1;

    // Volume range
    const vols   = prices.map(p => p.volume);
    const maxVol = Math.max(...vols) || 1;

    const n      = prices.length;
    const cw     = Math.max(2, Math.floor(chartW / n) - 1);
    const gap    = Math.max(1, Math.floor(chartW / n));

    function toY(price: number) {
      return pad.top + chartH - ((price - minP) / range) * chartH;
    }

    // Grid lines
    ctx.strokeStyle = "rgba(255,255,255,0.05)";
    ctx.lineWidth   = 0.5;
    for (let i = 0; i <= 4; i++) {
      const y = pad.top + (chartH / 4) * i;
      ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(W - pad.right, y);
      ctx.stroke();
      const price = maxP - (range / 4) * i;
      ctx.fillStyle = "rgba(255,255,255,0.35)";
      ctx.font = "10px sans-serif";
      ctx.textAlign = "right";
      ctx.fillText("₹" + price.toFixed(0), pad.left - 4, y + 4);
    }

    // Candles
    prices.forEach((p, i) => {
      const x    = pad.left + i * gap;
      const bull = p.close >= p.open;
      const col  = bull ? "#10b981" : "#ef4444";

      // Wick
      ctx.strokeStyle = col;
      ctx.lineWidth   = 1;
      ctx.beginPath();
      ctx.moveTo(x + cw / 2, toY(p.high));
      ctx.lineTo(x + cw / 2, toY(p.low));
      ctx.stroke();

      // Body
      const bodyTop = toY(Math.max(p.open, p.close));
      const bodyH   = Math.max(1, Math.abs(toY(p.open) - toY(p.close)));
      ctx.fillStyle = col;
      ctx.fillRect(x, bodyTop, cw, bodyH);

      // Volume bar
      const volBarH = (p.volume / maxVol) * volH;
      ctx.fillStyle = bull ? "rgba(16,185,129,0.35)" : "rgba(239,68,68,0.35)";
      ctx.fillRect(x, volY + volH - volBarH, cw, volBarH);
    });

    // X-axis labels — show every ~20th
    ctx.fillStyle = "rgba(255,255,255,0.35)";
    ctx.font = "9px sans-serif";
    ctx.textAlign = "center";
    const step = Math.max(1, Math.floor(n / 6));
    prices.forEach((p, i) => {
      if (i % step === 0) {
        ctx.fillText(p.date.slice(5), pad.left + i * gap + cw / 2, H - 8);
      }
    });

    // Volume label
    ctx.fillStyle = "rgba(255,255,255,0.2)";
    ctx.font = "9px sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("Volume", pad.left, volY - 2);
  }

  const change = stockInfo?.change_30d;

  return (
    <div className="max-w-4xl mx-auto flex flex-col gap-4">
      {/* Search bar */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-4 flex flex-col gap-3">
        <div className="flex gap-3 flex-wrap items-center">
          <div className="relative flex-1" ref={searchRef}>
            <input
              value={search}
              onChange={(e) => handleSearch(e.target.value)}
              placeholder="Search any NSE stock — IRFC, HAL, Zomato..."
              className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-emerald-600"
            />
            {suggestions.length > 0 && (
              <div className="absolute top-10 left-0 right-0 bg-gray-800 border border-gray-700 rounded-lg z-20 overflow-hidden">
                {suggestions.map((s) => (
                  <button key={s.symbol} onClick={() => selectStock(s)}
                    className="w-full text-left px-3 py-2 hover:bg-gray-700 flex justify-between text-sm">
                    <span><span className="font-medium text-white">{s.symbol}</span>
                    <span className="text-gray-400 ml-2 text-xs">{s.name}</span></span>
                    <span className="text-xs text-gray-500">{s.market || "NSE"}</span>
                  </button>
                ))}
              </div>
            )}
          </div>
          <select value={days} onChange={(e) => setDays(Number(e.target.value))}
            className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white">
            <option value={30}>1 month</option>
            <option value={90}>3 months</option>
            <option value={180}>6 months</option>
          </select>
        </div>

        {/* Quick picks */}
        <div className="flex gap-2 flex-wrap">
          {["HDFCBANK.NS","TCS.NS","INFY.NS","SBIN.NS","HAL.NS","IRCTC.NS","RELIANCE.NS"].map((t) => (
            <button key={t} onClick={() => loadStock(t)}
              className={`text-xs px-3 py-1 rounded-full border transition-colors ${
                ticker === t
                  ? "bg-emerald-700 border-emerald-600 text-white"
                  : "bg-gray-800 border-gray-700 text-gray-400 hover:text-white"
              }`}>
              {t.replace(".NS","")}
            </button>
          ))}
        </div>
      </div>

      {/* Stock info bar */}
      {stockInfo && (
        <div className="bg-gray-900 rounded-xl border border-gray-800 p-4 flex items-center justify-between flex-wrap gap-3">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="font-bold text-lg">{stockInfo.symbol}</h2>
              {stockInfo.is_live && (
                <span className="text-xs bg-emerald-900 text-emerald-300 px-2 py-0.5 rounded-full">● LIVE</span>
              )}
            </div>
            <p className="text-xs text-gray-400">{stockInfo.company_name} · {stockInfo.sector}</p>
          </div>
          <div className="flex gap-6">
            <div className="text-center">
              <p className="text-xl font-bold">₹{stockInfo.current_price?.toFixed(2)}</p>
              <p className={`text-xs ${change >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                {change >= 0 ? "+" : ""}{change?.toFixed(2)}% (30d)
              </p>
            </div>
            <div className="text-center">
              <p className="text-sm font-bold">{stockInfo.pe_ratio || "N/A"}</p>
              <p className="text-xs text-gray-500">P/E Ratio</p>
            </div>
            <div className="text-center">
              <p className="text-xs font-medium text-gray-300">{stockInfo.source?.toUpperCase()}</p>
              <p className="text-xs text-gray-500">Data source</p>
            </div>
          </div>
        </div>
      )}

      {/* Candlestick chart */}
      <div className="bg-gray-900 rounded-xl border border-gray-800 p-4">
        <div className="flex items-center justify-between mb-3">
          <p className="text-sm font-medium">Price chart — {prices.length} sessions</p>
          <div className="flex gap-3 text-xs text-gray-500">
            <span className="flex items-center gap-1"><span className="w-2 h-2 bg-emerald-500 rounded-sm inline-block"/>Bullish</span>
            <span className="flex items-center gap-1"><span className="w-2 h-2 bg-red-500 rounded-sm inline-block"/>Bearish</span>
          </div>
        </div>
        {loading ? (
          <div className="h-80 flex items-center justify-center text-gray-500">
            Loading chart...
          </div>
        ) : (
          <canvas ref={chartRef} className="w-full" style={{ height: "320px" }} />
        )}
      </div>
    </div>
  );
}