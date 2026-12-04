"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AnnualFinancial } from "@/lib/types";
import { formatMillions, formatMultiple, formatPct, formatPrice } from "@/lib/format";

interface Props {
  financials: AnnualFinancial[];
}

export function FinancialChartsSection({ financials }: Props) {
  const chartData = financials.map((f) => ({
    year: `FY${f.fiscal_year}`,
    revenueB: f.revenue !== null && f.revenue !== undefined ? Number((f.revenue / 1000).toFixed(2)) : null,
    opIncB:
      f.operating_income !== null && f.operating_income !== undefined
        ? Number((f.operating_income / 1000).toFixed(2))
        : null,
    opMargin: f.operating_margin_pct ?? null,
    fcfB:
      f.free_cash_flow !== null && f.free_cash_flow !== undefined
        ? Number((f.free_cash_flow / 1000).toFixed(2))
        : null,
    ocfB:
      f.operating_cash_flow !== null && f.operating_cash_flow !== undefined
        ? Number((f.operating_cash_flow / 1000).toFixed(2))
        : null,
  }));

  const yearRange =
    financials.length >= 2
      ? `FY${financials[0].fiscal_year}–FY${financials[financials.length - 1].fiscal_year}`
      : financials.length === 1
      ? `FY${financials[0].fiscal_year}`
      : "";

  return (
    <section className="space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-lg font-bold text-slate-900">10년 재무 성과 및 현금흐름 추이</h3>
        <span className="text-xs text-slate-500">
          출처: SEC EDGAR Form 10-K 연간보고서 ({yearRange}) · 단위: 십억 달러($B) / 표는 백만 달러($M)
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Chart 1: Revenue & Operating Income (Bars) + Operating Margin % (Line) */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
          <div>
            <h4 className="text-sm font-bold text-slate-900">
              차트 1. 10년 매출 · 영업이익 ($B) 및 영업이익률 (%)
            </h4>
            <p className="text-xs text-slate-500">
              막대: 매출·영업이익 (좌측 축) / 꺾은선: 영업이익률 (우측 축)
            </p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={chartData} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis
                  yAxisId="left"
                  tick={{ fontSize: 11, fill: "#64748b" }}
                  tickFormatter={(v) => `$${v}B`}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  tick={{ fontSize: 11, fill: "#0f766e" }}
                  tickFormatter={(v) => `${v}%`}
                />
                <Tooltip
                  formatter={(value, name) => {
                    if (value === null || value === undefined) return ["-", String(name)];
                    const num = Number(value);
                    if (name === "영업이익률 (%)") return [`${num.toFixed(2)}%`, String(name)];
                    return [`$${num.toFixed(2)}B`, String(name)];
                  }}
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar yAxisId="left" dataKey="revenueB" name="매출 ($B)" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                <Bar yAxisId="left" dataKey="opIncB" name="영업이익 ($B)" fill="#1e293b" radius={[4, 4, 0, 0]} />
                <Line
                  yAxisId="right"
                  type="monotone"
                  dataKey="opMargin"
                  name="영업이익률 (%)"
                  stroke="#0d9488"
                  strokeWidth={2.5}
                  dot={{ r: 3 }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-400">
            Source: SEC EDGAR Form 10-K XBRL · 영업이익률 = (영업이익 / 매출) × 100
          </p>
        </div>

        {/* Chart 2: 10-Year FCF Trend */}
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs space-y-3">
          <div>
            <h4 className="text-sm font-bold text-slate-900">
              차트 2. 10년 잉여현금흐름 (FCF) 및 영업현금흐름 추이 ($B)
            </h4>
            <p className="text-xs text-slate-500">
              FCF = 영업현금흐름(Operating Cash Flow) − 자본적지출(CapEx)
            </p>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#64748b" }} />
                <YAxis tick={{ fontSize: 11, fill: "#64748b" }} tickFormatter={(v) => `$${v}B`} />
                <Tooltip
                  formatter={(value, name) =>
                    value === null || value === undefined
                      ? ["-", String(name)]
                      : [`$${Number(value).toFixed(2)}B`, String(name)]
                  }
                />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="ocfB" name="영업현금흐름 ($B)" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="fcfB" name="잉여현금흐름 FCF ($B)" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="text-[11px] text-slate-400">
            Source: SEC EDGAR Form 10-K Cash Flow Statement ({yearRange})
          </p>
        </div>
      </div>

      {/* 10-Year Financial Table */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between flex-wrap gap-2">
          <h4 className="text-sm font-bold text-slate-900">10년 연간 재무 · 밸류에이션 상세표</h4>
          <span className="text-xs text-slate-500">금액 단위: USD 백만($M) · 주가: USD($) · Source: SEC EDGAR 10-K &amp; Yahoo Finance</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-right whitespace-nowrap">
            <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
              <tr>
                <th className="py-2.5 px-3 text-left font-semibold">회계연도</th>
                <th className="py-2.5 px-3 text-left font-semibold">결산일</th>
                <th className="py-2.5 px-3 font-semibold">매출 ($M)</th>
                <th className="py-2.5 px-3 font-semibold">영업이익 ($M)</th>
                <th className="py-2.5 px-3 font-semibold">영업이익률</th>
                <th className="py-2.5 px-3 font-semibold">순이익 ($M)</th>
                <th className="py-2.5 px-3 font-semibold">FCF ($M)</th>
                <th className="py-2.5 px-3 font-semibold">ROE</th>
                <th className="py-2.5 px-3 font-semibold">ROA</th>
                <th className="py-2.5 px-3 font-semibold">연말주가</th>
                <th className="py-2.5 px-3 font-semibold">PER</th>
                <th className="py-2.5 px-3 font-semibold">PBR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono text-slate-700">
              {financials.map((row) => (
                <tr key={row.fiscal_year} className="hover:bg-slate-50 transition">
                  <td className="py-2 px-3 text-left font-semibold text-slate-900">
                    FY{row.fiscal_year}
                  </td>
                  <td className="py-2 px-3 text-left text-slate-500">{row.period_end}</td>
                  <td className="py-2 px-3">{formatMillions(row.revenue)}</td>
                  <td className="py-2 px-3">{formatMillions(row.operating_income)}</td>
                  <td className="py-2 px-3 font-semibold text-teal-700">
                    {formatPct(row.operating_margin_pct)}
                  </td>
                  <td className="py-2 px-3">{formatMillions(row.net_income)}</td>
                  <td className="py-2 px-3 font-semibold text-emerald-700">
                    {formatMillions(row.free_cash_flow)}
                  </td>
                  <td className="py-2 px-3">{formatPct(row.roe_pct)}</td>
                  <td className="py-2 px-3">{formatPct(row.roa_pct)}</td>
                  <td className="py-2 px-3 text-slate-500">{formatPrice(row.year_end_price)}</td>
                  <td className="py-2 px-3">{formatMultiple(row.per)}</td>
                  <td className="py-2 px-3">{formatMultiple(row.pbr)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
