"""Collect resolved Polymarket tennis match-winner markets (ATP, WTA, ITF) with all their trades."""
from __future__ import annotations

import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor

from ..http import HttpError
from ..longshot import _ts
from ..trades import fetch_trades

log = logging.getLogger(__name__)
SERIES = {"atp": "10365", "wta": "10366", "itf": "11634"}
ESPORTS = {"cs2": "10310", "lol": "10311", "dota2": "10309", "val": "10369", "mlbb": "10426", "codmw": "10427",
           "r6siege": "10432", "rl": "10433", "ow": "10430", "hok": "10434", "sc2": "10435"}
NBA = {"nba": "10345", "cbb": "10470", "nhl": "10346"}
SERIES.update(ESPORTS)
SERIES.update(NBA)  # esports match markets share the tennis structure: one "moneyline" market per event
GAMMA = "https://gamma-api.polymarket.com/events/keyset"


def parse_event(raw: dict, tour: str) -> dict | None:
    ml = [m for m in raw.get("markets") or [] if m.get("sportsMarketType") == "moneyline"]
    if len(ml) != 1:
        return None
    m = ml[0]
    try:
        p1, p2 = json.loads(m["outcomes"])
        t1, t2 = json.loads(m["clobTokenIds"])
        prices = [float(x) for x in json.loads(m["outcomePrices"])]
    except (KeyError, TypeError, ValueError):
        return None
    start = _ts(m.get("gameStartTime"))
    if sorted(prices) != [0.0, 1.0] or not start:
        return None
    fs = m.get("feeSchedule") or {}
    return {"slug": raw["slug"], "tour": tour, "title": raw.get("title"), "condition_id": m["conditionId"],
            "p1": p1, "p2": p2, "token1": t1, "token2": t2, "p1_won": prices[0] == 1.0, "start_ts": start,
            "volume": float(m.get("volumeNum") or 0),
            "fee_rate": float(fs.get("rate", 0.0)) if m.get("feesEnabled") else 0.0}


def compact(trades, token1: str):
    """[ts, +1 taker bought p1 / -1 taker sold p1, p1 price, size]; trades in p2's token mapped to p1."""
    out = []
    for t in trades:
        if t["token"] == token1:
            out.append([t["ts"], 1 if t["side"] == "BUY" else -1, t["price"], t["size"]])
        else:
            out.append([t["ts"], -1 if t["side"] == "BUY" else 1, round(1 - t["price"], 6), t["size"]])
    return sorted(out)


def events(client, series_id: str, closed: bool = True, cache: bool = True):
    p = {"series_id": series_id, "closed": "true" if closed else "false", "limit": 100}
    while True:
        d = client.get_json(GAMMA, p, cache=cache)
        yield from d.get("events") or []
        if not d.get("next_cursor") or not d.get("events"):
            return
        p = {**p, "after_cursor": d["next_cursor"]}


def run(client, tours=("atp", "wta", "itf"), out="data/tennis/matches.jsonl", workers: int = 8) -> dict:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        for line in open(out):
            try:
                done.add(json.loads(line)["slug"])
            except (ValueError, KeyError):
                pass
    todo = [m for tour in tours for raw in events(client, SERIES[tour])
            if (m := parse_event(raw, tour)) and m["slug"] not in done]
    log.info("%d matches to fetch", len(todo))

    def one(m):
        try:
            return {**m, "trades": compact(fetch_trades(client, m["condition_id"]), m["token1"])}
        except (HttpError, OSError, ValueError) as ex:
            log.warning("%s failed, retried next run: %s", m["slug"], ex)
            return None

    failed = 0
    with open(out, "a") as f, ThreadPoolExecutor(workers) as ex:
        for i, rec in enumerate(ex.map(one, todo)):
            if rec is None:
                failed += 1
                continue
            f.write(json.dumps(rec) + "\n")
            if i % 2000 == 0:
                f.flush()
                log.info("%d / %d", i, len(todo))
    return {"fetched": len(todo) - failed, "failed_will_retry": failed}
