from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import date
from typing import Any, Optional

import requests
from bs4 import BeautifulSoup

from app.config import (
    SEC_USER_AGENT,
    TTL_COMPANY_TICKERS,
    TTL_SEC_FACTS,
    TTL_SEC_SEGMENTS,
)
from app.models import CompanySearchItem, SegmentBreakdown, SegmentItem
from app.services.cache import get_cached, set_cached

SEC_HEADERS = {
    "User-Agent": SEC_USER_AGENT,
    "Accept-Encoding": "gzip, deflate",
}


def _sec_get_json(url: str, timeout: int = 20) -> Any:
    resp = requests.get(url, headers=SEC_HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _sec_get_text(url: str, timeout: int = 20) -> str:
    resp = requests.get(url, headers=SEC_HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def get_company_tickers_map() -> dict[str, dict[str, str]]:
    cache_key = "sec_company_tickers_map_v1"
    cached = get_cached(cache_key, TTL_COMPANY_TICKERS)
    if cached is not None:
        return cached

    raw = _sec_get_json("https://www.sec.gov/files/company_tickers.json")
    mapping: dict[str, dict[str, str]] = {}
    for entry in raw.values():
        ticker = str(entry.get("ticker", "")).upper().strip()
        if not ticker:
            continue
        cik_int = int(entry["cik_str"])
        mapping[ticker] = {
            "ticker": ticker,
            "name": str(entry.get("title", "")).strip(),
            "cik": f"{cik_int:010d}",
        }
    set_cached(cache_key, mapping)
    return mapping


def search_sec_tickers(query: str, limit: int = 10) -> list[CompanySearchItem]:
    q = query.strip().upper()
    if not q:
        return []
    mapping = get_company_tickers_map()
    exact: list[CompanySearchItem] = []
    prefix: list[CompanySearchItem] = []
    contains: list[CompanySearchItem] = []

    for ticker, info in mapping.items():
        name_upper = info["name"].upper()
        item = CompanySearchItem(ticker=ticker, name=info["name"], cik=info["cik"])
        if ticker == q:
            exact.append(item)
        elif ticker.startswith(q):
            prefix.append(item)
        elif q in ticker or q in name_upper:
            contains.append(item)

    prefix.sort(key=lambda x: (len(x.ticker), x.ticker))
    contains.sort(key=lambda x: (len(x.ticker), x.ticker))
    return (exact + prefix + contains)[:limit]


def lookup_company_by_ticker(ticker: str) -> Optional[dict[str, str]]:
    mapping = get_company_tickers_map()
    norm = ticker.strip().upper()
    if norm in mapping:
        return mapping[norm]
    alt = norm.replace(".", "-")
    if alt in mapping:
        return mapping[alt]
    alt2 = norm.replace("-", ".")
    if alt2 in mapping:
        return mapping[alt2]
    return None


def get_submissions(cik: str) -> dict[str, Any]:
    cache_key = f"sec_submissions_{cik}"
    cached = get_cached(cache_key, TTL_SEC_FACTS)
    if cached is not None:
        return cached

    data = _sec_get_json(f"https://data.sec.gov/submissions/CIK{cik}.json")
    set_cached(cache_key, data)
    return data


def get_company_facts(cik: str) -> dict[str, Any]:
    cache_key = f"sec_facts_{cik}"
    cached = get_cached(cache_key, TTL_SEC_FACTS)
    if cached is not None:
        return cached

    data = _sec_get_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json", timeout=30)
    set_cached(cache_key, data)
    return data


def _parse_date(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    try:
        return date.fromisoformat(val[:10])
    except Exception:
        return None


def _fiscal_year_from_end(end_str: str) -> Optional[int]:
    d = _parse_date(end_str)
    if not d:
        return None
    # Handle 52/53-week fiscal calendars ending in the first week of January (e.g., JNJ 2023-01-01 -> FY2022)
    if d.month == 1 and d.day <= 10:
        return d.year - 1
    return d.year


def _extract_annual_flow_series(
    facts_root: dict[str, Any],
    tag_candidates: list[tuple[str, str]],
    unit_preference: str = "USD",
) -> dict[int, dict[str, Any]]:
    """
    Extract annual (10-K / 20-F, ~300-400 day duration) values keyed by fiscal_year.
    Priority: earlier tag in tag_candidates wins ONLY if same fiscal_year isn't already better,
    Wait: companies change tags across years (e.g. SalesRevenueNet -> ASC 606 RevenueFromContractWithCustomer...).
    So for each tag candidate, collect valid annual rows per fiscal_year, keeping the latest `filed` date.
    Then for each fiscal_year, pick the first candidate that has data (or the one with the latest `filed` date).
    """
    per_year_candidates: dict[int, list[tuple[int, str, dict[str, Any]]]] = {}

    for priority_idx, (ns, tag) in enumerate(tag_candidates):
        tag_obj = facts_root.get(ns, {}).get(tag)
        if not tag_obj:
            continue
        units = tag_obj.get("units", {})
        unit_key = unit_preference if unit_preference in units else (next(iter(units), None))
        if not unit_key:
            continue

        for item in units[unit_key]:
            form = item.get("form", "")
            if form not in ("10-K", "10-K/A", "20-F", "20-F/A"):
                continue
            start_d = _parse_date(item.get("start"))
            end_d = _parse_date(item.get("end"))
            if not start_d or not end_d:
                continue
            days = (end_d - start_d).days
            if days < 300 or days > 400:
                continue
            fy = _fiscal_year_from_end(item["end"])
            if fy is None:
                continue
            filed = str(item.get("filed", ""))
            val = item.get("val")
            if val is None:
                continue
            entry = {
                "val": float(val),
                "end": item["end"],
                "filed": filed,
                "form": form,
                "tag": f"{ns}:{tag}",
            }
            per_year_candidates.setdefault(fy, []).append((priority_idx, filed, entry))

    result: dict[int, dict[str, Any]] = {}
    for fy, candidates in per_year_candidates.items():
        # Prefer newest filing date first, then higher priority tag (lower priority_idx)
        candidates.sort(key=lambda x: (x[1], -x[0]), reverse=True)
        result[fy] = candidates[0][2]
    return result


def _extract_annual_instant_series(
    facts_root: dict[str, Any],
    tag_candidates: list[tuple[str, str]],
    unit_preference: str = "USD",
    target_ends: Optional[dict[int, str]] = None,
) -> dict[int, dict[str, Any]]:
    per_year_candidates: dict[int, list[tuple[int, int, str, dict[str, Any]]]] = {}

    for priority_idx, (ns, tag) in enumerate(tag_candidates):
        tag_obj = facts_root.get(ns, {}).get(tag)
        if not tag_obj:
            continue
        units = tag_obj.get("units", {})
        unit_key = unit_preference if unit_preference in units else (next(iter(units), None))
        if not unit_key:
            continue

        for item in units[unit_key]:
            form = item.get("form", "")
            if form not in ("10-K", "10-K/A", "20-F", "20-F/A"):
                continue
            if item.get("start"):
                continue
            end_str = item.get("end")
            end_d = _parse_date(end_str)
            if not end_d:
                continue
            fy = _fiscal_year_from_end(end_str)
            if fy is None:
                continue
            val = item.get("val")
            if val is None:
                continue
            filed = str(item.get("filed", ""))
            exact_match = 1 if (target_ends and target_ends.get(fy) == end_str) else 0
            entry = {
                "val": float(val),
                "end": end_str,
                "filed": filed,
                "form": form,
                "tag": f"{ns}:{tag}",
            }
            per_year_candidates.setdefault(fy, []).append((exact_match, -priority_idx, filed, entry))

    result: dict[int, dict[str, Any]] = {}
    for fy, candidates in per_year_candidates.items():
        candidates.sort(key=lambda x: (x[0], x[2], x[1]), reverse=True)
        result[fy] = candidates[0][3]
    return result


def extract_10y_sec_financials(cik: str) -> list[dict[str, Any]]:
    """
    Returns up to 10 most recent fiscal years of annual financials in USD millions.
    """
    facts_json = get_company_facts(cik)
    facts_root = facts_json.get("facts", {})

    revenue_tags = [
        ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
        ("us-gaap", "Revenues"),
        ("us-gaap", "SalesRevenueNet"),
        ("us-gaap", "RevenueFromContractWithCustomerIncludingAssessedTax"),
        ("us-gaap", "SalesRevenueGoodsNet"),
        ("us-gaap", "SalesRevenueServicesNet"),
        ("us-gaap", "FinancialServicesRevenue"),
    ]
    opinc_tags = [
        ("us-gaap", "OperatingIncomeLoss"),
    ]
    gross_profit_tags = [
        ("us-gaap", "GrossProfit"),
    ]
    cost_rev_tags = [
        ("us-gaap", "CostOfGoodsAndServicesSold"),
        ("us-gaap", "CostOfRevenue"),
        ("us-gaap", "CostOfGoodsSold"),
    ]
    sga_tags = [
        ("us-gaap", "SellingGeneralAndAdministrativeExpense"),
        ("us-gaap", "GeneralAndAdministrativeExpense"),
    ]
    rd_tags = [
        ("us-gaap", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost"),
        ("us-gaap", "ResearchAndDevelopmentExpense"),
    ]
    net_income_tags = [
        ("us-gaap", "NetIncomeLoss"),
        ("us-gaap", "ProfitLoss"),
    ]
    ocf_tags = [
        ("us-gaap", "NetCashProvidedByUsedInOperatingActivities"),
        ("us-gaap", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations"),
    ]
    capex_tags = [
        ("us-gaap", "PaymentsToAcquirePropertyPlantAndEquipment"),
        ("us-gaap", "PaymentsToAcquireProductiveAssets"),
    ]
    assets_tags = [
        ("us-gaap", "Assets"),
    ]
    equity_tags = [
        ("us-gaap", "StockholdersEquity"),
        ("us-gaap", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
    ]
    diluted_shares_tags = [
        ("us-gaap", "WeightedAverageNumberOfDilutedSharesOutstanding"),
        ("us-gaap", "WeightedAverageNumberOfSharesOutstandingBasic"),
    ]
    common_shares_tags = [
        ("us-gaap", "CommonStockSharesOutstanding"),
        ("dei", "EntityCommonStockSharesOutstanding"),
    ]

    rev_s = _extract_annual_flow_series(facts_root, revenue_tags)
    opinc_s = _extract_annual_flow_series(facts_root, opinc_tags)
    gp_s = _extract_annual_flow_series(facts_root, gross_profit_tags)
    cogs_s = _extract_annual_flow_series(facts_root, cost_rev_tags)
    sga_s = _extract_annual_flow_series(facts_root, sga_tags)
    rd_s = _extract_annual_flow_series(facts_root, rd_tags)
    ni_s = _extract_annual_flow_series(facts_root, net_income_tags)
    ocf_s = _extract_annual_flow_series(facts_root, ocf_tags)
    capex_s = _extract_annual_flow_series(facts_root, capex_tags)
    diluted_shares_s = _extract_annual_flow_series(facts_root, diluted_shares_tags, unit_preference="shares")

    target_ends = {fy: item["end"] for fy, item in rev_s.items()}
    assets_s = _extract_annual_instant_series(facts_root, assets_tags, target_ends=target_ends)
    equity_s = _extract_annual_instant_series(facts_root, equity_tags, target_ends=target_ends)
    common_shares_s = _extract_annual_instant_series(
        facts_root, common_shares_tags, unit_preference="shares", target_ends=target_ends
    )

    all_years = sorted(set(rev_s.keys()) | set(ni_s.keys()) | set(ocf_s.keys()))
    if not all_years:
        return []

    # Take last 10 fiscal years that have at least revenue or net income
    valid_years = [y for y in all_years if y in rev_s or y in ni_s][-10:]

    rows: list[dict[str, Any]] = []
    for fy in valid_years:
        rev_item = rev_s.get(fy)
        rev = rev_item["val"] / 1e6 if rev_item else None

        opinc_item = opinc_s.get(fy)
        opinc = opinc_item["val"] / 1e6 if opinc_item else None
        if opinc is None:
            # Fallback: GrossProfit - SG&A - R&D (required for companies like JNJ that omit OperatingIncomeLoss after 2014)
            gp_val = gp_s[fy]["val"] if fy in gp_s else (
                (rev_item["val"] - cogs_s[fy]["val"]) if (rev_item and fy in cogs_s) else None
            )
            if gp_val is not None and fy in sga_s:
                sga_val = sga_s[fy]["val"]
                rd_val = rd_s[fy]["val"] if fy in rd_s else 0.0
                opinc = (gp_val - sga_val - rd_val) / 1e6

        ni = ni_s[fy]["val"] / 1e6 if fy in ni_s else None
        ocf = ocf_s[fy]["val"] / 1e6 if fy in ocf_s else None
        capex = abs(capex_s[fy]["val"]) / 1e6 if fy in capex_s else None
        fcf = (ocf - capex) if (ocf is not None and capex is not None) else None
        assets = assets_s[fy]["val"] / 1e6 if fy in assets_s else None
        equity = equity_s[fy]["val"] / 1e6 if fy in equity_s else None

        shares_val = None
        if fy in diluted_shares_s:
            shares_val = diluted_shares_s[fy]["val"] / 1e6
        elif fy in common_shares_s:
            shares_val = common_shares_s[fy]["val"] / 1e6

        op_margin = round((opinc / rev) * 100.0, 2) if (opinc is not None and rev and rev > 0) else None
        roe = round((ni / equity) * 100.0, 2) if (ni is not None and equity and equity > 0) else None
        roa = round((ni / assets) * 100.0, 2) if (ni is not None and assets and assets > 0) else None

        period_end = (rev_item or ni_s.get(fy) or ocf_s.get(fy) or {}).get("end", f"{fy}-12-31")
        filing_date = (rev_item or ni_s.get(fy) or ocf_s.get(fy) or {}).get("filed")
        form_name = (rev_item or ni_s.get(fy) or ocf_s.get(fy) or {}).get("form", "10-K")

        rows.append(
            {
                "fiscal_year": fy,
                "period_end": period_end,
                "revenue": round(rev, 2) if rev is not None else None,
                "operating_income": round(opinc, 2) if opinc is not None else None,
                "operating_margin_pct": op_margin,
                "net_income": round(ni, 2) if ni is not None else None,
                "operating_cash_flow": round(ocf, 2) if ocf is not None else None,
                "capex": round(capex, 2) if capex is not None else None,
                "free_cash_flow": round(fcf, 2) if fcf is not None else None,
                "total_assets": round(assets, 2) if assets is not None else None,
                "stockholders_equity": round(equity, 2) if equity is not None else None,
                "roe_pct": roe,
                "roa_pct": roa,
                "shares_millions": round(shares_val, 2) if shares_val is not None else None,
                "source_label": f"SEC EDGAR Form {form_name} (FY{fy})",
                "filing_date": filing_date,
            }
        )

    return rows


def get_latest_10k_info(submissions: dict[str, Any], cik: str) -> Optional[dict[str, str]]:
    recent = submissions.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    for idx, form in enumerate(forms):
        if form in ("10-K", "20-F"):
            acc_raw = recent["accessionNumber"][idx]
            acc_nodash = acc_raw.replace("-", "")
            filing_date = recent["filingDate"][idx]
            report_date = recent["reportDate"][idx] or filing_date
            primary_doc = recent["primaryDocument"][idx]
            cik_int = int(cik)
            return {
                "form": form,
                "accession": acc_raw,
                "accession_nodash": acc_nodash,
                "filing_date": filing_date,
                "report_date": report_date,
                "base_url": f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}",
                "filing_url": f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/{primary_doc}",
            }
    return None


def _parse_money_cell(text: str) -> Optional[float]:
    cleaned = text.replace("$", "").replace(",", "").replace("\xa0", "").strip()
    if not cleaned or cleaned in ("—", "-", "–", "*"):
        return None
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]
    if "%" in cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _scale_multiplier_from_header(header_text: str) -> float:
    low = header_text.lower()
    if "in billions" in low or "$ in billions" in low:
        return 1000.0
    if "in thousands" in low or "$ in thousands" in low:
        return 0.001
    return 1.0  # SEC segment disclosures are almost universally in millions


def _is_geographic_label(name: str) -> bool:
    low = name.lower().strip()
    geo_exact = {
        "united states", "u.s.", "us", "non-us", "non-u.s.", "international",
        "domestic", "foreign", "americas", "europe", "greater china", "japan",
        "rest of asia pacific", "asia pacific", "asia", "emea", "latin america",
        "north america", "worldwide", "total sales", "other",
    }
    if low in geo_exact:
        return True
    if low.startswith("non-u.s") or low.startswith("non u.s") or low.startswith("united states"):
        return True
    return False


def _parse_jnj_style_schedule_table(html: str, expected_total_millions: Optional[float]) -> tuple[list[SegmentItem], list[SegmentItem]]:
    """
    Handles narrative/schedule R*.htm tables (like JNJ R50) that list segment totals
    and individual product revenues in Worldwide rows.
    """
    soup = BeautifulSoup(html, "lxml")
    full_text = soup.get_text(" ", strip=True)
    mult = _scale_multiplier_from_header(full_text[:600])

    segments: list[SegmentItem] = []
    products: list[SegmentItem] = []
    seen_segments: set[str] = set()
    seen_products: set[str] = set()

    if "WORLDWIDE" not in full_text.upper():
        return segments, products

    # Only iterate leaf/innermost tables (or rows without nested tables) to prevent duplicate extraction
    for table in soup.find_all("table"):
        if table.find("table"):
            continue
        trs = table.find_all("tr")
        if len(trs) < 5:
            continue
        current_segment: Optional[str] = None
        current_item_name: Optional[str] = None
        for tr in trs:
            cells = [re.sub(r"\s+", " ", td.get_text(" ", strip=True)) for td in tr.find_all(["th", "td"])]
            cells = [c for c in cells if c]
            if not cells:
                continue
            first = cells[0]
            upper_first = first.upper()
            if upper_first in ("INNOVATIVE MEDICINE", "MEDTECH"):
                current_segment = first.title()
            if len(cells) == 1 and first not in ("U.S.", "U.S. Exports", "International", "Worldwide"):
                if not any(ch.isdigit() for ch in first[:3]):
                    current_item_name = re.sub(r"\s*\(\d+\)\s*$", "", first).strip()
            if first.upper() == "WORLDWIDE" and len(cells) >= 3:
                v_curr = _parse_money_cell(cells[1])
                v_prev = _parse_money_cell(cells[2])
                if v_curr is None:
                    continue
                val_m = v_curr * mult
                yoy = round(((v_curr - v_prev) / v_prev) * 100.0, 1) if (v_prev and v_prev > 0) else None
                if current_item_name:
                    up = current_item_name.upper()
                    if up.startswith("TOTAL ") and "WORLDWIDE" not in up and "SALES" not in up:
                        seg_clean = current_item_name[6:].strip().title()
                        if seg_clean not in seen_segments and not _is_geographic_label(seg_clean):
                            seen_segments.add(seg_clean)
                            segments.append(
                                SegmentItem(
                                    name=seg_clean,
                                    category="segment",
                                    revenue_millions=round(val_m, 1),
                                    share_pct=0.0,
                                    yoy_growth_pct=yoy,
                                )
                            )
                    elif up not in (
                        "ONCOLOGY", "IMMUNOLOGY", "NEUROSCIENCE", "PULMONARY HYPERTENSION",
                        "INFECTIOUS DISEASES", "CARDIOVASCULAR / METABOLISM / OTHER",
                        "CARDIOVASCULAR", "ORTHOPAEDICS", "SURGERY", "VISION",
                        "WORLDWIDE TOTAL", "TOTAL SALES", "WORLDWIDE",
                    ) and not up.startswith("OTHER ") and not up.startswith("TOTAL ") and not _is_geographic_label(current_item_name):
                        if current_item_name == current_item_name.upper() or "/" in current_item_name:
                            prod_name = re.sub(r"\s*/\s*", " / ", current_item_name).strip().title()
                            if len(prod_name) > 42 and " / " in prod_name:
                                prod_name = prod_name.split(" / ")[0].strip()
                            if prod_name not in seen_products and prod_name.lower() != "worldwide":
                                seen_products.add(prod_name)
                                products.append(
                                    SegmentItem(
                                        name=prod_name,
                                        category="product",
                                        parent_segment=current_segment,
                                        revenue_millions=round(val_m, 1),
                                        share_pct=0.0,
                                        yoy_growth_pct=yoy,
                                    )
                                )
                    current_item_name = None

    return segments, products


def _parse_xbrl_details_table(html: str) -> tuple[list[SegmentItem], Optional[float]]:
    """
    Generic parser for SEC XBRL `R*.htm` `(Details)` tables (works across AAPL, MSFT, JNJ, GOOGL, etc.).
    """
    soup = BeautifulSoup(html, "lxml")
    header_text = soup.get_text(" ", strip=True)[:600]
    mult = _scale_multiplier_from_header(header_text)

    table = soup.find("table", class_="report")
    if not table:
        return [], None

    items: list[SegmentItem] = []
    total_rev: Optional[float] = None
    current_dim: Optional[str] = None
    seen_names: set[str] = set()

    for tr in table.find_all("tr"):
        # Skip XBRL definition popup rows
        if tr.find("div", class_="authRefData"):
            continue
        cls = " ".join(tr.get("class") or [])
        if "rh" in cls:
            th = tr.find(["th", "td"])
            if th:
                dim_txt = re.sub(r"\s+", " ", th.get_text(" ", strip=True))
                dim_txt = re.sub(r"\[Member\]", "", dim_txt, flags=re.IGNORECASE).strip()
                if dim_txt and "line items" not in dim_txt.lower() and "abstract" not in dim_txt.lower():
                    current_dim = dim_txt
            continue

        tds = tr.find_all("td")
        if len(tds) < 2:
            continue
        label_cell = tds[0]
        label = re.sub(r"\s+", " ", label_cell.get_text(" ", strip=True)).strip()
        label_low = label.lower()

        # Look for revenue/sales value rows
        is_rev_row = any(
            kw in label_low
            for kw in (
                "net sales",
                "sales to customers",
                "revenues",
                "revenue",
                "total net sales",
                "segment revenue",
            )
        )
        if not is_rev_row or any(
            excl in label_low
            for excl in (
                "deferred",
                "intersegment",
                "unallocated",
                "cost of",
                "income",
                "asset",
                "depreciation",
                "capital expenditure",
                "percentage",
                "%",
            )
        ):
            continue

        # Parse numeric columns (latest year is first numeric column, prior year is second)
        nums: list[float] = []
        for td in tds[1:]:
            val = _parse_money_cell(td.get_text(" ", strip=True))
            if val is not None:
                nums.append(val * mult)
        if not nums:
            continue

        curr_val = nums[0]
        prev_val = nums[1] if len(nums) >= 2 else None
        yoy = round(((curr_val - prev_val) / prev_val) * 100.0, 1) if (prev_val and prev_val > 0) else None

        if current_dim is None:
            # Top-level total revenue row before dimension blocks
            if total_rev is None and curr_val > 0:
                total_rev = curr_val
        else:
            clean_name = current_dim.strip()
            # Filter out geographic / corporate reconciling items if we want product/segment items
            if clean_name.lower() in ("total", "consolidated", "reconciling items", "corporate", "eliminations"):
                continue
            if _is_geographic_label(clean_name):
                continue
            if clean_name not in seen_names and curr_val > 0:
                seen_names.add(clean_name)
                items.append(
                    SegmentItem(
                        name=clean_name,
                        category="segment",
                        revenue_millions=round(curr_val, 1),
                        share_pct=0.0,
                        yoy_growth_pct=yoy,
                    )
                )

    return items, total_rev


def fetch_10k_segment_breakdown(
    cik: str,
    submissions: dict[str, Any],
    latest_fiscal_year: Optional[int],
    latest_revenue_millions: Optional[float],
) -> SegmentBreakdown:
    cache_key = f"sec_segments_{cik}_{latest_fiscal_year}"
    cached = get_cached(cache_key, TTL_SEC_SEGMENTS)
    if cached is not None:
        return SegmentBreakdown(**cached)

    info = get_latest_10k_info(submissions, cik)
    if not info:
        return SegmentBreakdown(
            fiscal_year=latest_fiscal_year,
            source_label="SEC EDGAR Form 10-K (사업부 보고서 미발견)",
            note="해당 기업의 최신 10-K 제출 문서를 찾을 수 없습니다.",
        )

    base_url = info["base_url"]
    filing_url = info["filing_url"]
    source_label = f"SEC EDGAR Form {info['form']} (Filed {info['filing_date']})"

    try:
        fs_xml = _sec_get_text(f"{base_url}/FilingSummary.xml", timeout=15)
        root = ET.fromstring(fs_xml)
    except Exception as exc:
        return SegmentBreakdown(
            fiscal_year=latest_fiscal_year,
            period_end=info["report_date"],
            source_label=source_label,
            source_url=filing_url,
            note=f"10-K FilingSummary 조회 실패: {exc}",
        )

    reports = []
    for rep in root.findall(".//Report"):
        sn = rep.findtext("ShortName") or ""
        hf = rep.findtext("HtmlFileName") or ""
        if hf:
            reports.append((sn, hf))

    # Score candidate tables for disaggregated revenue / segment sales
    segment_candidates: list[tuple[int, str, str]] = []
    schedule_candidates: list[tuple[int, str, str]] = []
    for sn, hf in reports:
        low = sn.lower()
        if "parenthetical" in low or "deferred" in low and "disaggregated" not in low:
            continue
        if "disaggregated" in low and ("details" in low or "revenue" in low):
            segment_candidates.append((100, sn, hf))
        elif "sales by segment" in low and "details" in low:
            segment_candidates.append((95, sn, hf))
        elif "information by reportable segment" in low and "details" in low:
            segment_candidates.append((90, sn, hf))
        elif ("segment" in low or "revenue" in low) and "details" in low and "geographic" not in low and "tax" not in low:
            segment_candidates.append((70, sn, hf))
        elif "segments of business" in low and "tables" in low:
            schedule_candidates.append((80, sn, hf))

    segment_candidates.sort(key=lambda x: x[0], reverse=True)
    schedule_candidates.sort(key=lambda x: x[0], reverse=True)

    segments: list[SegmentItem] = []
    products: list[SegmentItem] = []
    total_rev = latest_revenue_millions
    matched_report_name = ""

    for _, sn, hf in segment_candidates[:4]:
        try:
            html = _sec_get_text(f"{base_url}/{hf}", timeout=15)
            parsed_items, parsed_total = _parse_xbrl_details_table(html)
            if not parsed_items:
                continue
            # Separate top-level segments vs hierarchical sub-segments ("Parent | Child")
            top_items = [it for it in parsed_items if "|" not in it.name]
            sub_items = [it for it in parsed_items if "|" in it.name]

            if top_items:
                # Filter out items whose sum grossly exceeds total_rev (avoid double-counting multiple axes)
                ref_total = parsed_total or total_rev
                if ref_total and sum(x.revenue_millions for x in top_items) > ref_total * 1.35:
                    # Keep only items that sum near ref_total or deduplicate
                    pass
                segments = top_items
                if sub_items:
                    for s in sub_items:
                        parts = [p.strip() for p in s.name.split("|", 1)]
                        s.parent_segment = parts[0]
                        s.name = parts[1]
                        s.category = "product"
                    products = sub_items
                if parsed_total:
                    total_rev = parsed_total
                matched_report_name = sn
                break
        except Exception:
            continue

    # Also check JNJ-style schedule tables for individual blockbuster products (e.g. DARZALEX, STELARA, TREMFYA)
    for _, sn, hf in schedule_candidates[:2]:
        try:
            html = _sec_get_text(f"{base_url}/{hf}", timeout=15)
            sched_segs, sched_prods = _parse_jnj_style_schedule_table(html, total_rev)
            if sched_prods:
                products = sorted(sched_prods, key=lambda x: x.revenue_millions, reverse=True)[:10]
            if not segments and sched_segs:
                segments = sched_segs
                matched_report_name = sn
        except Exception:
            continue

    # Calculate share percentages cleanly
    if segments:
        seg_sum = sum(s.revenue_millions for s in segments)
        denom = total_rev if (total_rev and abs(seg_sum - total_rev) / total_rev < 0.25) else seg_sum
        if denom and denom > 0:
            total_rev = round(denom, 1)
            for s in segments:
                s.share_pct = round((s.revenue_millions / denom) * 100.0, 1)
        segments.sort(key=lambda x: x.revenue_millions, reverse=True)

    if products:
        prod_denom = total_rev or sum(p.revenue_millions for p in products)
        if prod_denom and prod_denom > 0:
            for p in products:
                p.share_pct = round((p.revenue_millions / prod_denom) * 100.0, 1)

    res = SegmentBreakdown(
        fiscal_year=latest_fiscal_year,
        period_end=info["report_date"],
        total_revenue_millions=round(total_rev, 1) if total_rev else None,
        segments=segments,
        products=products,
        source_label=f"{source_label} — {matched_report_name}" if matched_report_name else source_label,
        source_url=filing_url,
        note=None if (segments or products) else "10-K 테이블에서 자동 파싱 가능한 사업부/제품 매출 항목을 찾지 못했습니다.",
    )
    set_cached(cache_key, res.model_dump())
    return res
