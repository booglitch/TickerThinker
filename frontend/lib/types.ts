export interface SourceAttribution {
  name: string;
  role: string;
  as_of: string;
  url?: string | null;
}

export interface CompanySearchItem {
  ticker: string;
  name: string;
  cik: string;
}

export interface CompanyHeader {
  ticker: string;
  name: string;
  exchange?: string | null;
  cik?: string | null;
  sector?: string | null;
  industry?: string | null;
  current_price?: number | null;
  previous_close?: number | null;
  price_change?: number | null;
  price_change_pct?: number | null;
  currency: string;
  as_of_date: string;
  market_cap?: number | null;
  website?: string | null;
  business_summary?: string | null;
  source_label: string;
  source_url?: string | null;
}

export interface DCFAssumptions {
  base_fcf_millions: number;
  projected_fcf_cagr_pct: number;
  wacc_pct: number;
  terminal_growth_pct: number;
  net_cash_millions: number;
  shares_millions: number;
}

export interface FairValueSummary {
  current_price?: number | null;
  dcf_fair_value?: number | null;
  dcf_upside_pct?: number | null;
  dcf_assumptions?: DCFAssumptions | null;
  multiple_fair_value?: number | null;
  multiple_upside_pct?: number | null;
  multiple_method_note?: string | null;
  external_target_mean?: number | null;
  external_target_low?: number | null;
  external_target_high?: number | null;
  analyst_count?: number | null;
  external_upside_pct?: number | null;
  recommendation?: string | null;
  dcf_source: string;
  external_source: string;
}

export interface AnnualFinancial {
  fiscal_year: number;
  period_end: string;
  revenue?: number | null;
  operating_income?: number | null;
  operating_margin_pct?: number | null;
  net_income?: number | null;
  operating_cash_flow?: number | null;
  capex?: number | null;
  free_cash_flow?: number | null;
  total_assets?: number | null;
  stockholders_equity?: number | null;
  roe_pct?: number | null;
  roa_pct?: number | null;
  shares_millions?: number | null;
  year_end_price?: number | null;
  per?: number | null;
  pbr?: number | null;
  source_label: string;
  filing_date?: string | null;
}

export interface ValuationMetrics {
  per_current?: number | null;
  per_forward?: number | null;
  per_10y_avg?: number | null;
  pbr_current?: number | null;
  pbr_10y_avg?: number | null;
  roe_current_pct?: number | null;
  roe_10y_avg_pct?: number | null;
  roa_current_pct?: number | null;
  roa_10y_avg_pct?: number | null;
  rsi_14?: number | null;
  rsi_signal?: string | null;
  dividend_yield_pct?: number | null;
  beta?: number | null;
  per_source: string;
  pbr_source: string;
  roe_roa_source: string;
  rsi_source: string;
}

export interface SegmentItem {
  name: string;
  category: "segment" | "product";
  parent_segment?: string | null;
  revenue_millions: number;
  share_pct: number;
  yoy_growth_pct?: number | null;
}

export interface SegmentBreakdown {
  fiscal_year?: number | null;
  period_end?: string | null;
  total_revenue_millions?: number | null;
  segments: SegmentItem[];
  products: SegmentItem[];
  source_label: string;
  source_url?: string | null;
  note?: string | null;
}

export interface StrengthPoint {
  title: string;
  summary: string;
  metric_highlight?: string | null;
  source_label: string;
  source_url?: string | null;
}

export interface AnalysisResponse {
  header: CompanyHeader;
  fair_value: FairValueSummary;
  valuation: ValuationMetrics;
  financials: AnnualFinancial[];
  segment_breakdown: SegmentBreakdown;
  strengths: StrengthPoint[];
  data_sources: SourceAttribution[];
  warnings: string[];
  cached: boolean;
  generated_at: string;
}
