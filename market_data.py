"""Read-only educational market observations from Yahoo Finance chart endpoints.

Quotes may be delayed, incomplete, or unavailable. This is not an exchange-grade
feed and must not be used for trading decisions.
"""
from datetime import datetime, timezone
import requests

INSTRUMENTS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "AUD/USD": "AUDUSD=X",
    "BTC/USD": "BTC-USD",
}

BASE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{}"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; EducationalMarketWatcher/1.0)"}


def fetch_quote(name: str, symbol: str) -> dict:
    url = BASE_URL.format(symbol)
    response = requests.get(
        url,
        params={"range": "1d", "interval": "5m", "includePrePost": "true"},
        headers=HEADERS,
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    result = payload.get("chart", {}).get("result")
    if not result:
        error = payload.get("chart", {}).get("error")
        raise ValueError(f"No quote returned: {error or 'unknown provider response'}")

    item = result[0]
    meta = item.get("meta", {})
    timestamps = item.get("timestamp") or []
    indicators = item.get("indicators", {}).get("quote", [{}])[0]
    closes = indicators.get("close") or []
    valid = [(ts, close) for ts, close in zip(timestamps, closes) if close is not None]
    if not valid:
        price = meta.get("regularMarketPrice")
        ts = meta.get("regularMarketTime")
        if price is None or ts is None:
            raise ValueError("Provider returned no usable price")
    else:
        ts, price = valid[-1]

    quote_time = datetime.fromtimestamp(ts, tz=timezone.utc)
    age_minutes = (datetime.now(timezone.utc) - quote_time).total_seconds() / 60
    return {
        "instrument": name,
        "symbol": symbol,
        "price": float(price),
        "currency": meta.get("currency", "unknown"),
        "quote_time_utc": quote_time.isoformat(),
        "age_minutes": round(age_minutes, 1),
        "timestamp_check": "valid" if age_minutes >= 0 else "future-dated",
        "freshness": "recent" if 0 <= age_minutes <= 20 else "possibly delayed/stale",
        "provider": "Yahoo Finance chart endpoint",
        "feed_note": "May be delayed; not an exchange-grade real-time feed.",
    }


def fetch_all() -> list[dict]:
    observations = []
    for name, symbol in INSTRUMENTS.items():
        try:
            observations.append(fetch_quote(name, symbol))
        except Exception as exc:
            observations.append({
                "instrument": name,
                "symbol": symbol,
                "error": str(exc),
                "freshness": "unavailable",
                "provider": "Yahoo Finance chart endpoint",
            })
    return observations
