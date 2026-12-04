from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import HTTPException

from app.config import TTL_ANALYSIS
from app.models import (
    AnalysisResponse,
    AnnualFinancial,
    CompanyHeader,
    SegmentBreakdown,
    SourceAttribution,
    ValuationMetrics,
)
from app.services.cache import get_cached, set_cached
from app.services.market_data import fetch_yfinance_bundle, find_price_near_date
from app.services.qualitative import build_strength_points
from app.services.sec_edgar import (
    extract_10y_sec_financials,
    fetch_10k_segment_breakdown,
    get_latest_10k_info,
    get_submissions,
    lookup_company_by_ticker,
)
from app.services.valuation import compute_fair_value


def _split_multiplier_for_filing(
    filing_date: Optional[str],
    period_end: str,
    splits: list[tuple[str, float]],
) -> float:
    ref_date = filing_date or period_end
    mult = 1.0
    for split_dt, ratio in splits:
        if split_dt > ref_date and split_dt > period_end:
            mult *= ratio
    return mult


def _avg(values: list[Optional[float]]) -> Optional[float]:
    clean = [v for v in values if v is not None]
    if not clean:
        return None
    return round(sum(clean) / len(clean), 2)


def analyze_ticker(ticker: str) -> AnalysisResponse:
    norm = ticker.strip().upper()
    if not norm or len(norm) > 12 or not all(c.isalnum() or c in (".", "-") for c in norm):
        raise HTTPException(
            status_code=400,
            detail=f"유효하지 않은 티커 형식입니다: '{ticker}'. 영문 티커(예: JNJ, AAPL)를 입력해 주세요.",
        )

    cache_key = f"analysis_v1_{norm}"
    cached = get_cached(cache_key, TTL_ANALYSIS)
    if cached is not None:
        resp = AnalysisResponse(**cached)
        resp.cached = True
        return resp

    warnings: list[str] = []
    sec_company = lookup_company_by_ticker(norm)
    yf_bundle = fetch_yfinance_bundle(norm)

    if not sec_company and yf_bundle.get("current_price") is None and not yf_bundle.get("name"):
        raise HTTPException(
            status_code=404,
            detail=(
                f"티커 '{norm}'에 해당하는 기업을 SEC EDGAR 및 Yahoo Finance에서 찾을 수 없습니다. "
                "미국 상장 주식 티커(예: JNJ, AAPL, MSFT)를 확인 후 다시 시도해 주세요."
            ),
        )

    cik = sec_company["cik"] if sec_company else None
    submissions: dict[str, Any] = {}
    sec_rows: list[dict[str, Any]] = []
    latest_10k: Optional[dict[str, str]] = None

    if cik:
        try:
            submissions = get_submissions(cik)
            latest_10k = get_latest_10k_info(submissions, cik)
        except Exception as exc:
            warnings.append(f"SEC EDGAR 기업 제출 정보 조회 중 오류: {exc}")

        try:
            sec_rows = extract_10y_sec_financials(cik)
        except Exception as exc:
            warnings.append(f"SEC EDGAR 10년 재무데이터 추출 중 오류: {exc}")
    else:
        warnings.append("SEC EDGAR CIK 매핑이 없어 Yahoo Finance 보조 지표만 표시합니다.")

    if not sec_rows:
        warnings.append("SEC EDGAR에서 연간 10-K XBRL 재무제표를 충분히 찾지 못했습니다.")

    hist_prices: list[tuple[str, float]] = yf_bundle.get("hist_prices", [])
    splits: list[tuple[str, float]] = yf_bundle.get("splits", [])

    enriched_rows: list[AnnualFinancial] = []
    for row in sec_rows:
        px = find_price_near_date(hist_prices, row["period_end"])
        shares_m = row.get("shares_millions")
        if shares_m and splits:
            shares_m = shares_m * _split_multiplier_for_filing(row.get("filing_date"), row["period_end"], splits)

        per: Optional[float] = None
        pbr: Optional[float] = None
        if px and px > 0 and shares_m and shares_m > 0:
            ni = row.get("net_income")
            eq = row.get("stockholders_equity")
            if ni and ni > 0:
                eps = ni / shares_m
                if eps > 0:
                    per_val = px / eps
                    if 0 < per_val < 200:
                        per = round(per_val, 2)
            if eq and eq > 0:
                bps = eq / shares_m
                if bps > 0:
                    pbr_val = px / bps
                    if 0 < pbr_val < 150:
                        pbr = round(pbr_val, 2)

        row["shares_millions"] = round(shares_m, 2) if shares_m else None
        row["year_end_price"] = px
        row["per"] = per
        row["pbr"] = pbr
        enriched_rows.append(AnnualFinancial(**row))

    per_10y_avg = _avg([r.per for r in enriched_rows])
    pbr_10y_avg = _avg([r.pbr for r in enriched_rows])
    roe_10y_avg = _avg([r.roe_pct for r in enriched_rows])
    roa_10y_avg = _avg([r.roa_pct for r in enriched_rows])

    latest_row = enriched_rows[-1] if enriched_rows else None
    per_current = yf_bundle.get("trailing_pe") or (latest_row.per if latest_row else None)
    pbr_current = yf_bundle.get("price_to_book") or (latest_row.pbr if latest_row else None)
    roe_current = yf_bundle.get("roe_pct") if yf_bundle.get("roe_pct") is not None else (latest_row.roe_pct if latest_row else None)
    roa_current = yf_bundle.get("roa_pct") if yf_bundle.get("roa_pct") is not None else (latest_row.roa_pct if latest_row else None)

    valuation = ValuationMetrics(
        per_current=per_current,
        per_forward=yf_bundle.get("forward_pe"),
        per_10y_avg=per_10y_avg,
        pbr_current=pbr_current,
        pbr_10y_avg=pbr_10y_avg,
        roe_current_pct=roe_current,
        roe_10y_avg_pct=roe_10y_avg,
        roa_current_pct=roa_current,
        roa_10y_avg_pct=roa_10y_avg,
        rsi_14=yf_bundle.get("rsi_14"),
        rsi_signal=yf_bundle.get("rsi_signal"),
        dividend_yield_pct=yf_bundle.get("dividend_yield_pct"),
        beta=yf_bundle.get("beta"),
        per_source=f"현재: Yahoo Finance / 10년 평균: SEC 10-K EPS + 종가 ({yf_bundle['as_of_date']})",
        pbr_source=f"현재: Yahoo Finance / 10년 평균: SEC 10-K BPS + 종가 ({yf_bundle['as_of_date']})",
        roe_roa_source=f"SEC EDGAR Form 10-K + Yahoo Finance ({yf_bundle['as_of_date']})",
        rsi_source=f"Yahoo Finance 일봉 14일 Wilder RSI ({yf_bundle['as_of_date']})",
    )

    fair_value = compute_fair_value(sec_rows, yf_bundle, per_10y_avg)

    if cik and submissions:
        segment_breakdown = fetch_10k_segment_breakdown(
            cik=cik,
            submissions=submissions,
            latest_fiscal_year=latest_row.fiscal_year if latest_row else None,
            latest_revenue_millions=latest_row.revenue if latest_row else None,
        )
    else:
        segment_breakdown = SegmentBreakdown(
            source_label="SEC EDGAR Form 10-K (정보 없음)",
            note="SEC CIK가 없어 사업부 매출 비중을 조회할 수 없습니다.",
        )

    company_name = (
        yf_bundle.get("name")
        or submissions.get("name")
        or (sec_company["name"] if sec_company else norm)
    )
    exchanges = submissions.get("exchanges") or []
    exchange_str = yf_bundle.get("exchange") or (exchanges[0] if exchanges else None)
    if exchange_str and "New York" in exchange_str:
        exchange_str = "NYSE"
    elif exchange_str and "Nasdaq" in exchange_str:
        exchange_str = "NASDAQ"

    sec_browse_url = f"https://www.sec.gov/edgar/browse/?CIK={cik}" if cik else None

    header = CompanyHeader(
        ticker=norm,
        name=company_name,
        exchange=exchange_str,
        cik=cik,
        sector=yf_bundle.get("sector") or submissions.get("sicDescription"),
        industry=yf_bundle.get("industry"),
        current_price=yf_bundle.get("current_price"),
        previous_close=yf_bundle.get("previous_close"),
        price_change=yf_bundle.get("price_change"),
        price_change_pct=yf_bundle.get("price_change_pct"),
        currency=yf_bundle.get("currency", "USD"),
        as_of_date=yf_bundle["as_of_date"],
        market_cap=yf_bundle.get("market_cap"),
        website=yf_bundle.get("website"),
        business_summary=yf_bundle.get("business_summary"),
        source_label=f"Yahoo Finance 실시간 시세 & SEC EDGAR ({yf_bundle['as_of_date']})",
        source_url=sec_browse_url,
    )

    strengths = build_strength_points(
        ticker=norm,
        company_name=company_name,
        cik=cik or "",
        financials=sec_rows,
        valuation=valuation,
        segments=segment_breakdown,
        yf_bundle=yf_bundle,
    )

    data_sources: list[SourceAttribution] = []
    if cik:
        data_sources.append(
            SourceAttribution(
                name=f"SEC EDGAR Form 10-K ({latest_10k['filing_date'] if latest_10k else '최신'})",
                role="1차 핵심 출처 — 10년치 매출·영업이익·FCF·자본·사업부 매출 비중",
                as_of=latest_10k["report_date"] if latest_10k else (latest_row.period_end if latest_row else yf_bundle["as_of_date"]),
                url=(latest_10k["filing_url"] if latest_10k else sec_browse_url),
            )
        )
    data_sources.extend(
        [
            SourceAttribution(
                name="Yahoo Finance (yfinance)",
                role="보조 출처 — 현재가, PER/PBR, 14일 RSI, 애널리스트 컨센서스",
                as_of=yf_bundle["as_of_date"],
                url=f"https://finance.yahoo.com/quote/{norm}",
            ),
            SourceAttribution(
                name="Seeking Alpha (참고 리서치 링크)",
                role="외부 정성 분석 · 밸류에이션 참고",
                as_of=yf_bundle["as_of_date"],
                url=f"https://seekingalpha.com/symbol/{norm}",
            ),
            SourceAttribution(
                name="Morningstar (참고 리서치 링크)",
                role="외부 해자(Moat) · Fair Value 참고",
                as_of=yf_bundle["as_of_date"],
                url=f"https://www.morningstar.com/search?query={norm}",
            ),
            SourceAttribution(
                name="Simply Wall St (참고 리서치 링크)",
                role="외부 DCF · 재무 건전성 시각화 참고",
                as_of=yf_bundle["as_of_date"],
                url=f"https://simplywall.st/search?query={norm}",
            ),
        ]
    )

    result = AnalysisResponse(
        header=header,
        fair_value=fair_value,
        valuation=valuation,
        financials=enriched_rows,
        segment_breakdown=segment_breakdown,
        strengths=strengths,
        data_sources=data_sources,
        warnings=warnings,
        cached=False,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
    set_cached(cache_key, result.model_dump())
    return result
