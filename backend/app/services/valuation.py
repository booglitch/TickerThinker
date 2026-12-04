from __future__ import annotations

from typing import Any, Optional

from app.models import DCFAssumptions, FairValueSummary


def _clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def compute_fair_value(
    financials: list[dict[str, Any]],
    yf_bundle: dict[str, Any],
    per_10y_avg: Optional[float],
) -> FairValueSummary:
    current_price: Optional[float] = yf_bundle.get("current_price")
    beta: float = float(yf_bundle.get("beta") or 1.0)
    wacc = _clamp(0.042 + beta * 0.045, 0.072, 0.105)
    terminal_growth = 0.028

    # Shares in millions
    shares_m: Optional[float] = None
    if yf_bundle.get("shares_outstanding"):
        shares_m = float(yf_bundle["shares_outstanding"]) / 1e6
    else:
        for row in reversed(financials):
            if row.get("shares_millions"):
                shares_m = float(row["shares_millions"])
                break

    total_cash_m = float(yf_bundle.get("total_cash") or 0.0) / 1e6
    total_debt_m = float(yf_bundle.get("total_debt") or 0.0) / 1e6
    net_cash_m = total_cash_m - total_debt_m

    # Base FCF: average of recent up to 3 positive annual FCFs to smooth CapEx cycles
    fcf_series = [float(r["free_cash_flow"]) for r in financials if r.get("free_cash_flow") is not None]
    rev_series = [float(r["revenue"]) for r in financials if r.get("revenue") is not None]

    dcf_fair_value: Optional[float] = None
    dcf_upside_pct: Optional[float] = None
    dcf_assumptions: Optional[DCFAssumptions] = None

    positive_fcfs = [x for x in fcf_series[-3:] if x > 0]
    if positive_fcfs and shares_m and shares_m > 0:
        base_fcf = sum(positive_fcfs) / len(positive_fcfs)

        # Historical CAGR from earliest positive FCF (>=4y ago) or revenue CAGR
        growth = 0.06
        pos_all = [(r["fiscal_year"], float(r["free_cash_flow"])) for r in financials if (r.get("free_cash_flow") or 0) > 0]
        if len(pos_all) >= 4:
            y0, f0 = pos_all[0]
            y1, f1 = pos_all[-1]
            span = max(1, y1 - y0)
            growth = (f1 / f0) ** (1.0 / span) - 1.0
        elif len(rev_series) >= 4 and rev_series[0] > 0:
            span = max(1, len(rev_series) - 1)
            growth = (rev_series[-1] / rev_series[0]) ** (1.0 / span) - 1.0

        projected_cagr = _clamp(growth, 0.03, 0.14)

        # 10-year 2-stage DCF: Years 1-5 at projected_cagr, Years 6-10 linear fade to terminal_growth
        pv_fcfs = 0.0
        fcf_t = base_fcf
        for yr in range(1, 11):
            if yr <= 5:
                g_yr = projected_cagr
            else:
                fade_weight = (yr - 5) / 5.0
                g_yr = projected_cagr * (1.0 - fade_weight) + terminal_growth * fade_weight
            fcf_t = fcf_t * (1.0 + g_yr)
            pv_fcfs += fcf_t / ((1.0 + wacc) ** yr)

        terminal_val = (fcf_t * (1.0 + terminal_growth)) / (wacc - terminal_growth)
        pv_terminal = terminal_val / ((1.0 + wacc) ** 10)
        equity_value_m = pv_fcfs + pv_terminal + net_cash_m

        if equity_value_m > 0:
            dcf_fair_value = round(equity_value_m / shares_m, 2)
            if current_price and current_price > 0:
                dcf_upside_pct = round(((dcf_fair_value - current_price) / current_price) * 100.0, 2)
            dcf_assumptions = DCFAssumptions(
                base_fcf_millions=round(base_fcf, 1),
                projected_fcf_cagr_pct=round(projected_cagr * 100.0, 2),
                wacc_pct=round(wacc * 100.0, 2),
                terminal_growth_pct=round(terminal_growth * 100.0, 2),
                net_cash_millions=round(net_cash_m, 1),
                shares_millions=round(shares_m, 2),
            )

    # Historical Multiple-based Fair Value (10y Avg PER × Latest EPS)
    multiple_fair_value: Optional[float] = None
    multiple_upside_pct: Optional[float] = None
    multiple_note: Optional[str] = None
    latest_ni = financials[-1].get("net_income") if financials else None
    if per_10y_avg and per_10y_avg > 0 and latest_ni and latest_ni > 0 and shares_m and shares_m > 0:
        latest_eps = latest_ni / shares_m
        capped_per = _clamp(per_10y_avg, 8.0, 35.0)
        multiple_fair_value = round(latest_eps * capped_per, 2)
        if current_price and current_price > 0:
            multiple_upside_pct = round(((multiple_fair_value - current_price) / current_price) * 100.0, 2)
        multiple_note = f"10년 평균 PER({capped_per:.1f}x) × 최근 EPS(${latest_eps:.2f})"

    ext_mean = yf_bundle.get("target_mean")
    ext_upside = None
    if ext_mean and current_price and current_price > 0:
        ext_upside = round(((ext_mean - current_price) / current_price) * 100.0, 2)

    return FairValueSummary(
        current_price=current_price,
        dcf_fair_value=dcf_fair_value,
        dcf_upside_pct=dcf_upside_pct,
        dcf_assumptions=dcf_assumptions,
        multiple_fair_value=multiple_fair_value,
        multiple_upside_pct=multiple_upside_pct,
        multiple_method_note=multiple_note,
        external_target_mean=ext_mean,
        external_target_low=yf_bundle.get("target_low"),
        external_target_high=yf_bundle.get("target_high"),
        analyst_count=yf_bundle.get("analyst_count"),
        external_upside_pct=ext_upside,
        recommendation=yf_bundle.get("recommendation"),
        dcf_source="자체 DCF 모델 (SEC EDGAR 10-K FCF + Yahoo Finance Beta/순현금)",
        external_source="Yahoo Finance 애널리스트 목표주가 컨센서스",
    )
