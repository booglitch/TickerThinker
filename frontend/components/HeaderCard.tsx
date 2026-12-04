"use client";

import { Building2, Calendar, ExternalLink, Globe, TrendingDown, TrendingUp } from "lucide-react";
import type { CompanyHeader } from "@/lib/types";
import { formatMarketCap, formatPct, formatPrice } from "@/lib/format";

interface Props {
  header: CompanyHeader;
  cached: boolean;
}

export function HeaderCard({ header, cached }: Props) {
  const isUp = (header.price_change_pct ?? 0) >= 0;

  return (
    <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs">
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="text-2xl sm:text-3xl font-bold text-slate-900 tracking-tight">
              {header.name}
            </h2>
            <span className="px-2.5 py-1 rounded-lg bg-slate-900 text-white font-mono text-sm font-semibold">
              {header.exchange ? `${header.exchange}: ${header.ticker}` : header.ticker}
            </span>
            {header.cik && (
              <span className="px-2 py-0.5 rounded-md bg-slate-100 text-slate-600 font-mono text-xs">
                CIK {header.cik}
              </span>
            )}
            {cached && (
              <span className="px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-700 text-xs font-medium border border-emerald-200">
                캐시 응답
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-sm text-slate-600">
            {header.sector && (
              <span className="inline-flex items-center gap-1.5">
                <Building2 className="w-4 h-4 text-slate-400" />
                {header.sector}
                {header.industry ? ` · ${header.industry}` : ""}
              </span>
            )}
            {header.market_cap && (
              <span>
                시가총액 <strong className="text-slate-900">{formatMarketCap(header.market_cap)}</strong>
              </span>
            )}
            <span className="inline-flex items-center gap-1">
              <Calendar className="w-4 h-4 text-slate-400" />
              기준일 <strong className="text-slate-800">{header.as_of_date}</strong>
            </span>
            {header.website && (
              <a
                href={header.website}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-blue-600 hover:underline"
              >
                <Globe className="w-3.5 h-3.5" />
                공식 사이트
              </a>
            )}
          </div>
        </div>

        <div className="flex flex-col lg:items-end gap-1">
          <div className="flex items-baseline gap-3">
            <span className="text-3xl sm:text-4xl font-bold font-mono text-slate-900">
              {formatPrice(header.current_price, header.currency)}
            </span>
            {header.price_change_pct !== null && header.price_change_pct !== undefined && (
              <span
                className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-sm font-semibold font-mono ${
                  isUp
                    ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                    : "bg-rose-50 text-rose-700 border border-rose-200"
                }`}
              >
                {isUp ? <TrendingUp className="w-4 h-4" /> : <TrendingDown className="w-4 h-4" />}
                {formatPct(header.price_change_pct, true)}
              </span>
            )}
          </div>
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span>출처: {header.source_label}</span>
            {header.source_url && (
              <a
                href={header.source_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-0.5 text-blue-600 hover:underline"
              >
                SEC 공시 <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
