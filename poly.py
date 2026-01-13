#!/usr/bin/env python3
"""
Fetch token ID(s) for a Polymarket market by slug using the Gamma API,
then retrieve the orderbook from the CLOB API.

Usage:
    python polymarket_orderbook.py                          # Uses default slug
    python polymarket_orderbook.py <slug>                   # Custom slug
    python polymarket_orderbook.py btc-updown-15m-1768273200
"""

from constants import GAMMA_API_BASE, CLOB_API_BASE

import requests
import json
import sys

GAMMA_API_BASE = "https://gamma-api.polymarket.com"
CLOB_API_BASE = "https://clob.polymarket.com"


def get_token_ids_by_slug(slug: str) -> dict:
    """
    Fetch market data and extract token IDs for a given slug.
    
    Args:
        slug: The market slug (e.g., 'btc-updown-15m-1768273200')
    
    Returns:
        Dictionary with market info and token IDs
    """
    url = f"{GAMMA_API_BASE}/markets/slug/{slug}"
    
    response = requests.get(url)
    response.raise_for_status()
    
    data = response.json()
    
    return {
        "slug": data.get("slug"),
        "question": data.get("question"),
        "conditionId": data.get("conditionId"),
        "clobTokenIds": data.get("clobTokenIds"),  # This is what you need for trading
        "outcomes": data.get("outcomes"),
        "outcomePrices": data.get("outcomePrices"),
        "active": data.get("active"),
        "closed": data.get("closed"),
    }


def get_orderbook(token_id: str) -> dict:
    """
    Fetch the orderbook for a given token ID from the CLOB API.
    
    Args:
        token_id: The CLOB token ID
    
    Returns:
        Dictionary containing bids and asks
        
    Example response:
        {
            "market": "0x...",
            "asset_id": "TOKEN_ID",
            "bids": [{"price": "0.64", "size": "500"}, ...],
            "asks": [{"price": "0.66", "size": "300"}, ...]
        }
    """
    url = f"{CLOB_API_BASE}/book"
    params = {"token_id": token_id}
    
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    return response.json()


def get_price(token_id: str, side: str = "buy") -> str:
    """
    Fetch the current best price for a token.
    
    Args:
        token_id: The CLOB token ID
        side: 'buy' or 'sell'
    
    Returns:
        The current price as a string
    """
    url = f"{CLOB_API_BASE}/price"
    params = {"token_id": token_id, "side": side}
    
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    data = response.json()
    return data.get("price")


def get_midpoint(token_id: str) -> str:
    """
    Fetch the midpoint price for a token.
    
    Args:
        token_id: The CLOB token ID
    
    Returns:
        The midpoint price as a string
    """
    url = f"{CLOB_API_BASE}/midpoint"
    params = {"token_id": token_id}
    
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    data = response.json()
    return data.get("mid")


def get_spread(token_id: str) -> str:
    """
    Fetch the spread for a token.
    
    Args:
        token_id: The CLOB token ID
    
    Returns:
        The spread as a string
    """
    url = f"{CLOB_API_BASE}/spread"
    params = {"token_id": token_id}
    
    response = requests.get(url, params=params)
    response.raise_for_status()
    
    data = response.json()
    return data.get("spread")


def print_orderbook_summary(token_id: str, outcome_name: str):
    """Fetch and pretty print an orderbook summary for a token."""
    print(f"\n{'─' * 50}")
    print(f"  {outcome_name}")
    print(f"{'─' * 50}")
    print(f"Token ID: {token_id}")
    
    # Fetch prices
    try:
        buy_price = get_price(token_id, "buy")
        sell_price = get_price(token_id, "sell")
        
        if buy_price:
            print(f"Best Buy Price:  ${buy_price}")
        if sell_price:
            print(f"Best Sell Price: ${sell_price}")
        if buy_price and sell_price:
            spread = float(sell_price) - float(buy_price)
            print(f"Spread: ${spread:.4f}")
    except Exception as e:
        print(f"Could not fetch prices: {e}")
    
    # Fetch midpoint
    try:
        midpoint = get_midpoint(token_id)
        if midpoint:
            print(f"Midpoint: ${midpoint}")
    except:
        pass
    
    # Fetch orderbook
    try:
        book = get_orderbook(token_id)
        bids = book.get("bids", [])
        asks = book.get("asks", [])
        
        # Calculate total liquidity
        total_bid_size = sum(float(b["size"]) for b in bids) if bids else 0
        total_ask_size = sum(float(a["size"]) for a in asks) if asks else 0
        
        print(f"\nBids ({len(bids)} levels, {total_bid_size:.2f} total size):")
        if bids:
            for bid in bids[:5]:  # Show top 5
                print(f"  ${bid['price']:>8} | {float(bid['size']):>12.2f} shares")
            if len(bids) > 5:
                print(f"  ... and {len(bids) - 5} more levels")
        else:
            print("  No bids")
        
        print(f"\nAsks ({len(asks)} levels, {total_ask_size:.2f} total size):")
        if asks:
            for ask in asks[:5]:  # Show top 5
                print(f"  ${ask['price']:>8} | {float(ask['size']):>12.2f} shares")
            if len(asks) > 5:
                print(f"  ... and {len(asks) - 5} more levels")
        else:
            print("  No asks")
            
    except Exception as e:
        print(f"Could not fetch orderbook: {e}")


def main(slug: str):
    """Main function to fetch and display market and orderbook data."""
    print(f"\n{'═' * 60}")
    print(f"  POLYMARKET DATA FOR: {slug}")
    print(f"{'═' * 60}")
    
    # Step 1: Get market info and token IDs from Gamma API
    print("\n📊 Fetching market data from Gamma API...")
    result = get_token_ids_by_slug(slug)
    
    print(f"\n{'─' * 50}")
    print("  MARKET INFO")
    print(f"{'─' * 50}")
    print(f"Question: {result.get('question')}")
    print(f"Slug: {result.get('slug')}")
    print(f"Condition ID: {result.get('conditionId')}")
    print(f"Active: {result.get('active')}")
    print(f"Closed: {result.get('closed')}")
    
    # Parse and display current prices
    outcome_prices = result.get('outcomePrices')
    if outcome_prices:
        try:
            prices = json.loads(outcome_prices)
            outcomes = json.loads(result.get("outcomes", "[]"))
            print(f"\nCurrent Prices:")
            for i, price in enumerate(prices):
                outcome_name = outcomes[i] if i < len(outcomes) else f"Outcome {i}"
                print(f"  {outcome_name}: ${float(price):.4f}")
        except:
            print(f"Current Prices: {outcome_prices}")
    
    token_ids = json.loads(result.get("clobTokenIds", []))

    outcomes = json.loads(result.get("outcomes", "[]"))
    if token_ids:
        print(f"\n{'─' * 50}")
        print("  TOKEN IDs (for CLOB trading)")
        print(f"{'─' * 50}")
        for i, token_id in enumerate(token_ids):
            outcome_name = outcomes[i] if i < len(outcomes) else f"Outcome {i}"
            print(f"{outcome_name}:")
            print(f"  {token_id}")
        
        
        # Step 2: Fetch orderbook for each token from CLOB API
        print(f"\n{'═' * 60}")
        print("  ORDERBOOKS (from CLOB API)")
        print(f"{'═' * 60}")
        
        for i, token_id in enumerate(token_ids):
            outcome_name = outcomes[i] if i < len(outcomes) else f"Outcome {i}"
            print_orderbook_summary(token_id, outcome_name)
    else:
        print("\n⚠️  No token IDs found for this market.")
    
    # Return data for programmatic use
    return {
        "market": result,
        "token_ids": token_ids,
        "outcomes": outcomes,
    }


if __name__ == "__main__":
    # Default slug or get from command line
    default_slug = "btc-updown-15m-1768273200"
    slug = sys.argv[1] if len(sys.argv) > 1 else default_slug
    
    try:
        data = main(slug)
        print(f"\n{'═' * 60}")
        print("  ✅ Done!")
        print(f"{'═' * 60}\n")
    except requests.exceptions.HTTPError as e:
        print(f"\n❌ HTTP Error: {e}")
        print("The market may not exist or the slug may be incorrect.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)