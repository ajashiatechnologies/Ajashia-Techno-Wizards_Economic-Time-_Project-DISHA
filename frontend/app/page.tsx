"use client";
import { useState } from "react";
import ChatPanel      from "@/app/components/ChatPanel";
import ScorePanel     from "@/app/components/ScorePanel";
import MarketPanel    from "@/app/components/MarketPanel";
import USStocksPanel  from "@/app/components/USStocksPanel";
import NewsPanel      from "@/app/components/NewsPanel";
import PortfolioPanel from "@/app/components/PortfolioPanel";

type Tab = "chat" | "score" | "market" | "us" | "news" | "portfolio";

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>("chat");

  const tabs: { id: Tab; label: string; icon: string }[] = [
    { id: "chat",      label: "DISHA Chat",     icon: "💬" },
    { id: "score",     label: "DISHA Score",    icon: "🎯" },
    { id: "market",    label: "Market",         icon: "📈" },
    { id: "us",        label: "US Stocks",      icon: "🌍" },
    { id: "news",      label: "Live News",      icon: "📰" },
    { id: "portfolio", label: "Portfolio",      icon: "📊" },
  ];

  return (
    <main className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-emerald-500 flex items-center justify-center font-bold text-black text-sm">
            D
          </div>
          <div>
            <h1 className="font-bold text-base leading-none">DISHA</h1>
            <p className="text-xs text-gray-400">
              Data-driven Investment Signal & Holdings Adviser
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-xs text-emerald-400 border border-emerald-800 px-2 py-1 rounded-full">
            VaaniLayer™ — 9 languages
          </span>
          <span className="text-xs text-blue-400 border border-blue-800 px-2 py-1 rounded-full">
            NSE · NYSE · NASDAQ
          </span>
        </div>
      </header>

      {/* Tabs */}
      <nav className="border-b border-gray-800 px-4 flex gap-0 overflow-x-auto">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-3 text-sm font-medium transition-colors border-b-2 whitespace-nowrap ${
              activeTab === tab.id
                ? "border-emerald-500 text-emerald-400"
                : "border-transparent text-gray-400 hover:text-white"
            }`}
          >
            {tab.icon} {tab.label}
          </button>
        ))}
      </nav>

      {/* Content */}
      <div className="p-4 md:p-6">
        {activeTab === "chat"      && <ChatPanel />}
        {activeTab === "score"     && <ScorePanel />}
        {activeTab === "market"    && <MarketPanel />}
        {activeTab === "us"        && <USStocksPanel />}
        {activeTab === "news"      && <NewsPanel />}
        {activeTab === "portfolio" && <PortfolioPanel />}
      </div>
    </main>
  );
}