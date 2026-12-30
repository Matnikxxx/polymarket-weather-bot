"""Forward paper tests of Elo signals: Honor of Kings (ESPORTS.md) and NHL (NHL.md). No orders are ever placed: each run rebuilds
Elo from all resolved HOK matches, and for matches scheduled to start 30-90 minutes from now compares Elo with the
last traded price; when Elo exceeds it by the margin it records a paper buy at the live asks up to the same limit
price the backtest used. Positions settle from Polymarket's resolution. Ledger is append-only. Rules: HOK_PAPER_RULES.md."""
from __future__ import annotations

import datetime as dt
import json
import os

from .http import HttpError
from .longshot import _ts, bootstrap_roi
from .paper import BOOK, MARKET, append, load
from .tennis.collect import events, parse_event
from .tennis.analysis import _key
from .tennis.elo import Ratings
from .trades import fee_usd, fetch_trades, limit_price

LEDGER = "paper/hok_ledger.jsonl"
# pre-registered 2026-12-30 (HOK) and 2026-12-30 (NHL); change only with a new rule version, never retroactively
RULE_VERSION = 1
MARGIN = 0.03                     # HOK: chosen on the backtest's training window
STAKE = 10.0
LEAGUES = {
    "hok": {"series": "10434", "margin": 0.03, "elo": {}, "ledger": LEDGER, "md": "HOK_PAPER.md",
            "title": "Honor of Kings Elo", "rules": "HOK_PAPER_RULES.md", "min_settled": 50},
    "nhl": {"series": "10346", "margin": 0.12, "elo": {"k_fixed": 8, "home": 50}, "ledger": "paper/nhl_ledger.jsonl",
            "md": "NHL_PAPER.md", "title": "NHL Elo", "rules": "NHL_PAPER_RULES.md", "min_settled": 40},
}
MIN_MATCHES = 10
WINDOW_S = (30 * 60, 90 * 60)     # scheduled start this far ahead; hourly runs see each match once


def key(name: str, league: str = "hok") -> str:
    return _key(league, name)


def new_ratings(league: str = "hok") -> Ratings:
    return Ratings(**LEAGUES[league]["elo"])


def ratings(closed_events, league: str = "hok") -> Ratings:
    r = new_ratings(league)
    for m in sorted(filter(None, (parse_event(e, league) for e in closed_events)), key=lambda m: m["start_ts"]):
        r.update(key(m["p1"], league), key(m["p2"], league), m["p1_won"])
    return r


def fill(book: dict, usd: float, max_price: float):
    asks = sorted((float(a["price"]), float(a["size"])) for a in book.get("asks") or [])
    shares = spent = 0.0
    for p, s in asks:
        if p > max_price + 1e-9 or spent >= usd - 1e-9:
            break
        q = min(s, (usd - spent) / p)
        shares, spent = shares + q, spent + q * p
    return (shares, spent) if shares > 0 else None


def open_positions(open_events, r: Ratings, get_book, last_price, ledger, now: int, league: str = "hok") -> list[dict]:
    margin = LEAGUES[league]["margin"]
    have = {x["key"] for x in ledger if x["type"] == "open"}
    out = []
    for e in open_events:
        ml = [m for m in e.get("markets") or [] if m.get("sportsMarketType") == "moneyline"]
        if len(ml) != 1 or e["slug"] in have:
            continue
        m = ml[0]
        try:
            teams, toks = json.loads(m["outcomes"]), json.loads(m["clobTokenIds"])
        except (KeyError, TypeError, ValueError):
            continue
        start = _ts(m.get("gameStartTime"))
        if not start or not WINDOW_S[0] <= start - now <= WINDOW_S[1] or not m.get("acceptingOrders") or m.get("closed"):
            continue
        a, b = key(teams[0], league), key(teams[1], league)
        if r.n[a] < MIN_MATCHES or r.n[b] < MIN_MATCHES:
            continue
        try:
            ref = last_price(m["conditionId"])
        except (HttpError, OSError, ValueError):
            continue
        if ref is None:
            continue
        rate = float((m.get("feeSchedule") or {}).get("rate", 0.0)) if m.get("feesEnabled") else 0.0
        p = r.prob(a, b)
        for side, fair, mkt in ((0, p, ref), (1, 1 - p, 1 - ref)):
            if fair - mkt < margin:
                continue
            lim = limit_price(fair, margin, rate)
            try:
                f = fill(get_book(toks[side]), STAKE, lim)
            except (HttpError, OSError, ValueError):
                f = None
            row = {"type": "open" if f else "no_fill", "rule": RULE_VERSION, "league": league, "key": e["slug"], "ts": now,
                   "market_id": m["id"], "event_id": e.get("id"), "start_ts": start, "teams": teams, "side": side,
                   "team": teams[side], "elo": round(p, 4), "ref": ref, "limit": round(lim, 4)}
            if f:
                sh, spent = f
                row.update(shares=sh, stake=spent, price=spent / sh, fee=fee_usd(sh, spent / sh, rate))
            out.append(row)
            have.add(e["slug"])
            break
    return out


def settle(ledger, get_market, now: int) -> list[dict]:
    done = {x["key"] for x in ledger if x["type"] == "settle"}
    out = []
    for p in ledger:
        if p["type"] != "open" or p["key"] in done:
            continue
        try:
            m = get_market(p["market_id"])
            prices = [float(x) for x in json.loads(m.get("outcomePrices") or "[]")]
        except (HttpError, OSError, ValueError, TypeError):
            continue
        if not m.get("closed") or sorted(prices) != [0.0, 1.0]:
            continue
        won = prices[p["side"]] == 1.0
        out.append({"type": "settle", "key": p["key"], "ts": now, "won": won,
                    "pnl": (p["shares"] if won else 0.0) - p["stake"] - p["fee"]})
    return out


def summary(ledger) -> dict:
    opens = {x["key"]: x for x in ledger if x["type"] == "open"}
    done = [{**opens[x["key"]], **x, "cost": opens[x["key"]]["stake"]} for x in ledger
            if x["type"] == "settle" and x["key"] in opens]
    st, pnl = sum(t["cost"] for t in done), sum(t["pnl"] for t in done)
    return {"open": len(opens) - len(done), "settled": len(done), "wins": sum(t["won"] for t in done),
            "no_fill": sum(x["type"] == "no_fill" for x in ledger), "staked": st, "pnl": pnl,
            "roi": pnl / st if st else None, "roi_ci90": bootstrap_roi(done)}


def run(client, league: str = "hok") -> dict:
    cfg = LEAGUES[league]
    path, md = cfg["ledger"], cfg["md"]
    now = int(dt.datetime.now(dt.timezone.utc).timestamp())
    ledger = load(path)
    s = settle(ledger, lambda mid: client.get_json(MARKET.format(mid), cache=False), now)
    append(path, s)
    ledger += s
    sid = cfg["series"]
    r = ratings(events(client, sid, closed=True, cache=False), league)
    opn = list(events(client, sid, closed=False, cache=False))

    def last_price(cid):
        tr = fetch_trades(client, cid)
        if not tr:
            return None
        t = max(tr, key=lambda x: x["ts"])
        return t["price"] if t["token"] == json_tokens[cid] else round(1 - t["price"], 6)

    json_tokens = {}
    for e in opn:
        for m in e.get("markets") or []:
            if m.get("sportsMarketType") == "moneyline":
                try:
                    json_tokens[m["conditionId"]] = json.loads(m["clobTokenIds"])[0]
                except (KeyError, TypeError, ValueError):
                    pass
    o = open_positions(opn, r, lambda tok: client.get_json(BOOK, {"token_id": tok}, cache=False), last_price, ledger, now,
                       league)
    append(path, o)
    res = {"settled_now": len(s), "opened_now": sum(x["type"] == "open" for x in o), **summary(ledger + o)}
    write_md(res, md, cfg)
    return res


def write_md(res: dict, path: str, cfg: dict = LEAGUES["hok"]) -> None:
    f = lambda x, n=3: "–" if x is None else f"{x:.{n}f}"
    L = [f"# Paper forward test: {cfg['title']} (rule v{RULE_VERSION})", "",
         f"Updated {dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes')}. Rules: {cfg['rules']}. "
         "No real orders; fills are the live asks at the time of each run.", "",
         f"Open: {res['open']}. Settled: {res['settled']} (won {res['wins']}). Signals with no fill at the limit: "
         f"{res['no_fill']}. Staked on settled: ${f(res['staked'], 2)}. P&L: ${f(res['pnl'], 2)}. ROI: {f(res['roi'])}. "
         f"90% interval: {res['roi_ci90'] or 'needs 10+ settled'}.", "",
         f"Verdict is due after 3 months and {cfg['min_settled']} settled positions (see {cfg['rules']}).", ""]
    open(path, "w").write("\n".join(L))
