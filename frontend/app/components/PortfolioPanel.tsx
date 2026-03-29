"use client";
import { useEffect, useState } from "react";
import { fetchPortfolio } from "@/lib/api";

export default function PortfolioPanel() {
  const [data, setData]       = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPortfolio().then(setData).finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-gray-400 text-center py-20">Loading portfolio...</div>;
  if (!data)   return <div className="text-red-400 text-center py-20">Failed to load</div>;

  const pnlColor = (v: number) => v >= 0 ? "text-emerald-400" : "text-red-400";

  return (
    <div className="max-w-3xl mx-auto flex flex-col gap-4">
      {/* Summary */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {[
          { label: "Invested",     value: `₹${data.summary.total_invested.toLocaleString()}` },
          { label: "Current",      value: `₹${data.summary.current_value.toLocaleString()}` },
          { label: "Total P&L",    value: `₹${data.summary.total_pnl.toLocaleString()}`, pnl: data.summary.total_pnl },
          { label: "Returns",      value: `${data.summary.total_pnl_pct}%`, pnl: data.summary.total_pnl_pct },
        ].map((s) => (
          <div key={s.label} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
            <p className="text-xs text-gray-500">{s.label}</p>
            <p className={`text-lg font-bold mt-1 ${s.pnl !== undefined ? pnlColor(s.pnl) : "text-white"}`}>
              {s.value}
            </p>
          </div>
        ))}
      </div>

      {/* Sector allocation */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
        <p className="text-xs text-gray-500 uppercase tracking-wider mb-3">Sector allocation</p>
        <div className="flex flex-col gap-2">
          {Object.entries(data.sector_allocation).map(([sector, pct]: any) => (
            <div key={sector} className="flex items-center gap-3">
              <span className="text-sm text-gray-300 w-28">{sector}</span>
              <div className="flex-1 bg-gray-800 rounded-full h-2">
                <div className="h-2 rounded-full bg-emerald-500" style={{ width: `${pct}%` }} />
              </div>
              <span className="text-sm text-gray-300 w-10 text-right">{pct}%</span>
            </div>
          ))}
        </div>
        {data.warnings.map((w: string, i: number) => (
          <p key={i} className="text-yellow-400 text-sm mt-3">{w}</p>
        ))}
      </div>

      {/* Holdings */}
      <div className="bg-gray-900 border border-gray-800 rounded-xl overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-800">
            <tr>
              {["Stock", "Shares", "Avg Buy", "Current", "P&L", "Return"].map((h) => (
                <th key={h} className="text-left px-4 py-3 text-xs text-gray-400 font-medium">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.holdings.map((h: any) => (
              <tr key={h.ticker} className="border-t border-gray-800 hover:bg-gray-800/50">
                <td className="px-4 py-3 font-medium">{h.ticker.replace(".NS", "")}</td>
                <td className="px-4 py-3 text-gray-300">{h.shares}</td>
                <td className="px-4 py-3 text-gray-300">₹{h.avg_buy_price}</td>
                <td className="px-4 py-3 text-gray-300">₹{h.current_price}</td>
                <td className={`px-4 py-3 font-medium ${pnlColor(h.pnl)}`}>₹{h.pnl.toLocaleString()}</td>
                <td className={`px-4 py-3 font-medium ${pnlColor(h.pnl_pct)}`}>{h.pnl_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}