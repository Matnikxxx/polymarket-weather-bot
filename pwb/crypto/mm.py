"""Paper market making on BTC Up/Down: quote a bid and an ask around the Binance fair value every 15 s and count a
fill only when a real taker traded strictly through our price (price priority guarantees we would have been hit
first, whatever the queue). Inventory is held to resolution. No orders are ever placed."""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import json

from . import model, prices
from .analysis import VOL_LOOKBACK_S, start_ref

STEP_S = 15
TICK = 0.01
HALF_SPREADS = (0.01, 0.02, 0.03, 0.05)


def run(markets, px, half_spread: float, quote_usd: float = 10.0, latency: int = 2, max_inventory_usd: float = 100.0,
        start=None, end=None) -> dict:
    fills, per_market = [], []
    for m in markets:
        d = dt.date.fromisoformat(m["date"])
        if (start and d < start) or (end and d >= end):
            continue
        S, E = m["start_ts"], m["end_ts"]
        s0 = start_ref(px, m)
        if s0 is None:
            continue
        rate = m.get("fee_rate", 0.0)
        rebate_rate = m.get("rebate_rate", 0.2 if rate > 0 else 0.0)  # shortcut: feeSchedule rebateRate seen = 0.2
        trades, tss = m["trades"], [x[0] for x in m["trades"]]
        pos = cash = rebate = 0.0
        for t in range(S + STEP_S, E - 60 - STEP_S + 1, STEP_S):
            p_now, sig = px.at(t), px.sigma(t, VOL_LOOKBACK_S)
            if p_now is None or not sig:
                continue
            fair = model.fair_up(p_now, s0, sig, E - t)
            if not 0.03 <= fair <= 0.97:
                continue
            bid, ask = round(fair - half_spread, 2), round(fair + half_spread, 2)
            left = {"BUY": quote_usd if pos * fair < max_inventory_usd and bid > 0 else 0.0,
                    "SELL": quote_usd if -pos * (1 - fair) < max_inventory_usd and ask < 1 else 0.0}
            j = bisect.bisect_left(tss, t + latency)
            while j < len(trades) and trades[j][0] < t + latency + STEP_S:
                ts, side, p, size = trades[j]
                j += 1
                if side == 1 and p > ask + 1e-9 and left["SELL"] > 0:       # taker bought through our ask
                    q = min(size, left["SELL"] / ask)
                    left["SELL"] -= q * ask
                    pos, cash, ours, price = pos - q, cash + q * ask, "SELL", ask
                elif side == -1 and p < bid - 1e-9 and left["BUY"] > 0:     # taker sold through our bid
                    q = min(size, left["BUY"] / bid)
                    left["BUY"] -= q * bid
                    pos, cash, ours, price = pos + q, cash - q * bid, "BUY", bid
                else:
                    continue
                r = rebate_rate * rate * q * price * (1 - price)
                rebate += r
                later = px.at(min(ts + 60, E))
                fills.append({"slug": m["slug"], "series": m["series"], "date": m["date"], "ts": ts, "side": ours,
                              "price": price, "shares": q, "fair_at_quote": fair, "rebate": r,
                              "fair_60s_later": model.fair_up(later, s0, sig, max(E - ts - 60, 1)) if later else None})
        settle = pos * (1.0 if m["up_won"] else 0.0)
        per_market.append({"slug": m["slug"], "date": m["date"], "pnl_ex_rebate": cash + settle, "rebate": rebate,
                           "end_inventory": pos})
    return {"fills": fills, "per_market": per_market, "metrics": summarize(fills, per_market)}


def summarize(fills, per_market) -> dict:
    vol = sum(f["shares"] * f["price"] for f in fills)
    ex = sum(m["pnl_ex_rebate"] for m in per_market)
    reb = sum(m["rebate"] for m in per_market)
    # markout: value change of the filled shares one minute later, per $ traded (negative = adverse selection)
    mk = [((f["fair_60s_later"] - f["price"]) if f["side"] == "BUY" else (f["price"] - f["fair_60s_later"])) * f["shares"]
          for f in fills if f["fair_60s_later"] is not None]
    days = collections.defaultdict(float)
    for m in per_market:
        days[m["date"]] += m["pnl_ex_rebate"] + m["rebate"]
    return {"markets": len(per_market), "fills": len(fills), "volume_usd": vol, "pnl_ex_rebate": ex, "rebate": reb,
            "pnl": ex + reb, "pnl_per_usd_traded": (ex + reb) / vol if vol else None,
            "markout_60s_per_usd": sum(mk) / vol if vol else None,
            "positive_days": sum(v > 0 for v in days.values()), "days": len(days)}


def main(path="data/crypto/markets.jsonl", results="results", md="MARKET_MAKING.md") -> dict:
    ms = [json.loads(l) for l in open(path) if l.strip()]
    dates = sorted({dt.date.fromisoformat(m["date"]) for m in ms})
    px = prices.Series.load(dates[0] - dt.timedelta(1), dates[-1])
    px_end = px.t0 + len(px.c)
    ms = [m for m in ms if m["end_ts"] + 60 <= px_end]
    dates = sorted({dt.date.fromisoformat(m["date"]) for m in ms})
    a, b = dates[len(dates) // 2], dates[len(dates) * 3 // 4]
    win = {"train": (dates[0], a), "validation": (a, b), "test": (b, dates[-1] + dt.timedelta(1))}
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "windows": {k: [str(x) for x in v] for k, v in win.items()}, "series": {}}
    for s in sorted({m["series"] for m in ms}):
        sm = [m for m in ms if m["series"] == s]
        train = {h: run(sm, px, h, start=win["train"][0], end=win["train"][1])["metrics"] for h in HALF_SPREADS}
        best = max(HALF_SPREADS, key=lambda h: train[h]["pnl"])
        out = {w: run(sm, px, best, start=win[w][0], end=win[w][1])["metrics"] for w in ("validation", "test")}
        out["test_latency_5s"] = run(sm, px, best, latency=5, start=win["test"][0], end=win["test"][1])["metrics"]
        res["series"][s] = {"train_by_half_spread": train, "chosen_half_spread": best, **out}
    json.dump(res, open(f"{results}/market_making.json", "w"), indent=1)
    f = lambda x, n=2: "–" if x is None else f"{x:.{n}f}"
    row = lambda k, m: (f"| {k} | {m['markets']} | {m['fills']} | {f(m['volume_usd'])} | {f(m['pnl_ex_rebate'])} | "
                        f"{f(m['rebate'])} | {f(m['pnl'])} | {f(m['pnl_per_usd_traded'], 4)} | "
                        f"{f(m['markout_60s_per_usd'], 4)} | {m['positive_days']}/{m['days']} |")
    hdr = ["| | markets | fills | volume $ | P&L before rebate $ | rebate $ | P&L $ | P&L per $ traded | 60 s markout "
           "per $ | positive days |", "|---|---|---|---|---|---|---|---|---|---|"]
    L = ["# Research: paper market making on Polymarket BTC Up/Down", "",
         f"Generated {res['generated']}. Quotes: bid and ask at Binance fair value ± half-spread (rounded to 1¢), "
         "$10 per side, refreshed every 15 s, live 2 s after the decision, none in the last minute; inventory capped "
         "at $100 per side and held to resolution. A fill counts only when a real taker traded strictly through our "
         "price. Rebate: 20% of the taker fee on our fills (assumed from the markets' feeSchedule). Liquidity rewards "
         "are not modelled. No orders are placed.", "", f"Windows: `{json.dumps(res['windows'])}`.", ""]
    verdicts = []
    for s, r in res["series"].items():
        L += [f"## {s} markets", "", "Train by half-spread:", ""] + hdr
        L += [row(f"±{h}", v) for h, v in r["train_by_half_spread"].items()]
        L += ["", f"Chosen half-spread: ±{r['chosen_half_spread']}. Out of sample:", ""] + hdr
        L += [row("validation", r["validation"]), row("test", r["test"]), row("test, latency 5 s", r["test_latency_5s"]), ""]
        v, t = r["validation"], r["test"]
        ok = v["pnl"] > 0 and t["pnl"] > 0 and r["test_latency_5s"]["pnl"] > 0
        verdicts.append(f"**{s}**: validation P&L {f(v['pnl'])} $ on {f(v['volume_usd'])} $ traded, test "
                        f"{f(t['pnl'])} $ on {f(t['volume_usd'])} $ ({t['positive_days']}/{t['days']} positive days). "
                        + ("Positive out of sample by these rules." if ok else "No demonstrated edge out of sample."))
    L += ["## Verdict", ""] + verdicts + [""]
    open(md, "w").write("\n".join(L))
    print("\n".join(verdicts))
    return res
