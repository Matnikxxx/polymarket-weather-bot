"""Does Polymarket's BTC Up/Down price lag Binance? Decisions every 15 s inside each market's window use only Binance
closes and Polymarket trades before t; fills are taker trades from t + latency on, at or below a limit fixed at t.
P&L uses Polymarket's resolution and each market's taker fee."""
from __future__ import annotations

import bisect
import datetime as dt
import json

from ..backtest import metrics
from ..trades import fee_usd, limit_price
from . import model, prices

STEP_S = 15
REF_MAX_AGE_S = 120
FILL_WINDOW_S = 30
MARGINS = (0.02, 0.03, 0.05, 0.08, 0.12)
VOL_LOOKBACK_S = 3600


def _ref(trades, t, ts=None):
    """Last traded Up price before t, if not older than REF_MAX_AGE_S."""
    ts = ts if ts is not None else [x[0] for x in trades]
    i = bisect.bisect_left(ts, t) - 1
    return trades[i][2] if i >= 0 and t - ts[i] <= REF_MAX_AGE_S else None


def start_ref(px, m, how="start_before"):
    S = m["start_ts"]
    return px.twap(S - 60, S) if how == "start_before" else px.twap(S, S + 60)


def resolution_check(markets, px) -> dict:
    out = {}
    for how in ("start_before", "start_after"):
        n = agree = 0
        for m in markets:
            a = start_ref(px, m, how)
            E = m["end_ts"]
            b = px.twap(E - 60, E) if how == "start_before" else px.twap(E, E + 60)
            if a is None or b is None:
                continue
            n += 1
            agree += (b >= a) == m["up_won"]
        out[how] = {"n": n, "agree": agree, "rate": agree / n if n else None}
    return out


def run(markets, px, margin: float, latency: int = 2, stake_usd: float = 10.0, start=None, end=None,
        how: str = "start_before", collect_points: bool = False) -> dict:
    out, points, no_fill = [], [], 0
    for m in markets:
        d = dt.date.fromisoformat(m["date"])
        if (start and d < start) or (end and d >= end):
            continue
        S, E = m["start_ts"], m["end_ts"]
        t0 = S if how == "start_before" else S + 60
        s0 = start_ref(px, m, how)
        if s0 is None:
            continue
        held, rate = set(), m.get("fee_rate", 0.0)
        tss = [x[0] for x in m["trades"]]
        for t in range(t0 + STEP_S, E - STEP_S + 1, STEP_S):
            p_now, sig = px.at(t), px.sigma(t, VOL_LOOKBACK_S)
            ref = _ref(m["trades"], t, tss)
            if p_now is None or not sig or ref is None:
                continue
            p = model.fair_up(p_now, s0, sig, E - t)
            if collect_points and (t - S) % 300 == 0:
                points.append((p, ref, m["up_won"]))
            for side, fair, mkt in (("UP", p, ref), ("DOWN", 1 - p, 1 - ref)):
                if side in held or fair - mkt < margin:
                    continue
                j = bisect.bisect_left(tss, t + latency)
                fl = model.fill(m["trades"][j:], side, t, latency, FILL_WINDOW_S, limit_price(fair, margin, rate),
                                stake_usd)
                if fl is None:
                    no_fill += 1
                    continue
                shares, avg = fl
                fee = fee_usd(shares, avg, rate)
                won = m["up_won"] == (side == "UP")
                held.add(side)
                out.append({"slug": m["slug"], "city": m["series"], "date": m["date"], "k": f"{(E - t) // 60:03d}m",
                            "side": side, "p_model": round(fair, 4), "ref": mkt, "price": avg, "shares": shares,
                            "cost": shares * avg, "fee": fee, "won": won,
                            "pnl": (shares if won else 0.0) - shares * avg - fee})
    mt = metrics(out, no_fill)
    mt.pop("by_k", None)
    res = {"margin": margin, "trades": out, "metrics": mt}
    if collect_points:
        res["points"] = points
    return res


def brier(points):
    n = len(points)
    if not n:
        return None
    return {"n": n, "model": sum((p - w) ** 2 for p, _, w in points) / n,
            "polymarket": sum((r - w) ** 2 for _, r, w in points) / n}


def main(path="data/crypto/markets.jsonl", results="results", md="CRYPTO.md") -> dict:
    ms = [json.loads(l) for l in open(path) if l.strip()]
    dates = sorted({dt.date.fromisoformat(m["date"]) for m in ms})
    px = prices.Series.load(dates[0] - dt.timedelta(1), dates[-1])
    px_end = px.t0 + len(px.c)
    ms = [m for m in ms if m["end_ts"] + 60 <= px_end]          # price file for the next day not published yet
    dates = sorted({dt.date.fromisoformat(m["date"]) for m in ms})
    rc = resolution_check(ms, px)
    how = max(rc, key=lambda k: rc[k]["rate"] or 0)
    a, b = dates[len(dates) // 2], dates[len(dates) * 3 // 4]
    win = {"train": (dates[0], a), "validation": (a, b), "test": (b, dates[-1] + dt.timedelta(1))}
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "markets": len(ms),
           "resolution_check": rc, "start_definition": how, "windows": {k: [str(x) for x in v] for k, v in win.items()},
           "series": {}}
    for s in sorted({m["series"] for m in ms}):
        sm = [m for m in ms if m["series"] == s]
        train = {mg: run(sm, px, mg, start=win["train"][0], end=win["train"][1], how=how)["metrics"] for mg in MARGINS}
        best = max(MARGINS, key=lambda mg: train[mg]["pnl"])
        val = run(sm, px, best, start=win["validation"][0], end=win["validation"][1], how=how)["metrics"]
        test = run(sm, px, best, start=win["test"][0], end=win["test"][1], how=how, collect_points=True)
        lat = {L: run(sm, px, best, latency=L, start=win["test"][0], end=win["test"][1], how=how)["metrics"]
               for L in (5, 10)}
        res["series"][s] = {"markets": len(sm), "train_by_margin": train, "chosen_margin": best, "validation": val,
                            "test": test["metrics"], "test_brier_every_5min": brier(test["points"]),
                            "test_latency": {str(k): v for k, v in lat.items()}}
    json.dump(res, open(f"{results}/crypto.json", "w"), indent=1)
    write_md(res, md)
    return res


def write_md(res, md):
    f = lambda x, n=3: "–" if x is None else f"{x:.{n}f}"
    row = lambda k, m: (f"| {k} | {m['n_trades']} | {f(m['staked'], 2)} | {f(m['fees'], 2)} | {f(m['pnl'], 2)} | "
                        f"{f(m['roi'])} | {f(m['win_rate'])} | {m.get('no_fill', '–')} |")
    hdr = ["| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |", "|---|---|---|---|---|---|---|---|"]
    L = ["# Research: Polymarket BTC Up/Down vs Binance", "",
         f"Generated {res['generated']}. {res['markets']} resolved markets. Fair value from Binance BTCUSDT 1-second "
         "closes (driftless random walk, volatility from the previous hour). Decisions every 15 s; taker fills from "
         "t + latency for 30 s at a limit fixed at t; Polymarket fees included. Real data only.", "",
         f"Resolution check (Binance 60 s averages vs Polymarket's result): `{json.dumps(res['resolution_check'])}`; "
         f"start definition used: `{res['start_definition']}`.", f"Windows: `{json.dumps(res['windows'])}`.", ""]
    verdicts = []
    for s, r in res["series"].items():
        L += [f"## {s} markets ({r['markets']})", "", "Train by margin:", ""] + hdr
        L += [row(f"margin {k}", v) for k, v in r["train_by_margin"].items()]
        L += ["", f"Chosen margin: {r['chosen_margin']}. Out of sample (latency 2 s):", ""] + hdr
        L += [row("validation", r["validation"]), row("test", r["test"])]
        L += [row(f"test, latency {k} s", v) for k, v in r["test_latency"].items()]
        b = r["test_brier_every_5min"]
        if b:
            L += ["", f"Accuracy on the test window, sampled every 5 minutes ({b['n']} points, Brier, lower is "
                  f"better): model {f(b['model'], 4)}, Polymarket {f(b['polymarket'], 4)}."]
        L += [""]
        v, t = r["validation"], r["test"]
        ok = v["pnl"] > 0 and t["pnl"] > 0 and r["test_latency"]["5"]["pnl"] > 0
        verdicts.append(f"**{s}**: validation P&L {f(v['pnl'], 2)} $ ({v['n_trades']} trades), test P&L "
                        f"{f(t['pnl'], 2)} $ ({t['n_trades']} trades, ROI {f(t['roi'])}), test with 5 s latency "
                        f"{f(r['test_latency']['5']['pnl'], 2)} $. " +
                        ("Positive out of sample by these rules." if ok else "No demonstrated edge out of sample."))
    L += ["## Verdict", ""] + verdicts + [""]
    open(md, "w").write("\n".join(L))
    print("\n".join(verdicts))
