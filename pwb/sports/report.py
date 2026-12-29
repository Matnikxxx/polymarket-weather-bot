"""SPORTS.md from the soccer analysis results."""
from __future__ import annotations

import json


def _f(x, n=2):
    return "–" if x is None else f"{x:.{n}f}"


def _mt(rows: dict) -> list[str]:
    L = ["| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k, m in rows.items():
        L.append(f"| {k} | {m['n_trades']} | {_f(m['staked'])} | {_f(m['fees'])} | {_f(m['pnl'])} | {_f(m['roi'], 3)} | "
                 f"{_f(m['win_rate'], 3)} | {_f(m.get('avg_clv'), 4)} | {_f(m.get('clv_positive_share'), 3)} | "
                 f"{m.get('no_fill', '–')} |")
    return L


def write(res: dict, path: str = "SPORTS.md", collection: dict | None = None) -> str:
    if collection is None:
        collection = json.load(open("results/soccer_collection.json"))
    L = ["# Research: Polymarket soccer match markets vs Betfair Exchange", "",
         f"Generated {res.get('generated', '')}. Real data only: football-data.co.uk (results, Betfair Exchange and "
         "bookmaker-average odds) matched to Polymarket home/draw/away markets and their trades.", "",
         "## Data", "", f"Games: {res['n_games']}. Collection by league: `{json.dumps(collection.get('by_league'))}`.", "",
         "## Is Polymarket less accurate than the sharp market? (lower is better, same games for every source)", "",
         "| sample | games | Polymarket Brier | Betfair close | Betfair snapshot | bookmaker avg close | "
         "Polymarket log loss | Betfair close log loss |", "|---|---|---|---|---|---|---|---|"]
    for k, a in res["accuracy"].items():
        if not a or not a.get("n"):
            continue
        L.append(f"| {k} | {a['n']} | {_f(a['polymarket']['brier'], 4)} | {_f(a['bf_close']['brier'], 4)} | "
                 f"{_f(a['bf_snap']['brier'], 4)} | {_f(a['avg_close']['brier'], 4)} | "
                 f"{_f(a['polymarket']['logloss'], 4)} | {_f(a['bf_close']['logloss'], 4)} |")
    L += ["", "Polymarket = last traded YES prices 1 h before kickoff (6 h for the `kickoff_minus_6h` row; "
          "`fresh_2h` keeps only games whose three prices traded in the last 2 h), normalised to sum 1.", "",
          "## Backtest: buy on Polymarket where it is cheaper than the Betfair snapshot", "",
          f"Windows: `{json.dumps(res['windows'])}`. Margin chosen on train: **{res['chosen_margin']}**. $10 per "
          "position, limit price fixed at the decision time (18:00 UK on the snapshot day), taker fills within 3 h, "
          "Polymarket fees included. CLV = Betfair closing no-vig probability minus our price.", "", "Train by margin:", ""]
    L += _mt({f"margin {m}": v for m, v in res["train_by_margin"].items()})
    L += ["", "Out of sample:", ""] + _mt({"validation": res["validation"], "test": res["test"]})
    for key in ("by_city", "by_side"):
        if res["test"].get(key):
            L += ["", f"Test {key.replace('by_city', 'by league').replace('by_side', 'by side')}:", ""]
            L += _mt(res["test"][key])
    L += ["", "Walk-forward (margin chosen on all prior months):", "", "| month | margin | trades | P&L $ | ROI | avg CLV |",
          "|---|---|---|---|---|---|"]
    L += [f"| {f['month']} | {f['margin']} | {f['n_trades']} | {_f(f['pnl'])} | {_f(f['roi'], 3)} | "
          f"{_f(f['avg_clv'], 4)} |" for f in res["walk_forward"]]
    v, t = res["validation"], res["test"]
    wf = [f for f in res["walk_forward"] if f["n_trades"]]
    wins = sum(f["pnl"] > 0 for f in wf)
    edge = v["pnl"] > 0 and t["pnl"] > 0 and wf and wins / len(wf) > 0.5 and (t.get("avg_clv") or 0) > 0
    L += ["", "## Verdict", "",
          f"Test: {t['n_trades']} trades, P&L {_f(t['pnl'])} $ on {_f(t['staked'])} $ (ROI {_f(t['roi'], 3)}), average "
          f"CLV {_f(t.get('avg_clv'), 4)}; validation P&L {_f(v['pnl'])} $; walk-forward positive in {wins} of {len(wf)} "
          "months with trades. " + ("Edge survives out of sample by these rules." if edge else
                                    "No demonstrated edge out of sample."), ""]
    text = "\n".join(L)
    open(path, "w").write(text)
    print(L[-2])
    return text
