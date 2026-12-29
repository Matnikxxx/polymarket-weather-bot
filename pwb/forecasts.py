"""Archived model forecasts (Open-Meteo previous runs) with a causal mapping from decision time to forecast lead."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

PREVIOUS_RUNS = "https://previous-runs-api.open-meteo.com/v1/forecast"
DECISION_DAYS = (2, 1, 0)          # decide at 12:00 local on D-2, D-1 and D
DECISION_HOUR = 12


def lead_for_decision(k: int) -> int:
    """Decision at 12:00 local on D-k uses previous_day(k+1): each hourly value of D comes from a run issued
    >= 24*(k+1) h before that hour, so the latest (23:00 on D) was issued by 23:00 on D-k-1, which even with a
    6 h publication lag is before D-k 12:00. previous_day(k) would include runs issued after the decision."""
    return k + 1


def decision_ts(date: dt.date, k: int, tz: str) -> int:
    d = date - dt.timedelta(days=k)
    return int(dt.datetime(d.year, d.month, d.day, DECISION_HOUR, tzinfo=ZoneInfo(tz)).timestamp())


def forecast_max_c(client, lat: float, lon: float, tz: str, date: dt.date, lead: int) -> float | None:
    var = f"temperature_2m_previous_day{lead}"
    d = date.isoformat()
    h = client.get_json(PREVIOUS_RUNS, {"latitude": lat, "longitude": lon, "hourly": var, "start_date": d,
                                        "end_date": d, "timezone": tz})["hourly"]
    vals = [v for t, v in zip(h["time"], h[var]) if t.startswith(d)]
    return None if len(vals) < 23 or any(v is None for v in vals) else max(vals)   # 23-25 h on DST days
