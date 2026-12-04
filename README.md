# TickerThinker — 미국 주식 10년 펀더멘털 · 밸류에이션 대시보드

SEC EDGAR 공식 공시(10-K/XBRL)를 1차 데이터 소스로, `yfinance`를 실시간 시세·보조 지표 소스로 활용하여 미국 개별 기업의 10년 실적, 적정주가(DCF·역사적 멀티플·컨센서스), 사업부/상품별 매출 비중, 핵심 강점을 시각화하는 웹 서비스입니다.

## 아키텍처
- **Backend (`backend/`)**: Python 3.14 + FastAPI (`uv` 관리) — 포트 `18000`
  - `app/services/sec_edgar.py`: SEC EDGAR CIK 매핑, 10년치 XBRL 재무제표, 최신 10-K `FilingSummary.xml` 및 `R*.htm` 사업부/제품 매출 파싱
  - `app/services/market_data.py`: `yfinance` 실시간 주가, PER/PBR/ROE/ROA, 14일 Wilder RSI, 애널리스트 컨센서스, 분할 반영 역사적 종가
  - `app/services/valuation.py`: 10년 2단계 DCF 적정주가 & 역사적 평균 PER 멀티플 적정주가 산출
  - `app/services/qualitative.py`: 공시 데이터 기반 기업 핵심 강점 요약
  - `app/services/cache.py`: 메모리 + `.cache/` 파일 TTL 캐싱
- **Frontend (`frontend/`)**: Next.js 16 (App Router, TypeScript, Tailwind CSS, Recharts) — 포트 `3000`
  - `/api/*` 요청을 `http://127.0.0.1:18000/api/*`로 프록시 (`next.config.ts`)

## 실행 방법

### 1. 백엔드 실행
```powershell
cd backend
uv run uvicorn app.main:app --host 127.0.0.1 --port 18000
```

### 2. 프론트엔드 실행
```powershell
cd frontend
npm run build
npm run start -- -p 3000
```

브라우저에서 `http://localhost:3000`에 접속합니다.
