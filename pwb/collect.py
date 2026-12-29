"""Build data/events.jsonl: every closed daily-temperature event for the chosen cities, with traded prices,
station observations and archived forecasts. Nothing missing is filled in: such events carry a skip reason."""
from __future__ import annotations

import collections
import dataclasses
import datetime as dt
import json
import logging
import os
from concurrent.futures import ThreadPoolExecutor

from . import forecasts, markets, metar, trades
from .http import HttpError

log = logging.getLogger(__name__)
LEADS = (1, 2, 3)
REF_LOOKBACK_S = 6 * 3600
FILL_WINDOW_S = 3600


@dataclasses.dataclass
class StationData:
    meta: dict                                  # lat, lon, tz
    rows: list                                  # [(utc datetime, raw METAR)]
    fc: dict                                    # lead -> {date: max °C or None}


def collect_event(client, raw: dict, sd: StationData | None) -> dict:
    e = markets.parse_event(raw)
    if e is None:
        return {"slug": raw.get("slug"), "skip": "not_daily_temperature"}
    out = dataclasses.asdict(e)
    out["date"] = e.date.isoformat()
    out["skip"] = None
    if e.station is None:
        return {**out, "skip": "no_station"}
    if sd is None:
        return {**out, "skip": "no_meta"}
    out["meta"] = sd.meta
    out["obs_max_c"] = metar.daily_max_c(sd.rows, e.date, sd.meta["tz"])
    out["forecasts"] = {str(l): sd.fc.get(l, {}).get(e.date) for l in LEADS}
    won = [i for i, b in enumerate(e.brackets) if b.won]
    out["winner_idx"] = won[0] if len(won) == 1 else None
    out["resolved_idx_recomputed"] = (metar.resolve_bracket(out["obs_max_c"], e.brackets, e.unit)
                                      if out["obs_max_c"] is not None else None)
    # shortcut: only trades within [t - 6h, t + 1h) of each decision time are stored (all trades would be ~1 MB per
    # event); a different decision schedule needs a re-collect. A reference price older than 6 h counts as missing.
    win = [(t - REF_LOOKBACK_S, t + FILL_WINDOW_S) for t in
           (forecasts.decision_ts(e.date, k, sd.meta["tz"]) for k in forecasts.DECISION_DAYS)]
    for b in out["brackets"]:
        b["trades"] = trades.in_windows(trades.fetch_trades(client, b["condition_id"]), win)
    if out["winner_idx"] is None:
        out["skip"] = "unresolved"
    elif out["obs_max_c"] is None:
        out["skip"] = "no_obs"
    elif not any(b["trades"] for b in out["brackets"]):
        out["skip"] = "no_trades"
    return out


def _safe(client, raw, sd):
    try:
        return collect_event(client, raw, sd)
    except (HttpError, OSError, ValueError) as ex:
        log.warning("event %s failed, will retry next run: %s", raw.get("slug"), ex)
        return None


def station_data(client, station: str, start: dt.date, end: dt.date) -> StationData | None:
    meta = metar.station_meta(client, station)
    rows = metar.fetch_metars_range(client, station, start - dt.timedelta(days=1), end + dt.timedelta(days=1))
    fc = {l: forecasts.forecast_max_series(client, meta["lat"], meta["lon"], meta["tz"], start, end, l) for l in LEADS}
    return StationData(meta, rows, fc)


def run(client, cities=None, top_cities: int = 8, since: dt.date | None = None, out_dir: str = "data",
        results_dir: str = "results", workers: int = 8) -> dict:
    raws = [r for r in markets.fetch_closed_events(client) if markets.parse_event(r)]
    parsed = [(r, markets.parse_event(r)) for r in raws]
    if since:
        parsed = [(r, e) for r, e in parsed if e.date >= since]
    if not cities:
        vol = collections.Counter()
        for r, e in parsed:
            vol[e.city] += float(r.get("volume") or 0)
        cities = [c for c, _ in vol.most_common(top_cities)]
    parsed = [(r, e) for r, e in parsed if e.city in cities]
    by_station = collections.defaultdict(list)
    for r, e in parsed:
        by_station[e.station].append((r, e))
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "events.jsonl")
    done, failed = set(), 0
    if os.path.exists(path):
        with open(path) as f:
            done = {json.loads(l)["slug"] for l in f if l.strip()}
    with open(path, "a") as f, ThreadPoolExecutor(workers) as pool:
        for st, items in by_station.items():
            items = [(r, e) for r, e in items if e.slug not in done]
            if not items:
                continue
            dates = [e.date for _, e in items]
            try:
                sd = station_data(client, st, min(dates), max(dates)) if st else None
            except (HttpError, OSError, ValueError, KeyError, IndexError) as ex:   # retried next run
                log.warning("station %s failed, %d events will retry next run: %s", st, len(items), ex)
                failed += len(items)
                continue
            for rec in pool.map(lambda re_: _safe(client, re_[0], sd), items):
                if rec is None:                      # not written, so the next run retries it
                    failed += 1
                    continue
                f.write(json.dumps(rec) + "\n")
                f.flush()
            log.info("%s done (%d new events)", st, len(items))
    reasons, check = collections.Counter(), collections.defaultdict(lambda: collections.Counter())
    per_city = collections.Counter()
    with open(path) as f:
        for l in f:
            rec = json.loads(l)
            if rec.get("city") not in cities:
                continue
            reasons[rec["skip"] or "ok"] += 1
            if rec["skip"] is None:
                per_city[rec["city"]] += 1
                for l_ in LEADS:
                    if rec["forecasts"][str(l_)] is None:
                        reasons[f"no_forecast_lead_{l_}"] += 1
                check[rec["rule"]]["match" if rec["resolved_idx_recomputed"] == rec["winner_idx"] else "mismatch"] += 1
    summary = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "cities": cities,
               "events_ok_by_city": dict(per_city), "counts": dict(reasons), "failed_will_retry": failed,
               "resolution_check": {k: {**v, "mismatch_rate": round(v["mismatch"] / max(1, sum(v.values())), 4)}
                                    for k, v in check.items()}}
    os.makedirs(results_dir, exist_ok=True)
    with open(os.path.join(results_dir, "collection_summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    return summary
