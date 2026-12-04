"use client";

import { ExternalLink, Layers } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { SegmentBreakdown } from "@/lib/types";
import { formatMillions, formatPct } from "@/lib/format";

interface Props {
  breakdown: SegmentBreakdown;
}

const COLORS = ["#2563eb", "#0d9488", "#6366f1", "#f59e0b", "#ec4899", "#8b5cf6", "#14b8a6"];

export function SegmentBreakdownSection({ breakdown }: Props) {
  const hasSegments = breakdown.segments.length > 0;
  const hasProducts = breakdown.products.length > 0;

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-slate-100 pb-4">
        <div className="flex items-center gap-2">
          <Layers className="w-5 h-5 text-blue-600" />
          <div>
            <h3 className="text-lg font-bold text-slate-900">
              사업부 · 주요 상품별 매출 비중 (%)
            </h3>
            <p className="text-xs text-slate-500">
              {breakdown.fiscal_year ? `FY${breakdown.fiscal_year}` : "최신 회계연도"}
              {breakdown.period_end ? ` (결산일 ${breakdown.period_end})` : ""}
              {breakdown.total_revenue_millions
                ? ` · 총 매출 ${formatMillions(breakdown.total_revenue_millions)}`
                : ""}
            </p>
          </div>
        </div>
        <div className="text-xs text-slate-500 flex items-center gap-2">
          <span>Source: {breakdown.source_label}</span>
          {breakdown.source_url && (
            <a
              href={breakdown.source_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-0.5 text-blue-600 hover:underline shrink-0"
            >
              10-K 원문 <ExternalLink className="w-3 h-3" />
            </a>
          )}
        </div>
      </div>

      {!hasSegments && !hasProducts ? (
        <div className="rounded-xl bg-slate-50 border border-slate-200 p-6 text-sm text-slate-600">
          {breakdown.note || "10-K 보고서에서 자동 파싱 가능한 사업부별 매출 데이터를 찾지 못했습니다."}
        </div>
      ) : (
        <div className={`grid grid-cols-1 ${hasProducts ? "lg:grid-cols-2" : "lg:grid-cols-2"} gap-6`}>
          {/* Segments Donut + Table */}
          {hasSegments && (
            <div className="space-y-4">
              <h4 className="text-sm font-bold text-slate-800">사업부별 매출 비중 (도넛 차트)</h4>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={breakdown.segments}
                      dataKey="revenue_millions"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={58}
                      outerRadius={92}
                      paddingAngle={2}
                      label={({ name, percent }) =>
                        `${name ?? ""} (${(((percent ?? 0) * 100)).toFixed(1)}%)`
                      }
                      labelLine={false}
                    >
                      {breakdown.segments.map((seg, idx) => (
                        <Cell key={seg.name} fill={COLORS[idx % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(val) => [formatMillions(Number(val)), "매출"]}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="overflow-x-auto border border-slate-100 rounded-xl">
                <table className="w-full text-xs">
                  <thead className="bg-slate-50 text-slate-600 border-b border-slate-100">
                    <tr>
                      <th className="py-2 px-3 text-left font-semibold">사업부</th>
                      <th className="py-2 px-3 text-right font-semibold">매출 ($M)</th>
                      <th className="py-2 px-3 text-right font-semibold">비중 (%)</th>
                      <th className="py-2 px-3 text-right font-semibold">YoY</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {breakdown.segments.map((seg, idx) => (
                      <tr key={seg.name}>
                        <td className="py-2 px-3 font-medium text-slate-800 flex items-center gap-2">
                          <span
                            className="w-2.5 h-2.5 rounded-full shrink-0"
                            style={{ backgroundColor: COLORS[idx % COLORS.length] }}
                          />
                          {seg.name}
                        </td>
                        <td className="py-2 px-3 text-right font-mono">{formatMillions(seg.revenue_millions)}</td>
                        <td className="py-2 px-3 text-right font-mono font-semibold text-slate-900">
                          {seg.share_pct.toFixed(1)}%
                        </td>
                        <td
                          className={`py-2 px-3 text-right font-mono ${
                            (seg.yoy_growth_pct ?? 0) >= 0 ? "text-emerald-700" : "text-rose-600"
                          }`}
                        >
                          {seg.yoy_growth_pct !== null && seg.yoy_growth_pct !== undefined
                            ? formatPct(seg.yoy_growth_pct, true)
                            : "-"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Products / Sub-categories Breakdown */}
          {hasProducts ? (
            <div className="space-y-4">
              <h4 className="text-sm font-bold text-slate-800">주요 상품 · 세부 라인별 매출 (Top 10)</h4>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={breakdown.products.slice(0, 7)}
                    layout="vertical"
                    margin={{ top: 4, right: 20, left: 20, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis type="number" tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1000).toFixed(1)}B`} />
                    <YAxis type="category" dataKey="name" width={110} tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(val) => [formatMillions(Number(val)), "매출"]} />
                    <Bar dataKey="revenue_millions" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="overflow-x-auto border border-slate-100 rounded-xl max-h-60 overflow-y-auto">
                <table className="w-full text-xs">
                  <thead className="bg-slate-50 text-slate-600 border-b border-slate-100 sticky top-0">
                    <tr>
                      <th className="py-2 px-3 text-left font-semibold">상품 / 라인</th>
                      <th className="py-2 px-3 text-right font-semibold">매출 ($M)</th>
                      <th className="py-2 px-3 text-right font-semibold">전체 대비</th>
                      <th className="py-2 px-3 text-right font-semibold">YoY</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {breakdown.products.map((prod) => (
                      <tr key={prod.name}>
                        <td className="py-2 px-3 font-medium text-slate-800">
                          {prod.name}
                          {prod.parent_segment ? (
                            <span className="ml-1.5 text-[10px] text-slate-400">({prod.parent_segment})</span>
                          ) : null}
                        </td>
                        <td className="py-2 px-3 text-right font-mono">{formatMillions(prod.revenue_millions)}</td>
                        <td className="py-2 px-3 text-right font-mono font-semibold">{prod.share_pct.toFixed(1)}%</td>
                        <td
                          className={`py-2 px-3 text-right font-mono ${
                            (prod.yoy_growth_pct ?? 0) >= 0 ? "text-emerald-700" : "text-rose-600"
                          }`}
                        >
                          {prod.yoy_growth_pct !== null && prod.yoy_growth_pct !== undefined
                            ? formatPct(prod.yoy_growth_pct, true)
                            : "-"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="rounded-xl bg-slate-50 border border-slate-100 p-5 flex flex-col justify-center text-sm text-slate-600 space-y-2">
              <div className="font-semibold text-slate-800">세분화 매출 안내</div>
              <p className="text-xs leading-relaxed">
                이 기업의 최신 Form 10-K 매출 세분화(Disaggregated Revenue) 항목은 좌측의 주요 제품/사업부 구분이 최상위 단위입니다.
              </p>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
