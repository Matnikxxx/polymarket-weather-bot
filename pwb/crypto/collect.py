"""Build data/crypto/markets.jsonl: resolved BTC Up/Down markets with all their trades as Up-token equivalents."""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor

from ..http import HttpError
from ..trades import fetch_trades
from . import pm, prices

log = logging.getLogger(__name__)


def compact(trades, up_token: str):
    """[ts, +1 taker bought Up / -1 taker sold Up, Up price, size]; Down trades mapped to Up (buy Down at q = sell
    Up at 1 - q)."""
    out = []
    for t in trades:
        if t["token"] == up_token:
            out.append([t["ts"], 1 if t["side"] == "BUY" else -1, t["price"], t["size"]])
        else:
            out.append([t["ts"], -1 if t["side"] == "BUY" else 1, round(1 - t["price"], 6), t["size"]])
    return sorted(out)


def run(client, since: dt.date, until: dt.date, series=("1h", "15m"), out="data/crypto/markets.jsonl",
        workers: int = 8) -> dict:
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = set()
    if os.path.exists(out):
        for line in open(out):
            try:
                done.add(json.loads(line)["slug"])
            except (ValueError, KeyError):
                pass
    todo = []
    for s in series:
        for raw in pm.fetch_events(client, pm.SERIES[s], f"{since}T00:00:00Z", f"{until}T23:59:59Z"):
            m = pm.parse_event(raw)
            if m and m["slug"] not in done:
                todo.append({**m, "series": s,
                             "date": dt.datetime.fromtimestamp(m["start_ts"], dt.timezone.utc).date().isoformat()})
    log.info("%d markets to fetch", len(todo))

    def one(m):
        try:
            return {**m, "trades": compact(fetch_trades(client, m["condition_id"]), m["up_token"])}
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
            if i % 500 == 0:
                f.flush()
                log.info("%d / %d", i, len(todo))
    for i in range((until - since).days + 2):                # prices for every day touched, plus a day of lookback
        prices.load_day(since - dt.timedelta(1) + dt.timedelta(i))
    return {"fetched": len(todo) - failed, "failed_will_retry": failed}
