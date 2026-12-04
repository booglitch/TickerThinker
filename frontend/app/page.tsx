"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, RotateCcw } from "lucide-react";
import type { AnalysisResponse } from "@/lib/types";
import { TickerSearchBar } from "@/components/TickerSearchBar";
import { HeaderCard } from "@/components/HeaderCard";
import { FairValueSection } from "@/components/FairValueSection";
import { FinancialChartsSection } from "@/components/FinancialChartsSection";
import { ValuationCardsSection } from "@/components/ValuationCardsSection";
import { SegmentBreakdownSection } from "@/components/SegmentBreakdownSection";
import { StrengthsAndSourcesSection } from "@/components/StrengthsAndSourcesSection";
import { DashboardSkeleton } from "@/components/DashboardSkeleton";

export default function HomePage() {
  const [ticker, setTicker] = useState("JNJ");
  const [data, setData] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchAnalysis = useCallback(async (clean: string) => {
    try {
      const res = await fetch(`/api/analyze/${encodeURIComponent(clean)}`);
      if (!res.ok) {
        let msg = `티커 '${clean}' 분석 요청 중 오류가 발생했습니다 (HTTP ${res.status}).`;
        try {
          const errJson = await res.json();
          if (errJson?.detail) msg = String(errJson.detail);
        } catch {
          // ignore JSON parse failure
        }
        setError(msg);
        setData(null);
        return;
      }
      const payload: AnalysisResponse = await res.json();
      setData(payload);
    } catch (err) {
      setError(
        err instanceof Error
          ? `백엔드 API 서버에 연결할 수 없습니다: ${err.message}`
          : "백엔드 API 서버와 통신하는 중 예기치 않은 오류가 발생했습니다."
      );
      setData(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const loadTicker = useCallback(
    async (targetTicker: string) => {
      const clean = targetTicker.trim().toUpperCase();
      if (!clean) return;
      setTicker(clean);
      setLoading(true);
      setError(null);
      await fetchAnalysis(clean);
    },
    [fetchAnalysis]
  );

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const initial = params.get("ticker");
    const sym = initial ? initial.trim().toUpperCase() : "JNJ";
    const timer = setTimeout(() => {
      loadTicker(sym);
    }, 0);
    return () => clearTimeout(timer);
  }, [loadTicker]);

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      <TickerSearchBar
        key={ticker}
        activeTicker={ticker}
        loading={loading}
        onSelectTicker={(sym) => {
          const url = new URL(window.location.href);
          url.searchParams.set("ticker", sym);
          window.history.replaceState({}, "", url.toString());
          loadTicker(sym);
        }}
      />

      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        {loading && <DashboardSkeleton />}

        {!loading && error && (
          <div className="bg-white border border-rose-200 rounded-2xl p-6 shadow-xs space-y-4">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-6 h-6 text-rose-600 shrink-0 mt-0.5" />
              <div className="space-y-1">
                <h2 className="text-base font-bold text-slate-900">
                  종목 데이터를 불러올 수 없습니다
                </h2>
                <p className="text-sm text-slate-700">{error}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => loadTicker("JNJ")}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-900 text-white text-xs font-medium hover:bg-slate-800 cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                기본 종목(JNJ)으로 돌아가기
              </button>
            </div>
          </div>
        )}

        {!loading && data && (
          <>
            {data.warnings.length > 0 && (
              <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-xs text-amber-800 space-y-1">
                {data.warnings.map((w, idx) => (
                  <div key={idx}>• {w}</div>
                ))}
              </div>
            )}

            <HeaderCard header={data.header} cached={data.cached} />

            <FairValueSection
              fairValue={data.fair_value}
              asOfDate={data.header.as_of_date}
            />

            <ValuationCardsSection valuation={data.valuation} />

            <FinancialChartsSection financials={data.financials} />

            <SegmentBreakdownSection breakdown={data.segment_breakdown} />

            <StrengthsAndSourcesSection
              strengths={data.strengths}
              businessSummary={data.header.business_summary}
              sources={data.data_sources}
            />
          </>
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 px-4 text-center text-xs text-slate-500">
        TickerThinker · 1차 출처: 미국 SEC EDGAR 공식 공시(10-K/XBRL) · 보조 출처: Yahoo Finance (yfinance) · 투자 판단의 최종 책임은 투자자 본인에게 있습니다.
      </footer>
    </div>
  );
}
