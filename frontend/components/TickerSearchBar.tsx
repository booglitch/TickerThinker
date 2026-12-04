"use client";

import { useEffect, useRef, useState } from "react";
import { Search, Loader2 } from "lucide-react";
import type { CompanySearchItem } from "@/lib/types";

interface Props {
  activeTicker: string;
  loading: boolean;
  onSelectTicker: (ticker: string) => void;
}

const POPULAR_TICKERS = ["JNJ", "AAPL", "MSFT", "NVDA", "KO"];

export function TickerSearchBar({ activeTicker, loading, onSelectTicker }: Props) {
  const [query, setQuery] = useState(activeTicker);
  const [suggestions, setSuggestions] = useState<CompanySearchItem[]>([]);
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const trimmed = query.trim();
    if (!trimmed || trimmed.toUpperCase() === activeTicker.toUpperCase()) {
      return;
    }

    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(trimmed)}`, {
          signal: controller.signal,
        });
        if (res.ok) {
          const data: CompanySearchItem[] = await res.json();
          setSuggestions(data);
        }
      } catch {
        // ignore abort or network error during typing
      }
    }, 220);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, activeTicker]);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const clean = query.trim().toUpperCase();
    if (!clean) return;
    setOpen(false);
    onSelectTicker(clean);
  };

  return (
    <div className="bg-white border-b border-slate-200 sticky top-0 z-30 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-3.5 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-slate-900 text-white flex items-center justify-center font-bold text-sm tracking-tight shadow-xs">
            TT
          </div>
          <div>
            <h1 className="text-base font-bold text-slate-900 leading-tight">
              TickerThinker
            </h1>
            <p className="text-xs text-slate-500">
              SEC EDGAR 10-K + yfinance 기반 10년 펀더멘털 대시보드
            </p>
          </div>
        </div>

        <div ref={containerRef} className="relative flex-1 max-w-xl">
          <form onSubmit={handleSubmit} className="flex items-center gap-2">
            <div className="relative flex-1">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="text"
                value={query}
                onFocus={() => setOpen(true)}
                onChange={(e) => {
                  const val = e.target.value;
                  setQuery(val);
                  if (!val.trim() || val.trim().toUpperCase() === activeTicker.toUpperCase()) {
                    setSuggestions([]);
                  }
                  setOpen(true);
                }}
                placeholder="미국 주식 티커 또는 기업명 입력 (예: JNJ, AAPL, MSFT)"
                aria-label="티커 검색"
                className="w-full pl-10 pr-4 py-2 text-sm bg-slate-50 border border-slate-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:bg-white transition"
              />
            </div>
            <button
              type="submit"
              disabled={loading || !query.trim()}
              className="px-4 py-2 rounded-xl bg-slate-900 text-white text-sm font-medium hover:bg-slate-800 disabled:opacity-50 disabled:cursor-not-allowed transition flex items-center gap-1.5 shrink-0 cursor-pointer"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
              분석
            </button>
          </form>

          {open && suggestions.length > 0 && (
            <div className="absolute left-0 right-0 mt-1.5 bg-white border border-slate-200 rounded-xl shadow-lg overflow-hidden z-40">
              {suggestions.map((item) => (
                <button
                  key={item.cik + item.ticker}
                  type="button"
                  onClick={() => {
                    setQuery(item.ticker);
                    setOpen(false);
                    onSelectTicker(item.ticker);
                  }}
                  className="w-full px-4 py-2.5 text-left hover:bg-slate-50 flex items-center justify-between border-b last:border-b-0 border-slate-100 cursor-pointer"
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="font-mono font-semibold text-xs px-2 py-0.5 rounded bg-blue-50 text-blue-700 shrink-0">
                      {item.ticker}
                    </span>
                    <span className="text-sm text-slate-700 truncate">{item.name}</span>
                  </div>
                  <span className="text-[11px] font-mono text-slate-400 shrink-0 ml-2">
                    CIK {item.cik}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center gap-1.5 flex-wrap">
          <span className="text-xs text-slate-400 mr-1">예시:</span>
          {POPULAR_TICKERS.map((sym) => (
            <button
              key={sym}
              type="button"
              onClick={() => {
                setQuery(sym);
                setOpen(false);
                onSelectTicker(sym);
              }}
              className={`px-2.5 py-1 rounded-lg text-xs font-mono font-medium transition cursor-pointer ${
                activeTicker === sym
                  ? "bg-blue-600 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {sym}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
