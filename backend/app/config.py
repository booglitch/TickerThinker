from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CACHE_DIR = BASE_DIR / ".cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

SEC_USER_AGENT = "TickerThinker/1.0 (personal-investment-research@tickerthinker.local)"

# Cache TTL in seconds
TTL_COMPANY_TICKERS = 86400  # 24 hours
TTL_SEC_FACTS = 21600        # 6 hours
TTL_SEC_SEGMENTS = 43200     # 12 hours
TTL_MARKET_QUOTE = 900       # 15 minutes
TTL_ANALYSIS = 900           # 15 minutes
