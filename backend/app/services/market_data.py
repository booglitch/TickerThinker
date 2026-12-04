from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

import numpy as np
import pandas as pd
import yfinance as yf

from app.config import TTL_MARKET_QUOTE
from app.services.cache import get_cached, set_cached


def compute_wilder_rsi(closes: pd.Series, period: int = 14) -> Optional[float]:
    if closes is None or len(closes) < period + 2:
        return None
    delta = closes.diff().dropna()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    # Wilder's exponential moving average (alpha = 1 / period)
    avg_gain = gain.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, min_periods=period, adjust=False).mean()

    last_gain = float(avg_gain.iloc[-1])
    last_loss = float(avg_loss.iloc[-1])
    if last_loss == 0.0:
        return 100.0 if last_gain > 0 else 50.0
    rs = last_gain / last_loss
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return round(float(rsi), 2)


def rsi_signal_label(rsi: Optional[float]) -> Optional[str]:
    if rsi is None:
        return None
    if rsi >= 70:
        return "과매수 구간 (≥70)"
    if rsi <= 30:
        return "과매도 구간 (≤30)"
    return "중립 구간 (30~70)"


def fetch_yfinance_bundle(ticker: str) -> dict[str, Any]:
    norm = ticker.strip().upper()
    cache_key = f"yf_bundle_{norm}"
    cached = get_cached(cache_key, TTL_MARKET_QUOTE)
    if cached is not None:
        return cached

    t = yf.Ticker(norm)
    info: dict[str, Any] = {}
    try:
        info = t.info or {}
    except Exception:
        info = {}

    fast: dict[str, Any] = {}
    try:
        fi = t.fast_info
        for k in ("lastPrice", "previousClose", "marketCap", "shares", "currency", "exchange"):
            try:
                val = fi.get(k) if hasattr(fi, "get") else getattr(fi, k, None)
                if val is not None:
                    fast[k] = val
            except Exception:
                pass
    except Exception:
        pass

    current_price = info.get("currentPrice") or info.get("regularMarketPrice") or fast.get("lastPrice")
    prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose") or fast.get("previousClose")

    # Fetch 12 years of daily history for RSI(14) & historical fiscal year-end prices
    hist_prices: list[tuple[str, float]] = []
    splits_list: list[tuple[str, float]] = []
    rsi_14: Optional[float] = None
    as_of_date = date.today().isoformat()
    try:
        sp = t.splits
        if sp is not None and not sp.empty:
            for dt, ratio in sp.items():
                if float(ratio) > 0:
                    splits_list.append((dt.strftime("%Y-%m-%d"), float(ratio)))
    except Exception:
        pass
    try:
        hist = t.history(period="12y", interval="1d", auto_adjust=False)
        if hist is not None and not hist.empty and "Close" in hist.columns:
            closes = hist["Close"].dropna()
            if not closes.empty:
                last_dt = closes.index[-1]
                as_of_date = last_dt.strftime("%Y-%m-%d")
                if current_price is None:
                    current_price = float(closes.iloc[-1])
                if prev_close is None and len(closes) >= 2:
                    prev_close = float(closes.iloc[-2])
                rsi_14 = compute_wilder_rsi(closes.tail(252), period=14)
                # Store monthly/end-of-month + exact dates as compact list for year-end lookups
                for dt, px in closes.items():
                    if not np.isnan(px):
                        hist_prices.append((dt.strftime("%Y-%m-%d"), float(px)))
    except Exception:
        pass

    div_yield_raw = info.get("dividendYield")
    div_yield_pct: Optional[float] = None
    if isinstance(div_yield_raw, (int, float)) and not np.isnan(div_yield_raw):
        # yfinance returns dividendYield either as percentage (e.g. 2.95) or decimal (0.0295) depending on version
        div_yield_pct = round(float(div_yield_raw * 100.0 if div_yield_raw < 0.25 else div_yield_raw), 2)

    roe_raw = info.get("returnOnEquity")
    roa_raw = info.get("returnOnAssets")

    price_change = None
    price_change_pct = None
    if current_price is not None and prev_close and prev_close > 0:
        price_change = round(float(current_price - prev_close), 2)
        price_change_pct = round(float((current_price - prev_close) / prev_close * 100.0), 2)

    bundle = {
        "ticker": norm,
        "name": info.get("longName") or info.get("shortName"),
        "exchange": info.get("fullExchangeName") or info.get("exchange") or fast.get("exchange"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "website": info.get("website"),
        "business_summary": info.get("longBusinessSummary"),
        "currency": info.get("currency") or fast.get("currency") or "USD",
        "current_price": round(float(current_price), 2) if current_price is not None else None,
        "previous_close": round(float(prev_close), 2) if prev_close is not None else None,
        "price_change": price_change,
        "price_change_pct": price_change_pct,
        "as_of_date": as_of_date,
        "market_cap": info.get("marketCap") or fast.get("marketCap"),
        "shares_outstanding": info.get("sharesOutstanding") or fast.get("shares"),
        "trailing_pe": round(float(info["trailingPE"]), 2) if isinstance(info.get("trailingPE"), (int, float)) else None,
        "forward_pe": round(float(info["forwardPE"]), 2) if isinstance(info.get("forwardPE"), (int, float)) else None,
        "price_to_book": round(float(info["priceToBook"]), 2) if isinstance(info.get("priceToBook"), (int, float)) else None,
        "roe_pct": round(float(roe_raw * 100.0), 2) if isinstance(roe_raw, (int, float)) else None,
        "roa_pct": round(float(roa_raw * 100.0), 2) if isinstance(roa_raw, (int, float)) else None,
        "dividend_yield_pct": div_yield_pct,
        "beta": round(float(info["beta"]), 2) if isinstance(info.get("beta"), (int, float)) else None,
        "total_cash": info.get("totalCash"),
        "total_debt": info.get("totalDebt"),
        "target_mean": round(float(info["targetMeanPrice"]), 2) if isinstance(info.get("targetMeanPrice"), (int, float)) else None,
        "target_low": round(float(info["targetLowPrice"]), 2) if isinstance(info.get("targetLowPrice"), (int, float)) else None,
        "target_high": round(float(info["targetHighPrice"]), 2) if isinstance(info.get("targetHighPrice"), (int, float)) else None,
        "analyst_count": int(info["numberOfAnalystOpinions"]) if isinstance(info.get("numberOfAnalystOpinions"), (int, float)) else None,
        "recommendation": info.get("recommendationKey"),
        "rsi_14": rsi_14,
        "rsi_signal": rsi_signal_label(rsi_14),
        "hist_prices": hist_prices,
        "splits": splits_list,
    }
    set_cached(cache_key, bundle)
    return bundle


def find_price_near_date(hist_prices: list[tuple[str, float]], target_date_str: str) -> Optional[float]:
    if not hist_prices or not target_date_str:
        return None
    try:
        target = datetime.strptime(target_date_str[:10], "%Y-%m-%d").date()
    except Exception:
        return None

    # Find last trading day <= target (within 15 days), or nearest within 15 days
    best_px: Optional[float] = None
    best_diff = 9999
    for dt_str, px in hist_prices:
        dt = datetime.strptime(dt_str, "%Y-%m-%d").date()
        diff = (target - dt).days
        if 0 <= diff <= 15 and diff < best_diff:
            best_diff = diff
            best_px = px
    if best_px is not None:
        return round(best_px, 2)

    # Fallback: closest trading day either side within 15 days
    for dt_str, px in hist_prices:
        dt = datetime.strptime(dt_str, "%Y-%m-%d").date()
        diff = abs((target - dt).days)
        if diff <= 15 and diff < best_diff:
            best_diff = diff
            best_px = px
    return round(best_px, 2) if best_px is not None else None
