"""football-data.co.uk match CSVs: results and Betfair Exchange odds (pre-match snapshot and closing)."""
from __future__ import annotations

import csv
import datetime as dt
import io
from zoneinfo import ZoneInfo

LONDON = ZoneInfo("Europe/London")
URL = "https://www.football-data.co.uk/mmz4281/{season}/{div}.csv"
# football-data division -> (Polymarket sport code, Polymarket series id)
LEAGUES = {"E0": ("epl", "10188"), "SP1": ("lal", "10193"), "D1": ("bun", "10194"), "I1": ("sea", "10203"),
           "F1": ("fl1", "10195")}
MINOR = {"E1": ("elc", "10355"), "E2": ("el1", "11435"), "E3": ("el2", "11436"), "SC0": ("scop", "10674"),
         "D2": ("bl2", "10670"), "I2": ("itsb", "10676"), "SP2": ("es2", "10672"), "F2": ("fr2", "10675"),
         "N1": ("ere", "10286"), "B1": ("bel1", "12351"), "P1": ("por", "10330"), "T1": ("tur", "10292"),
         "G1": ("gre1", "12356")}
MAJOR = tuple(LEAGUES)
LEAGUES = {**LEAGUES, **MINOR}
SEASONS = ("2526", "2627")
SNAPSHOT_HOUR = 18   # football-data collects pre-match odds on "Friday/Tuesday afternoons"; we assume known by 18:00 UK


def _f(x):
    try:
        return float(x) if x not in (None, "") else None
    except ValueError:
        return None


def _odds(r, cols):
    o = [_f(r.get(c)) for c in cols]
    return o if all(v is not None and v > 1 for v in o) else None


def parse_csv(text: str, league: str) -> list[dict]:
    out = []
    for r in csv.DictReader(io.StringIO(text.lstrip("\ufeff"))):
        if not r.get("Date") or not r.get("HomeTeam") or r.get("FTR") not in ("H", "D", "A"):
            continue
        d = dt.datetime.strptime(r["Date"], "%d/%m/%Y" if len(r["Date"]) == 10 else "%d/%m/%y")
        hh, mm = (r.get("Time") or "15:00").split(":")
        kick = d.replace(hour=int(hh), minute=int(mm), tzinfo=LONDON)
        out.append({"league": league, "home": r["HomeTeam"], "away": r["AwayTeam"], "result": r["FTR"],
                    "kickoff_ts": int(kick.timestamp()), "bf_snap": _odds(r, ("BFEH", "BFED", "BFEA")),
                    "bf_close": _odds(r, ("BFECH", "BFECD", "BFECA")), "avg_close": _odds(r, ("AvgCH", "AvgCD", "AvgCA")),
                    "avg_snap": _odds(r, ("AvgH", "AvgD", "AvgA"))})
    return out


def novig(odds) -> list[float] | None:
    """Implied probabilities with the overround removed proportionally."""
    if not odds or any(o is None for o in odds):
        return None
    inv = [1 / o for o in odds]
    return [x / sum(inv) for x in inv]


def snapshot_ts(kickoff_ts: int) -> int:
    """When the pre-match snapshot is assumed known: 18:00 UK on the Friday (Fri-Mon games) or Tuesday (Tue-Thu)."""
    k = dt.datetime.fromtimestamp(kickoff_ts, LONDON)
    back = (k.weekday() - 4) % 7 if k.weekday() in (4, 5, 6, 0) else k.weekday() - 1
    day = (k - dt.timedelta(days=back)).date()
    return int(dt.datetime(day.year, day.month, day.day, SNAPSHOT_HOUR, tzinfo=LONDON).timestamp())


def fetch(client, div: str, season: str) -> list[dict]:
    return parse_csv(client.get_text(URL.format(season=season, div=div)), LEAGUES[div][0])
