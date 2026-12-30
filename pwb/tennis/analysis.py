"""Tennis: Elo from earlier Polymarket results vs the Polymarket price an hour before the scheduled start.
Causal: a result enters the ratings only after its market's last trade (resolution) and before the decision time.
Fills: taker trades between the decision and 5 minutes before the scheduled start, at a limit fixed at decision."""
from __future__ import annotations

import bisect
import datetime as dt
import json

from ..backtest import metrics
from ..crypto.model import fill
from ..trades import fee_usd, limit_price
from .elo import Ratings

LEAD_S = 3600
REF_MAX_AGE_S = 12 * 3600
MIN_MATCHES = 10
MARGINS = (0.03, 0.05, 0.08, 0.12, 0.16)
ELO_PARAMS = {"nba": {"k_fixed": 20, "home": 100}, "cbb": {"k_fixed": 30, "home": 100},
              "nhl": {"k_fixed": 8, "home": 50}}  # standard Elo; second-named team is home (NBA wins 54%, CBB 69%)


# Polymarket switched NHL names from "Capitals" to "Washington Capitals" on 2026-12-20; key both by nickname
NHL_NICKNAMES = ("maple leafs", "red wings", "blue jackets", "golden knights", "ducks", "bruins", "sabres", "flames",
                 "hurricanes", "blackhawks", "avalanche", "stars", "oilers", "panthers", "kings", "wild", "canadiens",
                 "predators", "devils", "islanders", "rangers", "senators", "flyers", "penguins", "sharks", "kraken",
                 "blues", "lightning", "canucks", "capitals", "jets", "mammoth", "utah hockey club", "coyotes")


def _key(tour, name):
    n = name.strip().lower()
    if tour == "nhl":
        n = next((k for k in NHL_NICKNAMES if n == k or n.endswith(" " + k)), n)
    return f"{tour}:{n}"


def predictions(ms, lead_s: int = LEAD_S, min_matches: int = MIN_MATCHES):
    """One row per match that has both players rated and a fresh pre-match price at t = start - lead_s."""
    known = sorted(ms, key=lambda m: (m["trades"][-1][0] + 60) if m["trades"] else m["start_ts"] + 12 * 3600)
    known_ts = [(m["trades"][-1][0] + 60) if m["trades"] else m["start_ts"] + 12 * 3600 for m in known]
    pools = {}
    k, out = 0, []
    R = lambda tour: pools.setdefault(tour, Ratings(**ELO_PARAMS.get(tour, {})))
    for m in sorted(ms, key=lambda m: m["start_ts"]):
        t = m["start_ts"] - lead_s
        while k < len(known) and known_ts[k] <= t:
            x = known[k]
            R(x["tour"]).update(_key(x["tour"], x["p1"]), _key(x["tour"], x["p2"]), x["p1_won"])
            k += 1
        a, b = _key(m["tour"], m["p1"]), _key(m["tour"], m["p2"])
        r = R(m["tour"])
        if r.n[a] < min_matches or r.n[b] < min_matches:
            continue
        tss = [x[0] for x in m["trades"]]
        i = bisect.bisect_left(tss, t) - 1
        if i < 0 or t - tss[i] > REF_MAX_AGE_S:
            continue
        out.append({"slug": m["slug"], "tour": m["tour"], "t": t, "start_ts": m["start_ts"],
                    "date": dt.datetime.fromtimestamp(m["start_ts"], dt.timezone.utc).date().isoformat(),
                    "elo": r.prob(a, b), "ref": m["trades"][i][2], "p1_won": m["p1_won"],
                    "fee_rate": m.get("fee_rate", 0.0), "volume": m.get("volume", 0.0), "trades": m["trades"]})
    return out


def run(rows, margin: float, stake_usd: float = 10.0, start=None, end=None) -> dict:
    out, no_fill = [], 0
    for x in rows:
        d = dt.date.fromisoformat(x["date"])
        if (start and d < start) or (end and d >= end):
            continue
        for side, fair, mkt, fside in (("P1", x["elo"], x["ref"], "UP"), ("P2", 1 - x["elo"], 1 - x["ref"], "DOWN")):
            if fair - mkt < margin:
                continue
            window = x["start_ts"] - 300 - x["t"]
            fl = fill(x["trades"], fside, x["t"], 0, window, limit_price(fair, margin, x["fee_rate"]), stake_usd)
            if fl is None:
                no_fill += 1
                continue
            sh, avg = fl
            won = x["p1_won"] == (side == "P1")
            fee = fee_usd(sh, avg, x["fee_rate"])
            out.append({"slug": x["slug"], "city": x["tour"], "date": x["date"], "k": "1h", "side": side,
                        "p_model": round(fair, 4), "ref": mkt, "price": avg, "shares": sh, "cost": sh * avg,
                        "fee": fee, "won": won, "pnl": (sh if won else 0.0) - sh * avg - fee})
    mt = metrics(out, no_fill)
    mt.pop("by_k", None)
    return {"margin": margin, "trades": out, "metrics": mt}


def brier(rows):
    n = len(rows)
    return {"n": n, "elo": sum((x["elo"] - x["p1_won"]) ** 2 for x in rows) / n,
            "polymarket": sum((x["ref"] - x["p1_won"]) ** 2 for x in rows) / n} if n else None


def main(path="data/tennis/matches.jsonl", results="results", md="TENNIS.md", name="tennis",
         title="Polymarket tennis vs Elo") -> dict:
    ms = [json.loads(l) for l in open(path) if l.strip()]
    rows = predictions(ms)
    res = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "matches": len(ms),
           "tours": {}}
    for tour in sorted({m["tour"] for m in ms}):
        tr = [x for x in rows if x["tour"] == tour]
        if len(tr) < 100:
            continue
        dates = sorted({x["date"] for x in tr})
        a, b = dt.date.fromisoformat(dates[len(dates) // 2]), dt.date.fromisoformat(dates[len(dates) * 3 // 4])
        train = {mg: run(tr, mg, end=a)["metrics"] for mg in MARGINS}
        best = max(MARGINS, key=lambda mg: train[mg]["pnl"])
        res["tours"][tour] = {
            "matches": sum(m["tour"] == tour for m in ms), "predicted": len(tr),
            "windows": {"train": [dates[0], str(a)], "validation": [str(a), str(b)], "test": [str(b), dates[-1]]},
            "brier_all": brier(tr), "brier_test": brier([x for x in tr if dt.date.fromisoformat(x["date"]) >= b]),
            "train_by_margin": train, "chosen_margin": best,
            "validation": run(tr, best, start=a, end=b)["metrics"], "test": run(tr, best, start=b)["metrics"]}
    json.dump(res, open(f"{results}/{name}.json", "w"), indent=1)
    write_md(res, md, title)
    return res


def write_md(res, md, title="Polymarket tennis vs Elo"):
    f = lambda x, n=3: "–" if x is None else f"{x:.{n}f}"
    row = lambda k, m: (f"| {k} | {m['n_trades']} | {f(m['staked'], 2)} | {f(m['fees'], 2)} | {f(m['pnl'], 2)} | "
                        f"{f(m['roi'])} | {f(m['win_rate'])} | {m.get('no_fill', '–')} |")
    hdr = ["| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |", "|---|---|---|---|---|---|---|---|"]
    L = [f"# Research: {title}", "",
         f"Generated {res['generated']}. {res['matches']} resolved match-winner markets. Elo (K = 250/(n+5)^0.4, "
         "separate pools per tour or game, players or teams identified by the names Polymarket uses) from results known before each "
         f"decision; decision {LEAD_S // 3600} h before the scheduled start; both players need ≥ {MIN_MATCHES} "
         "earlier matches. Fills: taker trades until 5 min before the scheduled start, limit fixed at decision. "
         "Real data only.", ""]
    verdicts = []
    for tour, r in res["tours"].items():
        b, bt = r["brier_all"], r["brier_test"]
        L += [f"## {tour.upper()} ({r['matches']} markets, {r['predicted']} with a prediction)", "",
              f"Windows: `{json.dumps(r['windows'])}`.", "",
              f"Brier (lower is better), all: Elo {f(b['elo'], 4)} vs Polymarket {f(b['polymarket'], 4)} "
              f"(n {b['n']}); test: Elo {f(bt['elo'], 4)} vs Polymarket {f(bt['polymarket'], 4)} (n {bt['n']}).", "",
              "Train by margin:", ""] + hdr
        L += [row(f"margin {k}", v) for k, v in r["train_by_margin"].items()]
        L += ["", f"Chosen margin {r['chosen_margin']}:", ""] + hdr + [row("validation", r["validation"]),
                                                                       row("test", r["test"]), ""]
        v, t = r["validation"], r["test"]
        ok = v["pnl"] > 0 and t["pnl"] > 0
        verdicts.append(f"**{tour.upper()}**: Brier Elo {f(b['elo'], 4)} vs Polymarket {f(b['polymarket'], 4)}; "
                        f"validation P&L {f(v['pnl'], 2)} $ ({v['n_trades']} trades), test {f(t['pnl'], 2)} $ "
                        f"({t['n_trades']} trades, ROI {f(t['roi'])}). " +
                        ("Positive out of sample." if ok else "No demonstrated edge out of sample."))
    L += ["## Verdict", ""] + verdicts + [""]
    open(md, "w").write("\n".join(L))
    print("\n".join(verdicts))
