from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.models import AnalysisResponse, CompanySearchItem
from app.services.analyzer import analyze_ticker
from app.services.sec_edgar import search_sec_tickers

app = FastAPI(
    title="TickerThinker API",
    description="미국 주식 10년치 펀더멘털 · 밸류에이션 · 사업부 분석 API (SEC EDGAR + yfinance)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "primary_source": "SEC EDGAR API",
        "secondary_source": "yfinance",
    }


@app.get("/api/search", response_model=list[CompanySearchItem])
def search_companies(q: str = Query(..., min_length=1, max_length=32)):
    return search_sec_tickers(q, limit=10)


@app.get("/api/analyze/{ticker}", response_model=AnalysisResponse)
def get_company_analysis(ticker: str):
    return analyze_ticker(ticker)
