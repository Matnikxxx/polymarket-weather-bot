"""Is Polymarket less accurate than Betfair, and does buying where it is cheaper than Betfair's snapshot pay after
fees? Decisions use only the snapshot odds (assumed known at snap_ts) and trades before snap_ts; fills use taker buys
in [snap_ts, snap_ts + 3h) at or below a limit fixed at snap_ts. P&L uses Polymarket's resolution."""
from __future__ import annotations

import collections
import datetime as dt
import json
import math

from ..backtest import metrics
from ..trades import fee_usd, fill_buy, limit_price, ref_price
from . import fd

MARGINS = (0.02, 0.03, 0.05, 0.08)
FILL_WINDOW_S = 3 * 3600
KEYS = "HDA"


def _last(trades, token, t):
    p = None
    for x in trades:
        if x["ts"] >= t:
            break
        if x["token"] == token:
            p = x
    return p


def accuracy(games, start=None, end=None, offset_s: int = 3600, fresh_s: int | None = None) -> dict:
    """Multi-class Brier and log loss of Polymarket (last YES prices before kickoff - offset, normalised), Betfair
    closing, Betfair snapshot and the bookmaker-average closing odds, on games where every source has a view."""
    srcs = ("polymarket", "bf_close", "bf_snap", "avg_close")
    acc = {s: [0.0, 0.0] for s in srcs}
    n = 0
    for g in games:
        d = dt.date.fromisoformat(g["date"])
        if (start and d < start) or (end and d >= end):
            continue
        t = g["kickoff_ts"] - offset_s
        last = [_last(o["trades"], o["yes_token"], t) for o in g["outcomes"]]
        if None in last or (fresh_s and any(t - x["ts"] > fresh_s for x in last)):
            continue
        s = sum(x["price"] for x in last)
        probs = {"polymarket": [x["price"] / s for x in last] if s > 0 else None,
                 **{k: fd.novig(g.get(k)) for k in srcs[1:]}}
        if any(v is None for v in probs.values()):
            continue
        n += 1
        w = g["winner_idx"]
        for k, p in probs.items():
            acc[k][0] += sum((p[i] - (i == w)) ** 2 for i in range(3))
            acc[k][1] += -math.log(max(p[w], 1e-6))
    return {"n": n, **{k: {"brier": v[0] / n, "logloss": v[1] / n} if n else None for k, v in acc.items()}}


def run(games, margin: float, stake_usd: float = 10.0, start=None, end=None) -> dict:
    out, no_fill = [], 0
    for g in games:
        d = dt.date.fromisoformat(g["date"])
        if (start and d < start) or (end and d >= end):
            continue
        q, close = fd.novig(g.get("bf_snap")), fd.novig(g.get("bf_close"))
        t = g["snap_ts"]
        if q is None or t >= g["kickoff_ts"] or (g.get("created_ts") and t <= g["created_ts"]):
            continue
        for i, o in enumerate(g["outcomes"]):
            for side, token, p, pc in (("YES", o["yes_token"], q[i], close and close[i]),
                                       ("NO", o["no_token"], 1 - q[i], close and 1 - close[i])):
                ref = ref_price(o["trades"], token, t)
                if ref is None or p - ref < margin:
                    continue
                rate = o.get("fee_rate", 0.0)
                fl = fill_buy(o["trades"], token, t, stake_usd, window_s=FILL_WINDOW_S,
                              max_price=limit_price(p, margin, rate))
                if fl is None:
                    no_fill += 1
                    continue
                shares, avg = fl
                fee = fee_usd(shares, avg, rate)   # shortcut: fee at the average fill price
                won = o["won"] == (side == "YES")
                out.append({"slug": g["slug"], "city": g["league"], "date": g["date"], "k": 0, "outcome": KEYS[i],
                            "side": side, "p_model": round(p, 4), "ref": ref, "price": avg, "shares": shares,
                            "cost": shares * avg, "fee": fee, "won": won, "clv": None if pc is None else pc - avg,
                            "pnl": (shares if won else 0.0) - shares * avg - fee})
    m = metrics(out, no_fill)
    clv = [t["clv"] for t in out if t["clv"] is not None]
    m["avg_clv"] = sum(clv) / len(clv) if clv else None
    m["clv_positive_share"] = sum(c > 0 for c in clv) / len(clv) if clv else None
    return {"margin": margin, "trades": out, "metrics": m}


def splits(games):
    dates = sorted({dt.date.fromisoformat(g["date"]) for g in games})
    a, b = dates[len(dates) // 2], dates[len(dates) * 3 // 4]
    return {"train": [d for d in dates if d < a], "validation": [d for d in dates if a <= d < b],
            "test": [d for d in dates if d >= b]}


def _win(games, margin, ds):
    return run(games, margin, start=ds[0], end=ds[-1] + dt.timedelta(days=1)) if ds else None


def main(path="data/soccer/games.jsonl", results="results", leagues=None, tag="soccer") -> dict:
    games = [g for g in (json.loads(l) for l in open(path) if l.strip()) if leagues is None or g["league"] in leagues]
    sp = splits(games)
    rng = lambda w: dict(start=sp[w][0], end=sp[w][-1] + dt.timedelta(days=1))
    acc = {w: accuracy(games, **(rng(w) if w != "all" else {})) for w in ("all", "validation", "test")}
    acc["all_fresh_2h"] = accuracy(games, fresh_s=2 * 3600)
    acc["all_kickoff_minus_6h"] = accuracy(games, offset_s=6 * 3600)
    train = {m: _win(games, m, sp["train"])["metrics"] for m in MARGINS}
    best = max(MARGINS, key=lambda m: train[m]["pnl"])
    test = _win(games, best, sp["test"])
    months = sorted({d.strftime("%Y-%m") for d in sum(sp.values(), [])})
    folds = []
    for mo in months:
        prior = [d for d in sum(sp.values(), []) if d.strftime("%Y-%m") < mo]
        cur = [d for d in sum(sp.values(), []) if d.strftime("%Y-%m") == mo]
        if not prior:
            continue
        m = max(MARGINS, key=lambda x: _win(games, x, prior)["metrics"]["pnl"])
        r = _win(games, m, cur)["metrics"]
        folds.append({"month": mo, "margin": m, "n_trades": r["n_trades"], "pnl": r["pnl"], "roi": r["roi"],
                      "avg_clv": r["avg_clv"]})
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "n_games": len(games),
           "windows": {k: [str(v[0]), str(v[-1])] for k, v in sp.items()}, "train_by_margin": train,
           "chosen_margin": best, "validation": _win(games, best, sp["validation"])["metrics"],
           "test": test["metrics"], "test_trades": test["trades"], "walk_forward": folds}
    json.dump(acc, open(f"{results}/{tag}_accuracy.json", "w"), indent=1)
    json.dump(res, open(f"{results}/{tag}_backtest.json", "w"), indent=1)
    return {"accuracy": acc, **{k: v for k, v in res.items() if k != "test_trades"}}
