"""Polymarket daily-temperature events (Gamma API): fetch closed events and parse them into brackets with exact
temperature intervals in °C."""
from __future__ import annotations

import datetime as dt
import json
import logging
import math
import re
from dataclasses import dataclass
from typing import Iterator

GAMMA = "https://gamma-api.polymarket.com/events/keyset"   # /events caps offset; keyset pages by cursor
log = logging.getLogger(__name__)
MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                       "september", "october", "november", "december"), 1)}


@dataclass
class Bracket:
    label: str
    lo_c: float
    hi_c: float
    condition_id: str
    yes_token: str
    no_token: str
    won: bool | None
    fee_rate: float


@dataclass
class Event:
    slug: str
    city: str
    date: dt.date
    station: str | None
    unit: str
    rule: str
    created_ts: int
    end_ts: int
    brackets: list[Bracket]


def _c(v: float, unit: str) -> float:
    return (v - 32) * 5 / 9 if unit == "F" else v


def parse_bracket(label: str) -> tuple[float, float, str]:
    """Half-open [lo, hi) interval, in °C, of the unrounded true value that rounds into this bracket."""
    s = re.sub(r"(\d)\s*-\s*(\d)", r"\1 to \2", label.replace("−", "-").strip())   # "28-29°F" is a range
    unit = "F" if "°F" in s else "C"
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s)]
    if "below" in s:
        return -math.inf, _c(nums[0] + 0.5, unit), unit
    if "higher" in s or "above" in s:
        return _c(nums[0] - 0.5, unit), math.inf, unit
    lo, hi = (nums[0], nums[1]) if len(nums) == 2 else (nums[0], nums[0])
    return _c(lo - 0.5, unit), _c(hi + 0.5, unit), unit


def _ts(s: str | None) -> int:
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()) if s else 0


def parse_event(raw: dict) -> Event | None:
    slug = raw.get("slug") or ""
    m = re.match(r"highest-temperature-in-(.+)-on-([a-z]+)-(\d{1,2})(?:-(\d{4}))?$", slug)
    if not m or not raw.get("markets") or not all(mk.get("clobTokenIds") and mk.get("groupItemTitle")
                                                  for mk in raw["markets"]):
        log.debug("skip %s: not a daily-temperature event", slug)
        return None
    city, mon, day, year = m.groups()
    year = int(year) if year else dt.datetime.fromisoformat(raw["endDate"].replace("Z", "+00:00")).year
    desc = raw.get("description") or ""
    src = raw.get("resolutionSource") or ""
    st = (re.search(r"\(([A-Z]{4})\)", desc) or re.search(r"/([A-Z]{4})(?=[/?]|$)", src)
          or re.search(r"[?&]site=([A-Za-z]{4})\b", src))          # NOAA timeseries era: ?site=eglc
    brackets, unit = [], "C"
    for mk in raw["markets"]:
        lo, hi, unit = parse_bracket(mk["groupItemTitle"])
        toks = json.loads(mk["clobTokenIds"])
        prices = json.loads(mk.get("outcomePrices") or "[]")
        won = (prices[0] == "1") if mk.get("closed") and prices in (["1", "0"], ["0", "1"]) else None
        rate = (mk.get("feeSchedule") or {}).get("rate", 0.01)
        brackets.append(Bracket(mk["groupItemTitle"], lo, hi, mk["conditionId"], toks[0], toks[1], won, rate))
    brackets.sort(key=lambda b: b.lo_c)
    return Event(slug, city, dt.date(year, MONTHS[mon], int(day)), st.group(1).upper() if st else None, unit,
                 "metar" if "METAR" in desc else "noaa" if "weather.gov" in src else "wunderground",
                 min(_ts(mk.get("startDate")) for mk in raw["markets"]), _ts(raw.get("endDate")), brackets)


def fetch_closed_events(client, tag_id: int = 103040, page: int = 100) -> Iterator[dict]:
    params = {"tag_id": tag_id, "closed": "true", "limit": page}
    while True:
        d = client.get_json(GAMMA, params)
        yield from d.get("events") or []
        if not d.get("events") or not d.get("next_cursor"):
            return
        params = {"tag_id": tag_id, "closed": "true", "limit": page, "after_cursor": d["next_cursor"]}
