import requests
from datetime import datetime
from pprint import pprint

BASE_URL = "https://clob.polymarket.com"
LIMIT = 1000  # Max per request


import asyncio
import httpx
from typing import List, Dict

BASE_URL = "https://clob.polymarket.com"

# Optional filters
MAX_SECONDS_DELAY = 3600  # 1 hour


async def fetch_all_active_markets():
    """
    Fetch all active markets using the sampling API.
    Filter for accepting_orders=True and seconds_delay <= 3600.
    """
    all_markets: List[Dict] = []
    cursor = None
    limit = 100  # You can adjust page size if API allows

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=10) as client:
        while True:
            params = {}
            if cursor:
                params["next_cursor"] = cursor

            r = await client.get("/sampling_simplified_markets", params=params)
            r.raise_for_status()
            payload = r.json()

            data = payload.get("data", [])
            if not data:
                break

            # Filter markets immediately
            for m in data:
                if not m.get("accepting_orders") or not m.get("active"):
                    continue
                # Filter by seconds_delay if present
                if m.get("seconds_delay") and m["seconds_delay"] > MAX_SECONDS_DELAY:
                    continue
                all_markets.append(m)

            # Pagination info
            count = payload.get("count", 0)
            limit = payload.get("limit", limit)
            if count < limit:
                break

            # Cursor for next page
            cursor = payload.get("next_cursor")
            print(cursor)
            if not cursor:
                break

    return all_markets



def is_btc_up_down(market):
    """Return True if market is a Bitcoin Up/Down event"""
    q = market.get("question", "").lower()
    return "bitcoin" in q and "up" in q and "down" in q


def classify_timeframe(seconds_delay):
    """Classify market as 15m or 1h based on duration"""
    if 600 <= seconds_delay <= 1200:
        return "BTC_15M"
    if 3000 <= seconds_delay <= 4500:
        return "BTC_1H"
    return None


def extract_tokens(market):
    """Return YES/NO token IDs"""
    tokens = {}
    for t in market.get("tokens", []):
        outcome = t.get("outcome", "").lower()
        if outcome in ("yes", "no"):
            tokens[outcome.upper()] = t["token_id"]
    return tokens


def discover_btc_markets():
    """
    Returns the current live Bitcoin Up/Down 15m and 1h market instances.
    Picks the earliest ending market if multiple live markets exist.
    """
    filtered = {"BTC_15M": [], "BTC_1H": []}

    markets = asyncio.run(fetch_all_active_markets())
    print(len(markets))

    for m in markets:
        if not m.get("accepting_orders"):
            continue
        if not is_btc_up_down(m):
            continue
        tf = classify_timeframe(m.get("seconds_delay", 0))
        if not tf:
            continue

        m_tokens = extract_tokens(m)
        if not m_tokens:
            continue

        # Append with end_date for sorting
        end_dt = datetime.fromisoformat(m.get("end_date_iso").replace("Z", ""))
        filtered[tf].append({
            "market_slug": m["market_slug"],
            "question": m["question"],
            "end_date_iso": m.get("end_date_iso"),
            "seconds_delay": m.get("seconds_delay"),
            "tokens": m_tokens,
            "end_dt": end_dt
        })

    # Pick the earliest ending market per timeframe
    current_markets = {}
    for tf in ["BTC_15M", "BTC_1H"]:
        if filtered[tf]:
            earliest = min(filtered[tf], key=lambda x: x["end_dt"])
            current_markets[tf] = earliest

    print(current_markets)
    return current_markets