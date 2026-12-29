"""Build data/soccer/games.jsonl: football-data games matched to Polymarket 3-way events, with Betfair odds and the
Polymarket trades around the decision time and before kickoff. Unmatched games are counted, never guessed."""
from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor

from .. import trades
from ..http import HttpError
from . import fd, pm

log = logging.getLogger(__name__)
REF_LOOKBACK_S = 6 * 3600
FILL_WINDOW_S = 3 * 3600
PREKICK_S = 7 * 3600


def game_record(client, g: dict, e: dict) -> dict:
    snap = fd.snapshot_ts(g["kickoff_ts"])
    windows = [(snap - REF_LOOKBACK_S, snap + FILL_WINDOW_S), (g["kickoff_ts"] - PREKICK_S, g["kickoff_ts"])]
    outs = []
    for o in e["outcomes"]:
        outs.append({**o, "trades": trades.in_windows(trades.fetch_trades(client, o["condition_id"]), windows)})
    return {"slug": e["slug"], "league": g["league"], "home": g["home"], "away": g["away"],
            "pm_title": f"{e['home']} vs. {e['away']}", "kickoff_ts": g["kickoff_ts"],
            "date": dt.datetime.fromtimestamp(g["kickoff_ts"], dt.timezone.utc).date().isoformat(), "snap_ts": snap,
            "created_ts": e["created_ts"], "result_fd": g["result"],
            "winner_idx": [o["won"] for o in e["outcomes"]].index(True),
            **{k: g[k] for k in ("bf_snap", "bf_close", "avg_snap", "avg_close")}, "outcomes": outs}


def run(client, divs=tuple(fd.LEAGUES), seasons=fd.SEASONS, out_dir="data/soccer", results_dir="results",
        workers: int = 4) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "games.jsonl")
    done = set()
    if os.path.exists(path):
        for line in open(path):
            try:
                done.add(json.loads(line)["slug"])
            except (ValueError, KeyError):          # a half-written last line is retried
                pass
    stats = collections.defaultdict(lambda: collections.Counter())
    unmatched = collections.defaultdict(list)
    failed = 0
    with open(path, "a") as f:
        for div in divs:
            league, series = fd.LEAGUES[div]
            games = []
            for s in seasons:
                try:
                    games += fd.fetch(client, div, s)
                except (HttpError, OSError, ValueError) as ex:
                    log.warning("football-data %s %s failed: %s", div, s, ex)
            events = [e for e in (pm.parse_event(r) for r in pm.fetch_events(client, series)) if e]
            pairs = pm.match(games, events)
            st = stats[league]
            st.update(fd_games=len(games), pm_events=len(events), matched=len(pairs))
            got = {id(g) for g, _ in pairs}
            unmatched[league] = [f"{g['home']} v {g['away']} {g['kickoff_ts']}" for g in games if id(g) not in got][:20]
            todo = [(g, e) for g, e in pairs if e["slug"] not in done]

            def one(p):
                try:
                    return game_record(client, *p)
                except (HttpError, OSError, ValueError) as ex:
                    log.warning("%s failed, retried next run: %s", p[1]["slug"], ex)
                    return None

            with ThreadPoolExecutor(workers) as ex:
                for rec in ex.map(one, todo):
                    if rec is None:
                        failed += 1
                        continue
                    f.write(json.dumps(rec) + "\n")
                    f.flush()
            log.info("%s: %d games, %d events, %d matched, %d new", league, len(games), len(events), len(pairs), len(todo))
    rows = [json.loads(l) for l in open(path) if l.strip()]
    for r in rows:
        st = stats[r["league"]]
        st["stored"] += 1
        st["result_mismatch"] += "HDA".index(r["result_fd"]) != r["winner_idx"]
        st["with_bf_snap"] += r["bf_snap"] is not None
    summary = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "by_league": {k: dict(v) for k, v in stats.items()}, "failed_will_retry": failed,
               "unmatched_examples": dict(unmatched)}
    os.makedirs(results_dir, exist_ok=True)
    json.dump(summary, open(os.path.join(results_dir, "soccer_collection.json"), "w"), indent=1)
    return summary
