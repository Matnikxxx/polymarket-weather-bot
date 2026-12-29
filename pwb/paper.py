"""Forward paper test of the exploratory cheap-YES pattern (LONGSHOT.md). No orders are ever placed: each run reads
public prices, records the bets the pre-registered rule would make at the current best asks, and settles recorded
bets from Polymarket's resolution. The ledger is append-only. Rules: PAPER_RULES.md."""
from __future__ import annotations

import datetime as dt
import json
import logging
import os

from .http import HttpError
from .longshot import CATEGORIES, GAMMA, _ts, bootstrap_roi
from .trades import fee_usd

log = logging.getLogger(__name__)
BOOK = "https://clob.polymarket.com/book"
MARKET = "https://gamma-api.polymarket.com/markets/{}"
LEDGER = "paper/ledger.jsonl"
# pre-registered (2026-12-29); change only with a new rule version, never retroactively
RULE_VERSION = 1
LO, HI = 0.05, 0.20                      # best YES ask in [LO, HI)
STAKE = 10.0
MIN_VOLUME = 5e4
WINDOWS = {"30": (25, 35), "7": (5, 9), "1": (0.5, 2)}   # days to scheduled end


def horizon_for(seconds_to_end: float) -> str | None:
    d = seconds_to_end / 86400
    for h, (a, b) in WINDOWS.items():
        if a <= d <= b:
            return h
    return None


def fill(book: dict, usd: float):
    """Buy up to `usd` of YES walking the asks from the cheapest."""
    asks = sorted(((float(a["price"]), float(a["size"])) for a in book.get("asks") or []), key=lambda x: x[0])
    if not asks:
        return None
    shares = spent = 0.0
    for p, s in asks:
        if spent >= usd - 1e-9:
            break
        q = min(s, (usd - spent) / p)
        shares += q
        spent += q * p
    bids = [float(b["price"]) for b in book.get("bids") or []]
    return {"best_ask": asks[0][0], "best_bid": max(bids) if bids else None, "shares": shares, "spent": spent,
            "avg": spent / shares}


def open_positions(cands, get_book, ledger: list[dict], now: int) -> list[dict]:
    have = {r["key"] for r in ledger if r["type"] == "open"}
    out = []
    for ev, m, cat in cands:
        try:
            if json.loads(m.get("outcomes") or "[]") != ["Yes", "No"]:
                continue
            yes = json.loads(m["clobTokenIds"])[0]
        except (KeyError, TypeError, ValueError):
            continue
        end = _ts(m.get("endDate"))
        if not m.get("acceptingOrders") or m.get("closed") or end is None:
            continue
        if float(m.get("volumeNum") or 0) < MIN_VOLUME:
            continue
        h = horizon_for(end - now)
        key = f"{m['id']}|{h}"
        if h is None or key in have:
            continue
        try:
            f = fill(get_book(yes), STAKE)
        except (HttpError, OSError, ValueError):
            continue
        if f is None or not (LO <= f["best_ask"] < HI):
            continue
        rate = float((m.get("feeSchedule") or {}).get("rate", 0.0)) if m.get("feesEnabled") else 0.0
        have.add(key)
        out.append({"type": "open", "rule": RULE_VERSION, "key": key, "ts": now, "market_id": m["id"],
                    "event_id": ev["id"], "event_slug": ev.get("slug"), "category": cat, "question": m.get("question"),
                    "horizon": h, "end_ts": end, "best_ask": f["best_ask"], "best_bid": f["best_bid"], "price": f["avg"],
                    "shares": f["shares"], "stake": f["spent"], "fee": fee_usd(f["shares"], f["avg"], rate)})
    return out


def settle(ledger: list[dict], get_market, now: int) -> list[dict]:
    done = {r["key"] for r in ledger if r["type"] == "settle"}
    out = []
    for p in ledger:
        if p["type"] != "open" or p["key"] in done:
            continue
        try:
            m = get_market(p["market_id"])
            prices = [float(x) for x in json.loads(m.get("outcomePrices") or "[]")]
        except (HttpError, OSError, ValueError, TypeError):
            continue
        if not m.get("closed") or sorted(prices) != [0.0, 1.0]:
            continue
        won = prices[0] == 1.0
        out.append({"type": "settle", "key": p["key"], "ts": now, "won": won,
                    "pnl": (p["shares"] if won else 0.0) - p["stake"] - p["fee"]})
    return out


def append(path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def load(path: str = LEDGER) -> list[dict]:
    return [json.loads(l) for l in open(path) if l.strip()] if os.path.exists(path) else []


def candidates(client):
    for cat, tag in CATEGORIES.items():
        params = {"tag_id": tag, "closed": "false", "limit": 100}
        while True:
            d = client.get_json(GAMMA, params, cache=False)
            for e in d.get("events") or []:
                for m in e.get("markets") or []:
                    yield e, m, cat
            nxt = d.get("next_cursor")
            if not nxt or not d.get("events"):
                break
            params = {**params, "after_cursor": nxt}


def run(client, path: str = LEDGER) -> dict:
    now = int(dt.datetime.now(dt.timezone.utc).timestamp())
    ledger = load(path)
    s = settle(ledger, lambda mid: client.get_json(MARKET.format(mid), cache=False), now)
    append(path, s)
    ledger += s
    seen, cands = set(), []
    for e, m, cat in candidates(client):
        if m.get("id") not in seen:
            seen.add(m.get("id"))
            cands.append((e, m, cat))
    o = open_positions(cands, lambda tok: client.get_json(BOOK, {"token_id": tok}, cache=False), ledger, now)
    append(path, o)
    return {"settled_now": len(s), "opened_now": len(o), **summary(ledger + o)}


def summary(ledger: list[dict]) -> dict:
    opens = {r["key"]: r for r in ledger if r["type"] == "open"}
    sets = {r["key"]: r for r in ledger if r["type"] == "settle"}
    done = [{**opens[k], **sets[k], "cost": opens[k]["stake"]} for k in sets if k in opens]
    staked = sum(t["cost"] for t in done)
    pnl = sum(t["pnl"] for t in done)
    by_h = {}
    for h in WINDOWS:
        rows = [t for t in done if t["horizon"] == h]
        st = sum(t["cost"] for t in rows)
        by_h[h] = {"settled": len(rows), "pnl": sum(t["pnl"] for t in rows), "roi": sum(t["pnl"] for t in rows) / st
                   if st else None}
    return {"open": len(opens) - len(done), "settled": len(done), "staked": staked, "pnl": pnl,
            "roi": pnl / staked if staked else None, "roi_ci90_by_event": bootstrap_roi(done),
            "events_settled": len({t["event_id"] for t in done}), "by_horizon": by_h}


def write_md(res: dict, path: str = "PAPER.md") -> None:
    f = lambda x, n=3: "–" if x is None else f"{x:.{n}f}"
    L = ["# Paper forward test: cheap YES (rule v%d)" % RULE_VERSION, "",
         f"Updated {dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes')}. Rules: PAPER_RULES.md. "
         "No real orders; prices are live best asks at the time of each run.", "",
         f"Open positions: {res['open']}. Settled: {res['settled']} ({res['events_settled']} events). "
         f"Staked on settled: ${f(res['staked'], 2)}. P&L: ${f(res['pnl'], 2)}. ROI: {f(res['roi'])}. "
         f"90% interval by event: {res['roi_ci90_by_event'] or 'needs 10+ events'}.", "",
         "| horizon | settled | P&L $ | ROI |", "|---|---|---|---|"]
    L += [f"| {h}d | {v['settled']} | {f(v['pnl'], 2)} | {f(v['roi'])} |" for h, v in res["by_horizon"].items()]
    L += ["", "Verdict is due after 3 months and 150 settled positions (see PAPER_RULES.md).", ""]
    open(path, "w").write("\n".join(L))
