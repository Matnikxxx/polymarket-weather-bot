"""Market vs model comparison and RESEARCH.md. Every number in the report comes from results/*.json."""
from __future__ import annotations

import datetime as dt
import json

from .backtest import make_stats, predict, splits, usable
from .forecasts import DECISION_DAYS, decision_ts, lead_for_decision
from .model import brier, calibration
from .trades import ref_price


def compare(events, start=None, end=None, ks=DECISION_DAYS, models=("v1",)) -> dict:
    """Brier score of each model and of the market (last traded YES prices, normalised to sum 1) at each decision
    time, on events where every bracket has traded before the decision and every model has a prediction."""
    events = usable(events)
    stats = {m: make_stats(events, m) for m in models}
    rows, mkt_pairs, mdl_pairs = {}, [], {m: [] for m in models}
    for e in events:
        d = dt.date.fromisoformat(e["date"])
        if (start and d < start) or (end and d >= end):
            continue
        for k in ks:
            t, lead = decision_ts(d, k, e["meta"]["tz"]), lead_for_decision(k)
            refs = [ref_price(b["trades"], b["yes_token"], t) for b in e["brackets"]]
            if t <= e["created_ts"] or None in refs or sum(refs) <= 0:
                continue
            preds = {m: predict(e, k, m, stats[m]) for m in models}
            if any(p is None for p in preds.values()):
                continue
            mkt = [r / sum(refs) for r in refs]
            w = e["winner_idx"]
            r = rows.setdefault(str(lead), {"n": 0, "brier_market": 0.0, **{f"brier_{m}": 0.0 for m in models}})
            r["n"] += 1
            r["brier_market"] += brier(mkt, w)
            for m, p in preds.items():
                r[f"brier_{m}"] += brier(p, w)
            if k == 1:
                mkt_pairs += [(mkt[i], i == w) for i in range(len(mkt))]
                for m, p in preds.items():
                    mdl_pairs[m] += [(p[i], i == w) for i in range(len(p))]
    for r in rows.values():
        for key in r:
            if key.startswith("brier_"):
                r[key] /= r["n"]
    return {"by_lead": dict(sorted(rows.items())), "market_calibration": calibration(mkt_pairs),
            **{f"{m}_calibration": calibration(v) for m, v in mdl_pairs.items()}}


def _f(x, nd=2):
    return "–" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def _mtable(rows: dict) -> list[str]:
    out = ["| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |", "|---|---|---|---|---|---|---|---|"]
    for name, m in rows.items():
        out.append(f"| {name} | {m['n_trades']} | {_f(m['staked'])} | {_f(m['fees'])} | {_f(m['pnl'])} | "
                   f"{_f(m['roi'], 3)} | {_f(m['win_rate'], 3)} | {m.get('no_fill', '–')} |")
    return out


def _bt_section(bt: dict, name: str) -> list[str]:
    L = [f"### {name}", "", f"Windows: `{json.dumps(bt['windows'])}`. Margin chosen on train: **{bt['chosen_margin']}**. "
         "Stake $10 per position, limit-order taker fills only, fees included.", "", "Train by margin:", ""]
    L += _mtable({f"margin {m}": v for m, v in bt["train_by_margin"].items()})
    L += ["", "Chosen margin, out of sample:", ""] + _mtable({"validation": bt["validation"], "test": bt["test"]})
    L += ["", "Test window by city:", ""] + _mtable(bt["test"]["by_city"])
    L += ["", "Test window by decision day (k = days before the target date):", ""] + _mtable(bt["test"]["by_k"])
    L += ["", "Walk-forward (margin chosen on all prior months):", "", "| month | margin | trades | P&L $ | ROI |",
          "|---|---|---|---|---|"]
    L += [f"| {f['month']} | {f['margin']} | {f['n_trades']} | {_f(f['pnl'])} | {_f(f['roi'], 3)} |"
          for f in bt["walk_forward"]]
    return L + [""]


def _verdict(bt: dict, cmp_val: dict, cmp_test: dict, model: str) -> str:
    beats = all(r[f"brier_{model}"] < r["brier_market"] for c in (cmp_val, cmp_test) for r in c["by_lead"].values())
    pos = [f for f in bt["walk_forward"] if f["n_trades"]]
    wins = sum(f["pnl"] > 0 for f in pos)
    t, v = bt["test"], bt["validation"]
    edge = beats and t["pnl"] > 0 and v["pnl"] > 0 and pos and wins / len(pos) > 0.5
    return (f"**{model}**: beats the market's Brier at every lead on validation and test: {'yes' if beats else 'no'}. "
            f"Test {t['n_trades']} trades, P&L {_f(t['pnl'])} $ on {_f(t['staked'])} $ (ROI {_f(t['roi'], 3)}); "
            f"validation P&L {_f(v['pnl'])} $; walk-forward positive in {wins} of {len(pos)} months with trades. "
            + ("Edge survives out of sample by these rules." if edge else "No demonstrated edge out of sample."))


def main(events_path="data/events.jsonl"):
    import os
    events = usable([json.loads(l) for l in open(events_path)])
    col = json.load(open("results/collection_summary.json"))
    bts = {m: json.load(open(f)) for m, f in (("v1", "results/backtest.json"), ("v2", "results/backtest_v2.json"))
           if os.path.exists(f)}
    models = tuple(bts)
    sp = splits(events)
    win = lambda w: dict(start=sp[w][0], end=sp[w][-1] + dt.timedelta(days=1))
    cmp_all = compare(events, models=models)
    cmp_val = compare(events, models=models, **win("validation"))
    cmp_test = compare(events, models=models, **win("test"))
    json.dump({"all": cmp_all, "validation": cmp_val, "test": cmp_test}, open("results/calibration.json", "w"), indent=1)
    gen = max(b["generated"] for b in bts.values())
    L = ["# Research: Polymarket daily-temperature markets", "",
         f"Generated {gen} from `results/collection_summary.json`, `results/backtest*.json` and "
         "`results/calibration.json`. Real data only.", "",
         "Models: **v1** = one forecast (Open-Meteo default) with per-city error stats; **v2** = inverse-MSE blend of "
         "8 weather models plus, on the day, the observed max so far as a hard floor.", "", "## Data", "",
         f"Cities: {', '.join(col['cities'])}. Usable events: {next(iter(bts.values()))['n_events']}. "
         f"Counts: `{json.dumps(col['counts'])}`.", "",
         f"Resolution check (recomputed bracket from archived observations vs Polymarket's result): "
         f"`{json.dumps(col['resolution_check'])}`.", "",
         "## Are the models better than the market? (Brier score, lower is better; same events for all)", "",
         "| lead (days) | window | events | market | " + " | ".join(models) + " |",
         "|---|---|---|---|" + "---|" * len(models)]
    for wname, c in (("all", cmp_all), ("validation", cmp_val), ("test", cmp_test)):
        for lead, r in c["by_lead"].items():
            L.append(f"| {lead} | {wname} | {r['n']} | {_f(r['brier_market'], 4)} | "
                     + " | ".join(_f(r[f'brier_{m}'], 4) for m in models) + " |")
    L += ["", "Lead 3 = decision at noon two days before, lead 2 = the day before, lead 1 = noon on the day.", "",
          "## Calibration (noon the day before: price or probability vs how often the bracket won)", "",
          "| bin | market n | market mean | market won | " + " | ".join(f"{m} n | {m} mean | {m} won" for m in models)
          + " |", "|---|---|---|---|" + "---|---|---|" * len(models)]
    bins = {r["bin_lo"]: r for r in cmp_all["market_calibration"]}
    mb = {m: {r["bin_lo"]: r for r in cmp_all[f"{m}_calibration"]} for m in models}
    for lo in sorted(set(bins) | {k for v in mb.values() for k in v}):
        cell = lambda r: f"{r['n']} | {r['mean_p']:.3f} | {r['freq']:.3f}" if r else "– | – | –"
        L.append(f"| {lo:.1f}–{lo + 0.1:.1f} | {cell(bins.get(lo))} | " + " | ".join(cell(mb[m].get(lo)) for m in models)
                 + " |")
    L += ["", "## Backtests", ""]
    for m in models:
        L += _bt_section(bts[m], m)
    L += ["## Verdict", ""] + [_verdict(bts[m], cmp_val, cmp_test, m) + "\n" for m in models]
    open("RESEARCH.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L[-len(models) - 1:]))
