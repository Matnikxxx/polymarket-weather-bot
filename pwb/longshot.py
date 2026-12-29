"""Long-shot bias study: do cheap YES outcomes in politics / world / economy / tech markets win less often than their
price says, and does buying the other side pay after costs? Decisions at the scheduled end date minus 30, 7 or 1 days
use only price-history buckets that closed by then; P&L uses Polymarket's resolution. Paper research only."""
from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import os
import random
from concurrent.futures import ThreadPoolExecutor

from .backtest import metrics
from .http import HttpError
from .trades import fee_usd

log = logging.getLogger(__name__)
GAMMA = "https://gamma-api.polymarket.com/events/keyset"
HISTORY = "https://data-api.polymarket.com/v2/prices-history"
CATEGORIES = {"politics": 2, "geopolitics": 100265, "world": 101970, "economy": 100328, "tech": 1401}
DAY = 86400
HORIZONS = {"30": 30 * DAY, "7": 7 * DAY, "1": DAY}
MAX_STALE_S = 2 * DAY
BINS = (0.0, 0.02, 0.05, 0.10, 0.20, 0.40, 0.60, 0.80, 0.90, 0.95, 0.98, 1.0001)


def _ts(s):
    if not s:
        return None
    s = s.replace("Z", "+00:00").replace(" ", "T")
    if len(s) == 10:
        s += "T00:00:00+00:00"
    if s.endswith("+00"):
        s += ":00"
    try:
        return int(dt.datetime.fromisoformat(s).timestamp())
    except ValueError:
        return None


def parse_market(raw: dict, event: dict, category: str) -> dict | None:
    """Resolved Yes/No market, or None."""
    try:
        if json.loads(raw.get("outcomes") or "[]") != ["Yes", "No"]:
            return None
        prices = [float(x) for x in json.loads(raw["outcomePrices"])]
        yes, no = json.loads(raw["clobTokenIds"])
    except (KeyError, TypeError, ValueError):
        return None
    if sorted(prices) != [0.0, 1.0]:
        return None
    fs = raw.get("feeSchedule") or {}
    return {"id": raw["id"], "event_id": event["id"], "event_slug": event.get("slug"), "category": category,
            "question": raw.get("question"), "yes_token": yes, "no_token": no, "yes_won": prices[0] == 1.0,
            "volume": float(raw.get("volumeNum") or raw.get("volume") or 0),
            "start_ts": _ts(raw.get("startDate")), "end_ts": _ts(raw.get("endDate")),
            "closed_ts": _ts(raw.get("closedTime")),
            "fee_rate": float(fs.get("rate", 0.0)) if raw.get("feesEnabled") else 0.0}


def decision_times(m: dict) -> dict:
    """end - horizon, only while the market had been open a day and had not closed yet (both observable then)."""
    out = {}
    for h, s in HORIZONS.items():
        t = m["end_ts"] - s
        if m.get("start_ts") and t < m["start_ts"] + DAY:
            continue
        if m.get("closed_ts") and t >= m["closed_ts"]:
            continue
        out[h] = t
    return out


def price_at(points: list[dict], t: int):
    """Latest bucketed price whose window closed by t (and not older than MAX_STALE_S): (price, observed_ts)."""
    best = None
    for p in points:
        res = p.get("resolution_seconds") or 0
        if res <= 0:
            continue
        if p["timestamp"] + res <= t and (best is None or p["timestamp"] > best["timestamp"]):
            best = p
    if best is None or t - (best["timestamp"] + best["resolution_seconds"]) > MAX_STALE_S:
        return None
    return best["price"], best["timestamp"]


def market_record(client, m: dict) -> dict:
    d = client.get_json(HISTORY, {"token_id": m["yes_token"], "interval": "max"}, cache=False)
    pts = d.get("data") or []
    m = dict(m)
    m["decisions"] = {h: list(pa) for h, t in decision_times(m).items() if (pa := price_at(pts, t))}
    return m


def run_collect(client, min_volume: float = 5e4, out_dir="data/longshot", results_dir="results", workers=8) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "markets.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path):
            try:
                done.add(json.loads(line)["id"])
            except (ValueError, KeyError):
                pass
    seen, todo = set(), []
    for cat, tag in CATEGORIES.items():
        params = {"tag_id": tag, "closed": "true", "limit": 100}
        while True:
            d = client.get_json(GAMMA, params)
            for e in d.get("events") or []:
                for raw in e.get("markets") or []:
                    m = parse_market(raw, e, cat)
                    if m and m["id"] not in seen and m["end_ts"] and m["volume"] >= min_volume:
                        seen.add(m["id"])
                        if m["id"] not in done:
                            todo.append(m)
            nxt = d.get("next_cursor")
            if not nxt or not d.get("events"):
                break
            params = {**params, "after_cursor": nxt}
    log.info("%d markets, %d to fetch", len(seen), len(todo))

    def one(m):
        try:
            return market_record(client, m)
        except (HttpError, OSError, ValueError) as ex:
            log.warning("%s failed, retried next run: %s", m["id"], ex)
            return None

    failed = 0
    with open(path, "a") as f, ThreadPoolExecutor(workers) as ex:
        for i, rec in enumerate(ex.map(one, todo)):
            if rec is None:
                failed += 1
                continue
            f.write(json.dumps(rec) + "\n")
            if i % 1000 == 0:
                f.flush()
                log.info("%d / %d", i, len(todo))
    rows = [json.loads(l) for l in open(path) if l.strip()]
    s = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "markets": len(rows),
         "by_category": dict(collections.Counter(r["category"] for r in rows)),
         "with_decision": {h: sum(h in r["decisions"] for r in rows) for h in HORIZONS},
         "yes_rate": sum(r["yes_won"] for r in rows) / len(rows) if rows else None, "failed_will_retry": failed}
    os.makedirs(results_dir, exist_ok=True)
    json.dump(s, open(os.path.join(results_dir, "longshot_collection.json"), "w"), indent=1)
    return s


def _date(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).date()


def run(markets, lo: float, hi: float, horizon: str, side: str = "NO", stake_usd: float = 10.0, spread: float = 0.01,
        start=None, end=None) -> dict:
    """Buy `side` at the decision when the YES price is in [lo, hi). Cost = that side's price + spread (we cross a
    spread we cannot see in bucketed history) + the market's taker fee. Held to resolution."""
    out = []
    for m in markets:
        d = m["decisions"].get(horizon)
        if not d:
            continue
        p, _ = d
        t = m["end_ts"] - HORIZONS[horizon]
        if not (lo <= p < hi) or (start and _date(t) < start) or (end and _date(t) >= end):
            continue
        price = min((1 - p if side == "NO" else p) + spread, 0.999)
        shares = stake_usd / price
        fee = fee_usd(shares, price, m.get("fee_rate", 0.0))
        won = m["yes_won"] == (side == "YES")
        days = max(((m.get("closed_ts") or m["end_ts"]) - t) / DAY, 1 / 24)
        out.append({"id": m["id"], "event_id": m["event_id"], "city": m["category"], "date": _date(t).isoformat(),
                    "k": horizon, "side": side, "p_model": round(1 - p if side == "NO" else p, 4), "price": price,
                    "shares": shares, "cost": stake_usd, "fee": fee, "won": won, "days": days,
                    "pnl": (shares if won else 0.0) - stake_usd - fee})
    mt = metrics(out)
    mt["avg_days_held"] = sum(t["days"] for t in out) / len(out) if out else None
    mt["roi_ci90_by_event"] = bootstrap_roi(out)
    return {"trades": out, "metrics": mt}


def bootstrap_roi(trades, n: int = 500, seed: int = 0):
    """90% interval of ROI resampling whole events (outcomes in one event are not independent)."""
    by = collections.defaultdict(list)
    for t in trades:
        by[t["event_id"]].append(t)
    ev = list(by.values())
    if len(ev) < 10:
        return None
    rng, rois = random.Random(seed), []
    for _ in range(n):
        s = [t for _ in ev for t in rng.choice(ev)]
        rois.append(sum(t["pnl"] for t in s) / sum(t["cost"] for t in s))
    rois.sort()
    return [rois[int(0.05 * n)], rois[int(0.95 * n)]]


def calibration(markets, horizon: str) -> list[dict]:
    rows = []
    for lo, hi in zip(BINS, BINS[1:]):
        ms = [m for m in markets if horizon in m["decisions"] and lo <= m["decisions"][horizon][0] < hi]
        if not ms:
            continue
        rows.append({"lo": lo, "hi": min(hi, 1.0), "n": len(ms), "events": len({m["event_id"] for m in ms}),
                     "mean_price": sum(m["decisions"][horizon][0] for m in ms) / len(ms),
                     "yes_rate": sum(m["yes_won"] for m in ms) / len(ms)})
    return rows


STRATS = [("NO", lo, hi) for lo, hi in ((0.0, 0.02), (0.02, 0.05), (0.05, 0.10), (0.10, 0.20))] + \
         [("YES", lo, hi) for lo, hi in ((0.80, 0.90), (0.90, 0.95), (0.95, 0.98), (0.98, 1.0))]
MIN_TRAIN_TRADES = 50


def _f(x, n=3):
    return "–" if x is None else f"{x:.{n}f}"


def main(path="data/longshot/markets.jsonl", results="results", md="LONGSHOT.md", spread: float = 0.01) -> dict:
    ms = [json.loads(l) for l in open(path) if l.strip()]
    ends = sorted(_date(m["end_ts"]) for m in ms)
    a, b = ends[len(ends) // 2], ends[len(ends) * 3 // 4]
    win = {"train": (None, a), "validation": (a, b), "test": (b, None)}
    sub = lambda w: [m for m in ms if (win[w][0] is None or _date(m["end_ts"]) >= win[w][0])
                     and (win[w][1] is None or _date(m["end_ts"]) < win[w][1])]
    grid = {}
    for h in HORIZONS:
        for side, lo, hi in STRATS:
            grid[(h, side, lo, hi)] = {w: run(sub(w), lo, hi, h, side, spread=spread)["metrics"] for w in win}
    ok = {k: v for k, v in grid.items() if v["train"]["n_trades"] >= MIN_TRAIN_TRADES}
    best = max(ok, key=lambda k: ok[k]["train"]["roi"]) if ok else None
    cal = {h: calibration(ms, h) for h in HORIZONS}
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "markets": len(ms),
           "spread_assumed": spread, "windows": {k: [str(v[0]), str(v[1])] for k, v in win.items()},
           "calibration": cal,
           "chosen": dict(zip(("horizon", "side", "lo", "hi"), best)) if best else None,
           "chosen_results": grid[best] if best else None,
           "grid": [{"horizon": k[0], "side": k[1], "lo": k[2], "hi": k[3],
                     **{w: {x: v[w][x] for x in ("n_trades", "pnl", "roi", "win_rate", "roi_ci90_by_event",
                                                    "avg_days_held")} for w in win}} for k, v in grid.items()]}
    os.makedirs(results, exist_ok=True)
    json.dump(res, open(os.path.join(results, "longshot.json"), "w"), indent=1)
    L = ["# Research: long-shot bias in Polymarket politics, world, economy and tech markets", "",
         f"Generated {res['generated']}. {len(ms)} resolved Yes/No markets (volume ≥ $50k). Prices: Polymarket "
         "price-history buckets that closed by the decision time (scheduled end date minus 30, 7 or 1 days). "
         f"Costs: the side's price + {spread} assumed spread + the market's taker fee; held to resolution.", "",
         "## Calibration: YES price vs how often YES won", ""]
    for h in HORIZONS:
        L += [f"Decision {h} day(s) before the scheduled end:", "", "| YES price | markets | events | mean price | YES won |",
              "|---|---|---|---|---|"]
        L += [f"| {c['lo']:.2f}–{c['hi']:.2f} | {c['n']} | {c['events']} | {c['mean_price']:.3f} | {c['yes_rate']:.3f} |"
              for c in cal[h]] + [""]
    L += ["## Strategies (train picks one; validation and test are later markets)", "",
          "| horizon | buy | when YES in | train n | train ROI | val n | val ROI | test n | test ROI | test ROI 90% CI "
          "(by event) | days held |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for g in res["grid"]:
        L.append(f"| {g['horizon']}d | {g['side']} | {g['lo']:.2f}–{g['hi']:.2f} | {g['train']['n_trades']} | "
                 f"{_f(g['train']['roi'])} | {g['validation']['n_trades']} | {_f(g['validation']['roi'])} | "
                 f"{g['test']['n_trades']} | {_f(g['test']['roi'])} | "
                 f"{'–' if not g['test']['roi_ci90_by_event'] else '%.3f to %.3f' % tuple(g['test']['roi_ci90_by_event'])}"
                 f" | {_f(g['test']['avg_days_held'], 1)} |")
    v = res["chosen_results"]
    if best:
        edge = v["validation"]["roi"] and v["validation"]["roi"] > 0 and v["test"]["roi"] and v["test"]["roi"] > 0 \
            and v["test"]["roi_ci90_by_event"] and v["test"]["roi_ci90_by_event"][0] > 0
        verdict = (f"Chosen on train: buy {best[1]} {best[0]} days before the end when YES is priced "
                   f"{best[2]:.2f}–{best[3]:.2f}. Validation: {v['validation']['n_trades']} trades, ROI "
                   f"{_f(v['validation']['roi'])}. Test: {v['test']['n_trades']} trades, ROI {_f(v['test']['roi'])}, "
                   f"90% interval {v['test']['roi_ci90_by_event']}, held {_f(v['test']['avg_days_held'], 1)} days on "
                   "average. " + ("Edge survives out of sample by these rules." if edge else
                                  "No demonstrated edge out of sample."))
    else:
        verdict = "No strategy had enough training trades."
    L += ["", "## Verdict", "", verdict, ""]
    open(md, "w").write("\n".join(L))
    print(verdict)
    return res
