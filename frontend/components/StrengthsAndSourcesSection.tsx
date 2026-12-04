"use client";

import { BookOpen, CheckCircle2, ExternalLink, ShieldCheck } from "lucide-react";
import type { SourceAttribution, StrengthPoint } from "@/lib/types";

interface Props {
  strengths: StrengthPoint[];
  businessSummary?: string | null;
  sources: SourceAttribution[];
}

export function StrengthsAndSourcesSection({ strengths, businessSummary, sources }: Props) {
  return (
    <div className="space-y-6">
      {/* Qualitative Strengths */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-5 h-5 text-emerald-600" />
          <div>
            <h3 className="text-lg font-bold text-slate-900">
              기업 핵심 강점 및 경제적 해자 요약
            </h3>
            <p className="text-xs text-slate-500">
              10년치 SEC EDGAR 공시 재무 데이터와 사업부 구조에서 도출한 정량·정성 강점 요약
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
          {strengths.map((pt, idx) => (
            <div
              key={pt.title + idx}
              className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 flex flex-col justify-between gap-2.5"
            >
              <div className="space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2 font-bold text-sm text-slate-900">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
                    {pt.title}
                  </div>
                  {pt.metric_highlight && (
                    <span className="px-2 py-0.5 rounded bg-white border border-slate-200 text-[11px] font-mono font-semibold text-slate-700 shrink-0">
                      {pt.metric_highlight}
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-700 leading-relaxed">{pt.summary}</p>
              </div>
              <div className="text-[11px] text-slate-500 flex items-center justify-between border-t border-slate-200/70 pt-2">
                <span>출처: {pt.source_label}</span>
                {pt.source_url && (
                  <a
                    href={pt.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-0.5 text-blue-600 hover:underline"
                  >
                    원문 보기 <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>

        {businessSummary && (
          <details className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
            <summary className="cursor-pointer font-semibold text-slate-800">
              기업 사업 개요 원문 (Business Overview — Yahoo Finance)
            </summary>
            <p className="mt-2 leading-relaxed">{businessSummary}</p>
          </details>
        )}
      </section>

      {/* Data Sources Directory */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-xs space-y-3">
        <div className="flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-slate-700" />
          <h3 className="text-base font-bold text-slate-900">
            데이터 출처 및 외부 리서치 참고 링크
          </h3>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {sources.map((src) => (
            <div
              key={src.name}
              className="rounded-xl border border-slate-200 p-3.5 flex flex-col justify-between gap-2 bg-slate-50/50"
            >
              <div>
                <div className="text-xs font-bold text-slate-900">{src.name}</div>
                <div className="text-[11px] text-slate-600 mt-0.5">{src.role}</div>
              </div>
              <div className="flex items-center justify-between text-[11px] text-slate-500 pt-1 border-t border-slate-100">
                <span>기준일: {src.as_of}</span>
                {src.url && (
                  <a
                    href={src.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-blue-600 hover:underline font-medium"
                  >
                    바로가기 <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
