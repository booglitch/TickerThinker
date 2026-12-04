"use client";

import type { ValuationMetrics } from "@/lib/types";
import { formatMultiple, formatPct } from "@/lib/format";

interface Props {
  valuation: ValuationMetrics;
}

export function ValuationCardsSection({ valuation }: Props) {
  const rsi = valuation.rsi_14;
  const rsiColor =
    rsi === null || rsi === undefined
      ? "text-slate-700"
      : rsi >= 70
      ? "text-rose-600"
      : rsi <= 30
      ? "text-emerald-600"
      : "text-blue-700";

  const cards = [
    {
      label: "PER (주가수익비율)",
      current: formatMultiple(valuation.per_current),
      avg10y: formatMultiple(valuation.per_10y_avg),
      sub: valuation.per_forward ? `Forward PER ${formatMultiple(valuation.per_forward)}` : null,
      compareDiff:
        valuation.per_current && valuation.per_10y_avg
          ? valuation.per_current < valuation.per_10y_avg
            ? "10년 평균 대비 저평가"
            : "10년 평균 대비 프리미엄"
          : null,
      source: valuation.per_source,
    },
    {
      label: "PBR (주가순자산비율)",
      current: formatMultiple(valuation.pbr_current),
      avg10y: formatMultiple(valuation.pbr_10y_avg),
      sub: null,
      compareDiff:
        valuation.pbr_current && valuation.pbr_10y_avg
          ? valuation.pbr_current < valuation.pbr_10y_avg
            ? "10년 평균 대비 저평가"
            : "10년 평균 대비 프리미엄"
          : null,
      source: valuation.pbr_source,
    },
    {
      label: "ROE (자기자본이익률)",
      current: formatPct(valuation.roe_current_pct),
      avg10y: formatPct(valuation.roe_10y_avg_pct),
      sub: null,
      compareDiff:
        valuation.roe_current_pct && valuation.roe_10y_avg_pct
          ? valuation.roe_current_pct >= valuation.roe_10y_avg_pct
            ? "10년 평균 이상 유지"
            : "10년 평균 하회"
          : null,
      source: valuation.roe_roa_source,
    },
    {
      label: "ROA (총자산이익률)",
      current: formatPct(valuation.roa_current_pct),
      avg10y: formatPct(valuation.roa_10y_avg_pct),
      sub: null,
      compareDiff:
        valuation.roa_current_pct && valuation.roa_10y_avg_pct
          ? valuation.roa_current_pct >= valuation.roa_10y_avg_pct
            ? "10년 평균 이상 유지"
            : "10년 평균 하회"
          : null,
      source: valuation.roe_roa_source,
    },
  ];

  return (
    <section className="space-y-3">
      <h3 className="text-lg font-bold text-slate-900">
        밸류에이션 · 수익성 · 기술적 지표 (현재값 vs 10년 평균)
      </h3>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {cards.map((c) => (
          <div
            key={c.label}
            className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs flex flex-col justify-between gap-3"
          >
            <div className="space-y-1.5">
              <div className="text-xs font-semibold text-slate-500">{c.label}</div>
              <div className="flex items-baseline justify-between gap-2">
                <span className="text-2xl font-bold font-mono text-slate-900">{c.current}</span>
                <span className="text-xs text-slate-500 font-mono">
                  10년 평균 {c.avg10y}
                </span>
              </div>
              {c.sub && <div className="text-[11px] font-mono text-slate-500">{c.sub}</div>}
              {c.compareDiff && (
                <div className="inline-block text-[11px] font-medium px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                  {c.compareDiff}
                </div>
              )}
            </div>
            <p className="text-[10px] text-slate-400 border-t border-slate-100 pt-2 leading-snug">
              출처: {c.source}
            </p>
          </div>
        ))}

        {/* RSI (14) Card */}
        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs flex flex-col justify-between gap-3">
          <div className="space-y-2">
            <div className="text-xs font-semibold text-slate-500">RSI (14일 기준)</div>
            <div className={`text-2xl font-bold font-mono ${rsiColor}`}>
              {rsi !== null && rsi !== undefined ? rsi.toFixed(2) : "-"}
            </div>
            {rsi !== null && rsi !== undefined && (
              <div className="space-y-1">
                <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden relative">
                  <div
                    className="h-full bg-gradient-to-r from-emerald-500 via-blue-500 to-rose-500"
                    style={{ width: `${Math.min(100, Math.max(0, rsi))}%` }}
                  />
                </div>
                <div className="text-[11px] font-medium text-slate-700">
                  {valuation.rsi_signal}
                </div>
              </div>
            )}
            <div className="text-[11px] text-slate-500">
              Beta {valuation.beta ?? "-"} · 배당률{" "}
              {valuation.dividend_yield_pct !== null && valuation.dividend_yield_pct !== undefined
                ? `${valuation.dividend_yield_pct}%`
                : "-"}
            </div>
          </div>
          <p className="text-[10px] text-slate-400 border-t border-slate-100 pt-2 leading-snug">
            출처: {valuation.rsi_source}
          </p>
        </div>
      </div>
    </section>
  );
}
