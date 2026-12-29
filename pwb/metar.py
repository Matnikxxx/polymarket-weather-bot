"""Station observations: parse routine METARs, compute the local-day maximum the way Polymarket's METAR rule does,
and map it to a bracket."""
from __future__ import annotations

import csv
import datetime as dt
import io
import math
import re
from zoneinfo import ZoneInfo

IEM_ASOS = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
IEM_STATION = "https://mesonet.agron.iastate.edu/api/1/station/{}.json"
T_GROUP = re.compile(r"\bT([01])(\d{3})([01])(\d{3})\b")
BODY = re.compile(r"\s(M?\d{2})/(M?\d{2})?\s")


def metar_temp_c(raw: str) -> float | None:
    t = T_GROUP.search(raw)
    if t:
        return (-1 if t.group(1) == "1" else 1) * int(t.group(2)) / 10
    body = raw.split(" RMK")[0] + " "
    b = BODY.search(body)
    if b:
        v = b.group(1)
        return -float(v[1:]) if v.startswith("M") else float(v)
    return None


def daily_max_c(rows: list[tuple[dt.datetime, str]], date: dt.date, tz: str) -> float | None:
    z = ZoneInfo(tz)
    vals = [v for ts, raw in rows if ts.astimezone(z).date() == date and (v := metar_temp_c(raw)) is not None]
    return max(vals) if vals else None


def rounded_value(max_c: float, unit: str) -> int:
    x = max_c * 9 / 5 + 32 if unit == "F" else max_c
    return math.floor(round(x, 6) + 0.5)        # round half up; round(…, 6) removes float noise like 64.94000001


def resolve_bracket(max_c: float, brackets, unit: str) -> int:
    v = rounded_value(max_c, unit)
    vc = (v - 32) * 5 / 9 if unit == "F" else v     # the whole-degree value, back in °C, sits inside one interval
    for i, b in enumerate(brackets):
        if b.lo_c <= vc < b.hi_c:
            return i
    raise ValueError(f"no bracket contains {v}{unit}")


def fetch_routine_metars(client, station: str, date: dt.date, tz: str) -> list[tuple[dt.datetime, str]]:
    return fetch_metars_range(client, station, date - dt.timedelta(days=1), date + dt.timedelta(days=1))


def fetch_metars_range(client, station: str, a: dt.date, b: dt.date) -> list[tuple[dt.datetime, str]]:
    """All METARs with UTC dates a..b inclusive."""
    b = b + dt.timedelta(days=1)                 # IEM's end day is exclusive
    params = {"station": station, "data": "metar", "year1": a.year, "month1": a.month, "day1": a.day,
              "year2": b.year, "month2": b.month, "day2": b.day, "tz": "Etc/UTC", "format": "onlycomma"}
    # shortcut: IEM's report_type=3 drops off-hour routine METARs (e.g. Paris :30), so all reports are used and
    # true SPECIs cannot be excluded; the resolution check in collect measures the resulting mismatch rate.
    text = client.get_text(IEM_ASOS, params)
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        if r.get("metar") and r.get("valid") and "MADISHF" not in r["metar"]:   # 5-min MADIS obs are not METARs
            ts = dt.datetime.strptime(r["valid"], "%Y-%m-%d %H:%M").replace(tzinfo=dt.timezone.utc)
            out.append((ts, r["metar"]))
    return out


def station_meta(client, station: str) -> dict:
    d = client.get_json(IEM_STATION.format(station))["data"][0]
    return {"lat": d["latitude"], "lon": d["longitude"], "tz": d["tzname"]}
