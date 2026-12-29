"""Executed trades (Data API v2) and a fill model that only takes liquidity real takers actually took."""
from __future__ import annotations

TRADES = "https://data-api.polymarket.com/v2/trades"
PAGE = 1000


def fetch_trades(client, condition_id: str) -> list[dict]:
    """All taker trades of a market (one row per taker order; BUY = taker paid the ask). Cursor-paged."""
    out, params = [], {"condition": condition_id, "limit": PAGE}
    while True:
        d = client.get_json(TRADES, params, cache=False)   # raw trade pages are large; events.jsonl is the store
        rows = d.get("data") or []
        out += [{"ts": int(t["timestamp"]), "token": t["token_id"], "side": t["side"], "price": float(t["price"]),
                 "size": float(t["size"])} for t in rows]
        nxt = (d.get("pagination") or {}).get("next_cursor")
        if not rows or not nxt:
            break
        params = {"condition": condition_id, "limit": PAGE, "cursor": nxt}
    return sorted(out, key=lambda t: t["ts"])


def ref_price(trades: list[dict], token: str, t: int) -> float | None:
    p = None
    for x in trades:
        if x["ts"] >= t:
            break
        if x["token"] == token:
            p = x["price"]
    return p


def fill_buy(trades: list[dict], token: str, t: int, max_usd: float, window_s: int = 3600):
    """Buy at the prices taker buys of this token paid in [t, t+window), up to each trade's size."""
    shares = spent = 0.0
    for x in trades:
        if x["ts"] < t or x["token"] != token or x["side"] != "BUY":
            continue
        if x["ts"] >= t + window_s or spent >= max_usd:
            break
        q = min(x["size"], (max_usd - spent) / x["price"])
        shares += q
        spent += q * x["price"]
    return (shares, spent / shares) if shares > 0 else None


def fee_usd(shares: float, price: float, rate: float = 0.01) -> float:
    return shares * rate * price * (1 - price)


def in_windows(trades: list[dict], windows: list[tuple[int, int]]) -> list[dict]:
    return [t for t in trades if any(a <= t["ts"] < b for a, b in windows)]
