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
    for b in out["brackets"]:
        b["trades"] = trades.fetch_trades(client, b["condition_id"])
    if out["winner_idx"] is None:
        out["skip"] = "unresolved"
    elif out["obs_max_c"] is None:
        out["skip"] = "no_obs"
    elif not any(b["trades"] for b in out["brackets"]):
        out["skip"] = "no_trades"
    return out


def station_data(client, station: str, start: dt.date, end: dt.date) -> StationData | None:
    try:
        meta = metar.station_meta(client, station)
    except (HttpError, KeyError, IndexError):
        return None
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
    reasons, check = collections.Counter(), collections.defaultdict(lambda: collections.Counter())
    per_city = collections.Counter()
    tmp = os.path.join(out_dir, "events.jsonl.tmp")
    with open(tmp, "w") as f, ThreadPoolExecutor(workers) as pool:
        for st, items in by_station.items():
            dates = [e.date for _, e in items]
            sd = station_data(client, st, min(dates), max(dates)) if st else None
            for rec in pool.map(lambda re_: collect_event(client, re_[0], sd), items):
                reasons[rec["skip"] or "ok"] += 1
                if rec["skip"] is None:
                    per_city[rec["city"]] += 1
                    for l in LEADS:
                        if rec["forecasts"][str(l)] is None:
                            reasons[f"no_forecast_lead_{l}"] += 1
                    check[rec["rule"]]["match" if rec["resolved_idx_recomputed"] == rec["winner_idx"] else "mismatch"] += 1
                f.write(json.dumps(rec) + "\n")
            log.info("%s done (%d events)", st, len(items))
    os.replace(tmp, os.path.join(out_dir, "events.jsonl"))
    summary = {"generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "cities": cities,
               "events_ok_by_city": dict(per_city), "counts": dict(reasons),
               "resolution_check": {k: {**v, "mismatch_rate": round(v["mismatch"] / max(1, sum(v.values())), 4)}
                                    for k, v in check.items()}}
    os.makedirs(results_dir, exist_ok=True)
    with open(os.path.join(results_dir, "collection_summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    return summary
