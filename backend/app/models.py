from typing import Literal, Optional
from pydantic import BaseModel, Field


class SourceAttribution(BaseModel):
    name: str
    role: str
    as_of: str
    url: Optional[str] = None


class CompanySearchItem(BaseModel):
    ticker: str
    name: str
    cik: str


class CompanyHeader(BaseModel):
    ticker: str
    name: str
    exchange: Optional[str] = None
    cik: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    current_price: Optional[float] = None
    previous_close: Optional[float] = None
    price_change: Optional[float] = None
    price_change_pct: Optional[float] = None
    currency: str = "USD"
    as_of_date: str
    market_cap: Optional[float] = None
    website: Optional[str] = None
    business_summary: Optional[str] = None
    source_label: str
    source_url: Optional[str] = None


class DCFAssumptions(BaseModel):
    base_fcf_millions: float
    projected_fcf_cagr_pct: float
    wacc_pct: float
    terminal_growth_pct: float
    net_cash_millions: float
    shares_millions: float


class FairValueSummary(BaseModel):
    current_price: Optional[float] = None
    dcf_fair_value: Optional[float] = None
    dcf_upside_pct: Optional[float] = None
    dcf_assumptions: Optional[DCFAssumptions] = None
    multiple_fair_value: Optional[float] = None
    multiple_upside_pct: Optional[float] = None
    multiple_method_note: Optional[str] = None
    external_target_mean: Optional[float] = None
    external_target_low: Optional[float] = None
    external_target_high: Optional[float] = None
    analyst_count: Optional[int] = None
    external_upside_pct: Optional[float] = None
    recommendation: Optional[str] = None
    dcf_source: str
    external_source: str


class AnnualFinancial(BaseModel):
    fiscal_year: int
    period_end: str
    revenue: Optional[float] = None               # USD millions
    operating_income: Optional[float] = None      # USD millions
    operating_margin_pct: Optional[float] = None  # %
    net_income: Optional[float] = None            # USD millions
    operating_cash_flow: Optional[float] = None   # USD millions
    capex: Optional[float] = None                 # USD millions (positive number)
    free_cash_flow: Optional[float] = None        # USD millions
    total_assets: Optional[float] = None          # USD millions
    stockholders_equity: Optional[float] = None   # USD millions
    roe_pct: Optional[float] = None               # %
    roa_pct: Optional[float] = None               # %
    shares_millions: Optional[float] = None
    year_end_price: Optional[float] = None
    per: Optional[float] = None
    pbr: Optional[float] = None
    source_label: str
    filing_date: Optional[str] = None


class ValuationMetrics(BaseModel):
    per_current: Optional[float] = None
    per_forward: Optional[float] = None
    per_10y_avg: Optional[float] = None
    pbr_current: Optional[float] = None
    pbr_10y_avg: Optional[float] = None
    roe_current_pct: Optional[float] = None
    roe_10y_avg_pct: Optional[float] = None
    roa_current_pct: Optional[float] = None
    roa_10y_avg_pct: Optional[float] = None
    rsi_14: Optional[float] = None
    rsi_signal: Optional[str] = None
    dividend_yield_pct: Optional[float] = None
    beta: Optional[float] = None
    per_source: str
    pbr_source: str
    roe_roa_source: str
    rsi_source: str


class SegmentItem(BaseModel):
    name: str
    category: Literal["segment", "product"]
    parent_segment: Optional[str] = None
    revenue_millions: float
    share_pct: float
    yoy_growth_pct: Optional[float] = None


class SegmentBreakdown(BaseModel):
    fiscal_year: Optional[int] = None
    period_end: Optional[str] = None
    total_revenue_millions: Optional[float] = None
    segments: list[SegmentItem] = Field(default_factory=list)
    products: list[SegmentItem] = Field(default_factory=list)
    source_label: str
    source_url: Optional[str] = None
    note: Optional[str] = None


class StrengthPoint(BaseModel):
    title: str
    summary: str
    metric_highlight: Optional[str] = None
    source_label: str
    source_url: Optional[str] = None


class AnalysisResponse(BaseModel):
    header: CompanyHeader
    fair_value: FairValueSummary
    valuation: ValuationMetrics
    financials: list[AnnualFinancial]
    segment_breakdown: SegmentBreakdown
    strengths: list[StrengthPoint]
    data_sources: list[SourceAttribution]
    warnings: list[str] = Field(default_factory=list)
    cached: bool = False
    generated_at: str
