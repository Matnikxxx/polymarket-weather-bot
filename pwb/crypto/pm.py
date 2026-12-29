"""Polymarket BTC Up/Down markets (hourly and 15-minute series)."""
from __future__ import annotations

import json

from ..longshot import _ts

SERIES = {"1h": "10114", "15m": "10192"}
GAMMA = "https://gamma-api.polymarket.com/events/keyset"


def parse_event(raw: dict) -> dict | None:
    mk = raw.get("markets") or []
    if len(mk) != 1:
        return None
    m = mk[0]
    try:
        if json.loads(m["outcomes"]) != ["Up", "Down"]:
            return None
        up, down = json.loads(m["clobTokenIds"])
        prices = [float(x) for x in json.loads(m["outcomePrices"])]
    except (KeyError, TypeError, ValueError):
        return None
    start, end = _ts(m.get("eventStartTime")), _ts(m.get("endDate"))
    if sorted(prices) != [0.0, 1.0] or not start or not end:
        return None
    fs = m.get("feeSchedule") or {}
    return {"slug": raw["slug"], "condition_id": m["conditionId"], "up_token": up, "down_token": down,
            "up_won": prices[0] == 1.0, "start_ts": start, "end_ts": end,
            "fee_rate": float(fs.get("rate", 0.0)) if m.get("feesEnabled") else 0.0}


def fetch_events(client, series_id: str, since_iso: str, until_iso: str):
    params = {"series_id": series_id, "closed": "true", "limit": 100, "end_date_min": since_iso,
              "end_date_max": until_iso}
    while True:
        d = client.get_json(GAMMA, params)
        yield from d.get("events") or []
        nxt = d.get("next_cursor")
        if not nxt or not d.get("events"):
            return
        params = {**params, "after_cursor": nxt}
