"""Add v2 inputs to data/events.jsonl: per-model forecasts and the observed max so far at each decision time."""
from __future__ import annotations

import collections
import datetime as dt
import json
import logging
import os
from zoneinfo import ZoneInfo

from . import forecasts, metar
from .collect import LEADS

log = logging.getLogger(__name__)


def obs_so_far(rows, date: dt.date, tz: str) -> dict:
    """Max METAR temperature on the local target date reported strictly before each decision time (only k = 0 can
    have one: the target day has not started at earlier decisions)."""
    z, out = ZoneInfo(tz), {}
    for k in forecasts.DECISION_DAYS:
        t = forecasts.decision_ts(date, k, tz)
        vals = [v for ts, raw in rows if ts.timestamp() < t and ts.astimezone(z).date() == date
                and (v := metar.metar_temp_c(raw)) is not None]
        out[str(k)] = max(vals) if vals else None
    return out


def run(client, path: str = "data/events.jsonl") -> dict:
    events = [json.loads(l) for l in open(path) if l.strip()]
    by_station = collections.defaultdict(list)
    for e in events:
        if e.get("skip") is None:
            by_station[e["station"]].append(e)
    for st, evs in by_station.items():
        dates = [dt.date.fromisoformat(e["date"]) for e in evs]
        a, b = min(dates), max(dates)
        m = evs[0]["meta"]
        rows = metar.fetch_metars_range(client, st, a - dt.timedelta(days=1), b + dt.timedelta(days=1))
        fc = {(mod, l): forecasts.forecast_max_series(client, m["lat"], m["lon"], m["tz"], a, b, l, model=mod)
              for mod in forecasts.MODELS for l in LEADS}
        for e, d in zip(evs, dates):
            e["fc_models"] = {mod: {str(l): fc[(mod, l)].get(d) for l in LEADS} for mod in forecasts.MODELS}
            e["obs_so_far"] = obs_so_far(rows, d, e["meta"]["tz"])
        log.info("%s enriched (%d events)", st, len(evs))
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        for e in events:
            f.write(json.dumps(e) + "\n")
    os.replace(tmp, path)
    n = sum(len(v) for v in by_station.values())
    have = collections.Counter(mod for v in by_station.values() for e in v for mod, x in e["fc_models"].items()
                               if x["2"] is not None)
    return {"events": n, "with_lead2_forecast_by_model": dict(have),
            "with_obs_so_far_k0": sum(e["obs_so_far"]["0"] is not None for v in by_station.values() for e in v)}
