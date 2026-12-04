"use client";

import { Calculator, Info, Target, Users } from "lucide-react";
import type { FairValueSummary } from "@/lib/types";
import { formatMillions, formatPct, formatPrice, upsideBadgeClass } from "@/lib/format";

interface Props {
  fairValue: FairValueSummary;
  asOfDate: string;
}

export function FairValueSection({ fairValue, asOfDate }: Props) {
  const assumptions = fairValue.dcf_assumptions;

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-lg font-bold text-slate-900">적정주가 요약 (Fair Value Comparison)</h3>
        <span className="text-xs text-slate-500">
          현재가 {formatPrice(fairValue.current_price)} 대비 괴리율(%) 기준 · 기준일 {asOfDate}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Card 1: DCF Fair Value */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-blue-700 bg-blue-50 px-2.5 py-1 rounded-md">
                <Calculator className="w-3.5 h-3.5" />
                자체 산출 적정주가 (DCF)
              </span>
              {fairValue.dcf_upside_pct !== null && fairValue.dcf_upside_pct !== undefined && (
                <span className={`px-2 py-0.5 rounded-md text-xs font-mono font-semibold ${upsideBadgeClass(fairValue.dcf_upside_pct)}`}>
                  괴리율 {formatPct(fairValue.dcf_upside_pct, true)}
                </span>
              )}
            </div>
            <div className="text-3xl font-bold font-mono text-slate-900 pt-1">
              {formatPrice(fairValue.dcf_fair_value)}
            </div>
            {assumptions ? (
              <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs text-slate-600 bg-slate-50 rounded-xl p-3 border border-slate-100">
                <div>기준 FCF: <strong className="font-mono text-slate-800">{formatMillions(assumptions.base_fcf_millions)}</strong></div>
                <div>FCF 성장률: <strong className="font-mono text-slate-800">{assumptions.projected_fcf_cagr_pct}%</strong></div>
                <div>할인율(WACC): <strong className="font-mono text-slate-800">{assumptions.wacc_pct}%</strong></div>
                <div>영구성장률: <strong className="font-mono text-slate-800">{assumptions.terminal_growth_pct}%</strong></div>
              </div>
            ) : (
              <p className="text-xs text-slate-500">
                최근 FCF가 음수이거나 데이터가 부족하여 DCF 적정주가를 산출하지 못했습니다.
              </p>
            )}
          </div>
          <p className="text-[11px] text-slate-500 border-t border-slate-100 pt-2.5">
            출처: {fairValue.dcf_source}
          </p>
        </div>

        {/* Card 2: Historical Multiple Fair Value */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-indigo-700 bg-indigo-50 px-2.5 py-1 rounded-md">
                <Target className="w-3.5 h-3.5" />
                역사적 멀티플 기반 적정주가
              </span>
              {fairValue.multiple_upside_pct !== null && fairValue.multiple_upside_pct !== undefined && (
                <span className={`px-2 py-0.5 rounded-md text-xs font-mono font-semibold ${upsideBadgeClass(fairValue.multiple_upside_pct)}`}>
                  괴리율 {formatPct(fairValue.multiple_upside_pct, true)}
                </span>
              )}
            </div>
            <div className="text-3xl font-bold font-mono text-slate-900 pt-1">
              {formatPrice(fairValue.multiple_fair_value)}
            </div>
            <div className="text-xs text-slate-600 bg-slate-50 rounded-xl p-3 border border-slate-100 flex items-start gap-2">
              <Info className="w-4 h-4 text-indigo-500 shrink-0 mt-0.5" />
              <span>
                {fairValue.multiple_method_note || "10년 평균 PER 또는 EPS 데이터 부족으로 산출 불가"}
              </span>
            </div>
          </div>
          <p className="text-[11px] text-slate-500 border-t border-slate-100 pt-2.5">
            출처: SEC EDGAR 10년 EPS + Yahoo Finance 역사적 주가
          </p>
        </div>

        {/* Card 3: External Consensus */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-emerald-700 bg-emerald-50 px-2.5 py-1 rounded-md">
                <Users className="w-3.5 h-3.5" />
                외부 컨센서스 목표주가
              </span>
              {fairValue.external_upside_pct !== null && fairValue.external_upside_pct !== undefined && (
                <span className={`px-2 py-0.5 rounded-md text-xs font-mono font-semibold ${upsideBadgeClass(fairValue.external_upside_pct)}`}>
                  괴리율 {formatPct(fairValue.external_upside_pct, true)}
                </span>
              )}
            </div>
            <div className="text-3xl font-bold font-mono text-slate-900 pt-1">
              {formatPrice(fairValue.external_target_mean)}
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs text-slate-600 bg-slate-50 rounded-xl p-3 border border-slate-100">
              <div>
                목표가 범위:{" "}
                <strong className="font-mono text-slate-800">
                  {formatPrice(fairValue.external_target_low)} ~ {formatPrice(fairValue.external_target_high)}
                </strong>
              </div>
              <div>
                투자의견:{" "}
                <strong className="uppercase text-slate-800">
                  {fairValue.recommendation || "-"}
                </strong>{" "}
                ({fairValue.analyst_count ?? "-"}명)
              </div>
            </div>
          </div>
          <p className="text-[11px] text-slate-500 border-t border-slate-100 pt-2.5">
            출처: {fairValue.external_source} ({asOfDate})
          </p>
        </div>
      </div>
    </section>
  );
}
