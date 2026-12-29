"""How fast does Polymarket's BTC Up/Down price catch up after Binance jumps? For every second inside a market the
fair Up probability is computed from Binance; a 'jump' is a change of at least MIN_JUMP in 5 s. We then look at
Polymarket trades after the jump: how many seconds until one prints near the new fair value, and what a taker who
bought in the jump's direction d seconds later would have paid and earned (Polymarket's resolution, taker fee).
Caveat: trade timestamps are whole seconds and appear to be block times (~2 s), so delays are upper bounds."""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import json

import numpy as np

from ..trades import fee_usd
from . import prices
from .analysis import start_ref

MIN_JUMP = 0.08
JUMP_WINDOW_S = 5
COOLDOWN_S = 60
CATCH_TOL = 0.05
DELAYS = (0, 1, 2, 3, 5, 10, 30)


def ncdf(z: np.ndarray) -> np.ndarray:
    """Standard normal CDF (Abramowitz-Stegun 7.1.26, |error| < 1.5e-7)."""
    x = np.abs(z) / np.sqrt(2)
    t = 1 / (1 + 0.3275911 * x)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-x * x)
    return 0.5 * (1 + np.sign(z) * y)


def fair_path(m, px):
    """Fair Up probability known at each second t in [S + 60, E - 60), same model as model.fair_up; volatility from
    the hour before the market opened."""
    S, E = m["start_ts"], m["end_ts"]
    s0, sig = start_ref(px, m), px.sigma(S, 3600)
    a, b = S + 60 - 1 - px.t0, E - 60 - 1 - px.t0
    if s0 is None or not sig or a < 0 or b > len(px.c):
        return None, None
    t = np.arange(S + 60, E - 60)
    left = (E - t).astype(float)
    eff = np.maximum(left - 40.0, 1.0)                       # 60 s end average: left - 60 + 60/3
    return t, ncdf(np.log(px.c[a:b] / s0) / (sig * np.sqrt(eff)))


def events(m, px, min_jump: float = MIN_JUMP, tol: float = CATCH_TOL):
    ts_, fair = fair_path(m, px)
    if ts_ is None:
        return []
    trades = m["trades"]
    tss = [x[0] for x in trades]
    out, last = [], -10**12
    d = fair[JUMP_WINDOW_S:] - fair[:-JUMP_WINDOW_S]
    for i in np.flatnonzero(np.abs(d) >= min_jump):
        t = int(ts_[i + JUMP_WINDOW_S])
        if t - last < COOLDOWN_S:
            continue
        last = t
        f_after, f_before = float(fair[i + JUMP_WINDOW_S]), float(fair[i])
        direction = 1 if d[i] > 0 else -1
        j0 = bisect.bisect_left(tss, t)
        before = trades[j0 - 1][2] if j0 and t - tss[j0 - 1] <= 120 else None
        catch = next((tss[j] - t for j in range(j0, len(trades))
                      if tss[j] - t <= 120 and abs(trades[j][2] - f_after) <= tol), None)
        entry = {}
        for dl in DELAYS:
            for j in range(bisect.bisect_left(tss, t + dl), len(trades)):
                ts, side, p, _ = trades[j]
                if ts - t > dl + 30:
                    break
                if side == direction:                         # taker bought in the jump's direction: price was there
                    price = p if direction == 1 else round(1 - p, 6)
                    won = m["up_won"] == (direction == 1)
                    sh = 10 / price
                    entry[str(dl)] = {"price": p, "paid": price, "wait_s": ts - t,
                                      "pnl": (sh if won else 0) - 10 - fee_usd(sh, price, m.get("fee_rate", 0.0))}
                    break
        out.append({"slug": m["slug"], "series": m["series"], "date": m["date"], "t": t, "dir": direction,
                    "fair_before": f_before, "fair_after": f_after, "pm_before": before, "catch_up_s": catch,
                    "entry": entry})
    return out


def summarize(evs) -> dict:
    n = len(evs)
    cu = sorted(e["catch_up_s"] for e in evs if e["catch_up_s"] is not None)
    stale = [abs(e["fair_after"] - e["pm_before"]) for e in evs if e["pm_before"] is not None]
    by = {}
    for dl in DELAYS:
        xs = [e["entry"][str(dl)] for e in evs if str(dl) in e["entry"]]
        fair_gap = [(e["fair_after"] if e["dir"] == 1 else 1 - e["fair_after"]) - e["entry"][str(dl)]["paid"]
                    for e in evs if str(dl) in e["entry"]]
        by[str(dl)] = {"n": len(xs), "pnl_per_usd": sum(x["pnl"] for x in xs) / (10 * len(xs)) if xs else None,
                       "avg_gap_to_fair": sum(fair_gap) / len(fair_gap) if fair_gap else None}
    pct = lambda q: cu[min(int(q * len(cu)), len(cu) - 1)] if cu else None
    return {"jumps": n, "caught_up_within_120s": len(cu), "catch_up_s_median": pct(0.5), "catch_up_s_p25": pct(0.25),
            "catch_up_s_p75": pct(0.75),
            "share_caught_by": {str(s): sum(c <= s for c in cu) / n if n else None for s in (1, 2, 3, 5, 10, 30)},
            "median_gap_before": sorted(stale)[len(stale) // 2] if stale else None, "by_delay": by}


def main(path="data/crypto/markets.jsonl", results="results", md="LATENCY.md") -> dict:
    ms = [json.loads(l) for l in open(path) if l.strip()]
    dates = sorted({dt.date.fromisoformat(m["date"]) for m in ms})
    px = prices.Series.load(dates[0] - dt.timedelta(1), dates[-1])
    evs = collections.defaultdict(list)
    for m in ms:
        if m["end_ts"] + 60 <= px.t0 + len(px.c):
            evs[m["series"]] += events(m, px)
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "min_jump": MIN_JUMP,
           "series": {s: summarize(v) for s, v in sorted(evs.items())}}
    json.dump(res, open(f"{results}/latency.json", "w"), indent=1)
    f = lambda x, n=3: "–" if x is None else f"{x:.{n}f}"
    L = ["# Research: how fast does Polymarket catch up with Binance?", "",
         f"Generated {res['generated']}. A jump is a change of ≥ {MIN_JUMP} in the Binance-based fair Up probability "
         f"within {JUMP_WINDOW_S} s (at most one per {COOLDOWN_S} s per market). Catch-up: first Polymarket trade "
         f"within {CATCH_TOL} of the new fair value. Entry at delay d: first taker trade in the jump's direction at "
         "or after t + d (that price was available to a taker), $10, taker fee, held to Polymarket's resolution. "
         "Trade timestamps are whole seconds and look like ~2 s block times, so delays are upper bounds.", ""]
    for s, r in res["series"].items():
        L += [f"## {s} markets", "", f"Jumps: {r['jumps']}; Polymarket caught up within 120 s in "
              f"{r['caught_up_within_120s']}. Catch-up seconds: median {r['catch_up_s_median']}, middle half "
              f"{r['catch_up_s_p25']}–{r['catch_up_s_p75']}. Median gap between Polymarket's last price and the new "
              f"fair value at the jump: {f(r['median_gap_before'])}.", "",
              "Share of jumps caught up by: " + ", ".join(f"{k} s {f(v, 2)}" for k, v in r["share_caught_by"].items()),
              "", "| react after | entries | avg price below fair | P&L per $ |", "|---|---|---|---|"]
        L += [f"| {k} s | {v['n']} | {f(v['avg_gap_to_fair'])} | {f(v['pnl_per_usd'])} |" for k, v in r["by_delay"].items()]
        L += [""]
    open(md, "w").write("\n".join(L))
    for s, r in res["series"].items():
        print(s, json.dumps({k: r[k] for k in ("jumps", "catch_up_s_median", "share_caught_by", "median_gap_before")}),
              {k: (v["n"], f(v["pnl_per_usd"])) for k, v in r["by_delay"].items()})
    return res
