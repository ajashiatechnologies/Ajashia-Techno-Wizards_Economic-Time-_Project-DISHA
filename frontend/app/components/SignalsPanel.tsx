"use client";
import { useEffect, useState } from "react";
import { fetchSignals } from "@/lib/api";

export default function SignalsPanel() {
  const [signals, setSignals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSignals()
      .then((d) => setSignals(d.signals))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-gray-400 text-center py-20">Loading signals...</div>;

  return (
    <div className="max-w-3xl mx-auto flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-lg">Latest bulk deal signals</h2>
        <span className="text-xs text-gray-500">{signals.length} signals</span>
      </div>

      <div className="flex flex-col gap-3">
        {signals.map((s, i) => (
          <div
            key={i}
            className={`bg-gray-900 border rounded-xl p-4 flex items-start justify-between ${
              s.type === "BUY" ? "border-emerald-900" : "border-red-900"
            }`}
          >
            <div className="flex flex-col gap-1">
              <div className="flex items-center gap-2">
                <span
                  className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                    s.type === "BUY"
                      ? "bg-emerald-900 text-emerald-300"
                      : "bg-red-900 text-red-300"
                  }`}
                >
                  {s.type}
                </span>
                <span className="font-semibold">{s.ticker.replace(".NS", "")}</span>
                <span className="text-gray-500 text-xs">{s.date}</span>
              </div>
              <p className="text-sm text-gray-300">{s.entity}</p>
              <p className="text-xs text-gray-500">
                {(s.quantity / 100000).toFixed(1)} lakh shares @ ₹{s.price}
              </p>
            </div>
            <div className="text-right">
              <p className={`text-lg font-bold ${s.type === "BUY" ? "text-emerald-400" : "text-red-400"}`}>
                ₹{s.value_cr}cr
              </p>
              <p className="text-xs text-gray-500">deal value</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}