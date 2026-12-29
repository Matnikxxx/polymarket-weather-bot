"""Market vs model comparison and RESEARCH.md. Every number in the report comes from results/*.json."""
from __future__ import annotations

import datetime as dt
import json

from .backtest import splits, usable
from .forecasts import DECISION_DAYS, decision_ts, lead_for_decision
from .model import ErrorStats, brier, bracket_probs, calibration
from .trades import ref_price


def compare(events, start=None, end=None, ks=DECISION_DAYS) -> dict:
    """Brier score of the model vs the market (last traded YES prices, normalised to sum 1) at each decision time,
    on events where every bracket has traded before the decision."""
    events = usable(events)
    stats = ErrorStats(events)
    rows = {}
    mkt_pairs, mdl_pairs = [], []
    for e in events:
        d = dt.date.fromisoformat(e["date"])
        if (start and d < start) or (end and d >= end):
            continue
        for k in ks:
            t, lead = decision_ts(d, k, e["meta"]["tz"]), lead_for_decision(k)
            f, st = e["forecasts"].get(str(lead)), stats.stats(e["city"], lead, before=d - dt.timedelta(days=k))
            refs = [ref_price(b["trades"], b["yes_token"], t) for b in e["brackets"]]
            if t <= e["created_ts"] or f is None or st is None or None in refs or sum(refs) <= 0:
                continue
            mkt = [r / sum(refs) for r in refs]
            mdl = bracket_probs(f, st[0], st[1], e["brackets"])
            w = e["winner_idx"]
            r = rows.setdefault(str(lead), {"n": 0, "brier_market": 0.0, "brier_model": 0.0})
            r["n"] += 1
            r["brier_market"] += brier(mkt, w)
            r["brier_model"] += brier(mdl, w)
            if k == 1:
                mkt_pairs += [(refs[i], i == w) for i in range(len(refs))]
                mdl_pairs += [(mdl[i], i == w) for i in range(len(mdl))]
    for r in rows.values():
        r["brier_market"] /= r["n"]
        r["brier_model"] /= r["n"]
    return {"by_lead": dict(sorted(rows.items())), "market_calibration": calibration(mkt_pairs),
            "model_calibration": calibration(mdl_pairs)}


def _f(x, nd=2):
    return "–" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def _mtable(rows: dict) -> list[str]:
    out = ["| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |", "|---|---|---|---|---|---|---|---|"]
    for name, m in rows.items():
        out.append(f"| {name} | {m['n_trades']} | {_f(m['staked'])} | {_f(m['fees'])} | {_f(m['pnl'])} | "
                   f"{_f(m['roi'], 3)} | {_f(m['win_rate'], 3)} | {m.get('no_fill', '–')} |")
    return out


def main(events_path="data/events.jsonl"):
    events = usable([json.loads(l) for l in open(events_path)])
    col = json.load(open("results/collection_summary.json"))
    bt = json.load(open("results/backtest.json"))
    sp = splits(events)
    cmp_all = compare(events)
    cmp_test = compare(events, start=sp["test"][0], end=sp["test"][-1] + dt.timedelta(days=1))
    json.dump({"all": cmp_all, "test": cmp_test}, open("results/calibration.json", "w"), indent=1)
    L = ["# Research: Polymarket daily-temperature markets", "",
         f"Generated {bt['generated']} from `results/collection_summary.json`, `results/backtest.json` and "
         "`results/calibration.json`. Real data only.", "", "## Data", "",
         f"Cities: {', '.join(col['cities'])}. Usable events: {bt['n_events']}. Counts: `{json.dumps(col['counts'])}`.",
         "", f"Resolution check (recomputed bracket from archived METARs vs Polymarket's result): "
         f"`{json.dumps(col['resolution_check'])}`.", "",
         "## Is the model better than the market? (Brier score, lower is better)", "",
         "| lead (days) | events | market (all) | model (all) | market (test) | model (test) |", "|---|---|---|---|---|---|"]
    for lead, r in cmp_all["by_lead"].items():
        t = cmp_test["by_lead"].get(lead, {})
        L.append(f"| {lead} | {r['n']} | {_f(r['brier_market'], 4)} | {_f(r['brier_model'], 4)} | "
                 f"{_f(t.get('brier_market'), 4)} | {_f(t.get('brier_model'), 4)} |")
    L += ["", "Lead 3 = decision at noon two days before, lead 2 = the day before, lead 1 = noon on the day.", "",
          "## Market calibration (last YES price before noon the day before vs outcome)", "",
          "| price bin | n | mean price | won |", "|---|---|---|---|"]
    L += [f"| {r['bin_lo']:.1f}–{r['bin_hi']:.1f} | {r['n']} | {r['mean_p']:.3f} | {r['freq']:.3f} |"
          for r in cmp_all["market_calibration"]]
    L += ["", "## Backtest", "", f"Windows: `{json.dumps(bt['windows'])}`. Margin chosen on train: "
          f"**{bt['chosen_margin']}**. Stake $10 per position, taker fills only, fees included.", "", "Train by margin:", ""]
    L += _mtable({f"margin {m}": v for m, v in bt["train_by_margin"].items()})
    L += ["", "Chosen margin, out of sample:", ""] + _mtable({"validation": bt["validation"], "test": bt["test"]})
    L += ["", "Test window by city:", ""] + _mtable(bt["test"]["by_city"])
    L += ["", "Test window by decision day (k = days before the target date):", ""] + _mtable(bt["test"]["by_k"])
    L += ["", "Walk-forward (margin chosen on all prior months):", "", "| month | margin | trades | P&L $ | ROI |",
          "|---|---|---|---|---|"]
    L += [f"| {f['month']} | {f['margin']} | {f['n_trades']} | {_f(f['pnl'])} | {_f(f['roi'], 3)} |"
          for f in bt["walk_forward"]]
    pos = [f for f in bt["walk_forward"] if f["n_trades"]]
    wins = sum(f["pnl"] > 0 for f in pos)
    t = bt["test"]
    edge = t["pnl"] > 0 and bt["validation"]["pnl"] > 0 and pos and wins / len(pos) > 0.5
    L += ["", "## Verdict", "",
          (f"Test window: {t['n_trades']} trades, P&L {_f(t['pnl'])} $ on {_f(t['staked'])} $ staked "
           f"(ROI {_f(t['roi'], 3)}); validation P&L {_f(bt['validation']['pnl'])} $; walk-forward positive in "
           f"{wins} of {len(pos)} months with trades. ")
          + ("By these rules the edge survives out of sample; next step is live paper trading." if edge else
             "By these rules there is no demonstrated edge out of sample.")]
    open("RESEARCH.md", "w").write("\n".join(L) + "\n")
    print("\n".join(L[-3:]))
