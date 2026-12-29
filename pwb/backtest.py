"""Causal backtest: at 12:00 local on D-2, D-1 and D, compare model bracket probabilities with the last traded
price, buy the side (YES or NO) whose edge clears the margin, fill only against taker buys printed in the next
hour, pay the taker fee, and hold to Polymarket's resolution."""
from __future__ import annotations

import collections
import datetime as dt
import json
import os

from .forecasts import DECISION_DAYS, decision_ts, lead_for_decision
from .model import Blend, ErrorStats, bracket_probs
from .trades import fee_usd, fill_buy, limit_price, ref_price

MARGINS = (0.03, 0.05, 0.08, 0.12)


def _d(e):
    return dt.date.fromisoformat(e["date"])


def usable(events):
    return [e for e in events if e.get("skip") is None]


def make_stats(events, model):
    return Blend(events) if model == "v2" else ErrorStats(events)


def predict(e: dict, k: int, model: str, stats) -> list[float] | None:
    """Bracket probabilities for event e at decision k, using only information available then (None = no view)."""
    d, lead = _d(e), lead_for_decision(k)
    before = d - dt.timedelta(days=k)
    if model == "v2":
        now = {m: v.get(str(lead)) for m, v in (e.get("fc_models") or {}).items()}
        st = stats.stats(e["city"], lead, before, now)
        if st is None:
            return None
        floor = (e.get("obs_so_far") or {}).get(str(k)) if k == 0 else None
        return bracket_probs(st[0], st[1], st[2], e["brackets"], floor_c=floor)
    f = e["forecasts"].get(str(lead))
    st = stats.stats(e["city"], lead, before=before)
    return None if f is None or st is None else bracket_probs(f, st[0], st[1], e["brackets"])


def run(events: list[dict], margin: float, stake_usd: float = 10.0, start: dt.date | None = None,
        end: dt.date | None = None, ks=DECISION_DAYS, stats=None, model: str = "v1") -> dict:
    events = usable(events)
    stats = stats or make_stats(events, model)
    trades_out, no_fill = [], 0
    for e in events:
        d = _d(e)
        if (start and d < start) or (end and d >= end):
            continue
        tz, held = e["meta"]["tz"], set()
        for k in ks:
            t = decision_ts(d, k, tz)
            lead = lead_for_decision(k)
            probs = predict(e, k, model, stats) if t > e["created_ts"] else None
            if probs is None:
                continue
            for i, b in enumerate(e["brackets"]):
                for side, token, p in (("YES", b["yes_token"], probs[i]), ("NO", b["no_token"], 1 - probs[i])):
                    if (i, side) in held:
                        continue
                    ref = ref_price(b["trades"], token, t)
                    if ref is None or p - ref < margin:
                        continue
                    rate = b.get("fee_rate", 0.01)
                    fl = fill_buy(b["trades"], token, t, stake_usd, max_price=limit_price(p, margin, rate))
                    if fl is None:
                        no_fill += 1
                        continue
                    shares, avg = fl
                    fee = fee_usd(shares, avg, rate)   # shortcut: fee at the average fill price
                    won = (e["winner_idx"] == i) == (side == "YES")
                    held.add((i, side))
                    trades_out.append({"slug": e["slug"], "city": e["city"], "date": e["date"], "k": k, "lead": lead,
                                       "bracket": b["label"], "side": side, "p_model": round(p, 4), "ref": ref,
                                       "price": avg, "shares": shares, "cost": shares * avg, "fee": fee, "won": won,
                                       "pnl": (shares if won else 0.0) - shares * avg - fee})
    return {"margin": margin, "trades": trades_out, "metrics": metrics(trades_out, no_fill)}


def metrics(tr: list[dict], no_fill: int = 0) -> dict:
    def agg(rows):
        staked = sum(t["cost"] for t in rows)
        pnl = sum(t["pnl"] for t in rows)
        return {"n_trades": len(rows), "staked": staked, "fees": sum(t["fee"] for t in rows), "pnl": pnl,
                "roi": pnl / staked if staked else None,
                "win_rate": sum(t["won"] for t in rows) / len(rows) if rows else None,
                "avg_edge_at_entry": sum(t["p_model"] - t["price"] for t in rows) / len(rows) if rows else None}
    m = agg(tr)
    m.update(no_fill=no_fill)
    for key in ("city", "k", "side"):
        g = collections.defaultdict(list)
        for t in tr:
            g[t[key]].append(t)
        m[f"by_{key}"] = {str(k): agg(v) for k, v in sorted(g.items())}
    return m


def splits(events: list[dict]) -> dict:
    dates = sorted({_d(e) for e in usable(events)})
    a, b = dates[len(dates) // 2], dates[len(dates) * 3 // 4]
    return {"train": [d for d in dates if d < a], "validation": [d for d in dates if a <= d < b],
            "test": [d for d in dates if d >= b]}


def _window(events, stats, margin, dates, model="v1"):
    return (run(events, margin, start=dates[0], end=dates[-1] + dt.timedelta(days=1), stats=stats, model=model)
            if dates else None)


def main(path: str = "data/events.jsonl", out: str | None = None, model: str = "v1") -> dict:
    out = out or ("results/backtest.json" if model == "v1" else f"results/backtest_{model}.json")
    events = usable([json.loads(l) for l in open(path)])
    stats = make_stats(events, model)
    sp = splits(events)
    train = {m: _window(events, stats, m, sp["train"], model)["metrics"] for m in MARGINS}
    best = max(MARGINS, key=lambda m: train[m]["pnl"])
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "model": model,
           "n_events": len(events),
           "windows": {k: [str(v[0]), str(v[-1])] for k, v in sp.items()}, "train_by_margin": {str(m): train[m]
           for m in MARGINS}, "chosen_margin": best,
           "validation": _window(events, stats, best, sp["validation"], model)["metrics"]}
    test = _window(events, stats, best, sp["test"], model)
    res["test"] = test["metrics"]
    res["test_trades"] = test["trades"]
    months = sorted({e["date"][:7] for e in events})
    folds = []
    for i, mo in enumerate(months[1:], 1):
        prior = [d for d in sorted({_d(e) for e in events}) if d.isoformat()[:7] < mo]
        cur = [d for d in sorted({_d(e) for e in events}) if d.isoformat()[:7] == mo]
        pm = {m: _window(events, stats, m, prior, model)["metrics"]["pnl"] for m in MARGINS}
        m = max(MARGINS, key=pm.get)
        folds.append({"month": mo, "margin": m, **{k: v for k, v in _window(events, stats, m, cur, model)["metrics"].items()
                                                   if not k.startswith("by_")}})
    res["walk_forward"] = folds
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(res, f, indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("n_events", "windows", "chosen_margin")}, default=str))
    for w in ("validation", "test"):
        m = res[w]
        print(w, {k: m[k] for k in ("n_trades", "staked", "fees", "pnl", "roi", "win_rate", "no_fill")})
    print("walk-forward", [(f["month"], f["n_trades"], round(f["pnl"], 2)) for f in folds])
    return res
