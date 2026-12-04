from __future__ import annotations

from typing import Any, Optional

from app.models import SegmentBreakdown, StrengthPoint, ValuationMetrics


def build_strength_points(
    ticker: str,
    company_name: str,
    cik: str,
    financials: list[dict[str, Any]],
    valuation: ValuationMetrics,
    segments: SegmentBreakdown,
    yf_bundle: dict[str, Any],
) -> list[StrengthPoint]:
    points: list[StrengthPoint] = []
    sec_url = segments.source_url or f"https://www.sec.gov/edgar/browse/?CIK={cik}"
    yf_url = f"https://finance.yahoo.com/quote/{ticker}"

    # 1. Revenue & Operating Margin consistency
    margins = [r["operating_margin_pct"] for r in financials if r.get("operating_margin_pct") is not None]
    revs = [r["revenue"] for r in financials if r.get("revenue") is not None]
    if margins and revs:
        avg_margin = sum(margins) / len(margins)
        latest_margin = margins[-1]
        rev_growth_str = ""
        if len(revs) >= 2 and revs[0] > 0:
            cagr = ((revs[-1] / revs[0]) ** (1.0 / max(1, len(revs) - 1)) - 1.0) * 100.0
            rev_growth_str = f" · {len(revs)}년 매출 CAGR {cagr:.1f}%"
        points.append(
            StrengthPoint(
                title="장기 수익성 및 영업이익률 유지력",
                summary=(
                    f"{company_name}은(는) 최근 {len(margins)}개 회계연도 평균 영업이익률 {avg_margin:.1f}%"
                    f"(최근 {latest_margin:.1f}%)를 기록하며 안정적인 본업 수익성을 입증했습니다."
                ),
                metric_highlight=f"평균 OPM {avg_margin:.1f}%{rev_growth_str}",
                source_label=f"SEC EDGAR 10-K ({financials[0]['fiscal_year']}–{financials[-1]['fiscal_year']})",
                source_url=sec_url,
            )
        )

    # 2. Free Cash Flow generation
    fcfs = [r["free_cash_flow"] for r in financials if r.get("free_cash_flow") is not None]
    if fcfs and revs:
        positive_years = sum(1 for x in fcfs if x > 0)
        latest_fcf_b = fcfs[-1] / 1000.0
        fcf_margin = (fcfs[-1] / revs[-1] * 100.0) if revs[-1] > 0 else None
        margin_txt = f" (매출 대비 FCF 마진 {fcf_margin:.1f}%)" if fcf_margin is not None else ""
        points.append(
            StrengthPoint(
                title="현금창출력 (Free Cash Flow) 기반 자본 배분 여력",
                summary=(
                    f"최근 {len(fcfs)}년 중 {positive_years}개 연도에서 플러스(+) 잉여현금흐름을 창출했으며, "
                    f"최근 회계연도 FCF는 ${latest_fcf_b:,.1f}B{margin_txt}입니다."
                ),
                metric_highlight=f"최근 FCF ${latest_fcf_b:,.1f}B ({positive_years}/{len(fcfs)}년 흑자)",
                source_label="SEC EDGAR Form 10-K 현금흐름표",
                source_url=sec_url,
            )
        )

    # 3. Capital Efficiency (ROE / ROA)
    if valuation.roe_10y_avg_pct is not None or valuation.roe_current_pct is not None:
        roe_curr = valuation.roe_current_pct
        roe_avg = valuation.roe_10y_avg_pct
        roa_avg = valuation.roa_10y_avg_pct
        points.append(
            StrengthPoint(
                title="높은 자본 효율성 (ROE · ROA)",
                summary=(
                    f"10년 평균 자기자본이익률(ROE) {roe_avg or roe_curr:.1f}%"
                    + (f", 총자산이익률(ROA) {roa_avg:.1f}%" if roa_avg is not None else "")
                    + " 수준으로, 주주 자본 대비 수익 창출 효율이 우수합니다."
                ),
                metric_highlight=f"현재 ROE {roe_curr or '-'}% / 10년 평균 {roe_avg or '-'}%",
                source_label=valuation.roe_roa_source,
                source_url=sec_url,
            )
        )

    # 4. Diversified Business Segments / Blockbuster Products
    if segments.segments:
        top_segs = ", ".join(f"{s.name}({s.share_pct:.1f}%)" for s in segments.segments[:3])
        prod_txt = ""
        if segments.products:
            top_prods = ", ".join(p.name for p in segments.products[:3])
            prod_txt = f" 주요 핵심 제품군({top_prods})이 매출을 견인합니다."
        points.append(
            StrengthPoint(
                title="다각화된 사업 포트폴리오 및 핵심 제품 경쟁력",
                summary=f"공식 10-K 기준 주요 사업부 비중은 {top_segs} 등으로 구성되어 있습니다.{prod_txt}",
                metric_highlight=f"핵심 {len(segments.segments)}개 사업부 · Top 1 비중 {segments.segments[0].share_pct:.1f}%",
                source_label=segments.source_label,
                source_url=segments.source_url,
            )
        )

    # 5. Dividend / Shareholder Return or Sector Positioning
    div_y = yf_bundle.get("dividend_yield_pct")
    sector = yf_bundle.get("sector")
    industry = yf_bundle.get("industry")
    if div_y and div_y > 0:
        points.append(
            StrengthPoint(
                title="주주환원(배당 수익률) 및 시장 포지셔닝",
                summary=(
                    f"{sector or '미국 상장'} ({industry or '-'}) 섹터 내 대표 기업으로, "
                    f"현재 연환산 배당수익률 약 {div_y:.2f}%의 현금 배당을 제공하고 있습니다."
                ),
                metric_highlight=f"배당수익률 {div_y:.2f}%",
                source_label="Yahoo Finance Market Profile",
                source_url=yf_url,
            )
        )
    elif sector:
        points.append(
            StrengthPoint(
                title=f"{sector} 섹터 내 산업 지배력",
                summary=f"{company_name}은(는) {sector} ({industry or '-'}) 산업에서 핵심 시장 지위를 보유하고 있습니다.",
                metric_highlight=f"{sector} · {industry or ''}".strip(" ·"),
                source_label="Yahoo Finance Market Profile",
                source_url=yf_url,
            )
        )

    return points[:5]
