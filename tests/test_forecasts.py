import datetime as dt
from zoneinfo import ZoneInfo

from pwb.forecasts import DECISION_DAYS, decision_ts, forecast_max_c, lead_for_decision


class FakeClient:
    def __init__(self, hourly):
        self.hourly = hourly
        self.params = None

    def get_json(self, url, params=None, cache=True):
        self.params = params
        var = params["hourly"]
        return {"hourly": {"time": [f"2026-01-15T{h:02d}:00" for h in range(24)], var: self.hourly[var]}}


def test_lead_never_equals_k():
    assert [lead_for_decision(k) for k in DECISION_DAYS] == [3, 2, 1]


def test_forecast_max_uses_requested_lead():
    c = FakeClient({"temperature_2m_previous_day2": [10.0] * 23 + [12.8],
                    "temperature_2m_previous_day1": [13.5] + [10.0] * 23})
    assert forecast_max_c(c, 48.97, 2.43, "Europe/Paris", dt.date(2026, 1, 15), lead=2) == 12.8
    assert c.params["hourly"] == "temperature_2m_previous_day2"
    assert c.params["timezone"] == "Europe/Paris"
    assert c.params["start_date"] == c.params["end_date"] == "2026-01-15"
    assert forecast_max_c(c, 48.97, 2.43, "Europe/Paris", dt.date(2026, 1, 15), lead=1) == 13.5


def test_null_hour_returns_none():
    c = FakeClient({"temperature_2m_previous_day1": [10.0] * 23 + [None]})
    assert forecast_max_c(c, 0, 0, "UTC", dt.date(2026, 1, 15), lead=1) is None


def test_decision_ts_dst():
    want = int(dt.datetime(2026, 3, 8, 12, tzinfo=ZoneInfo("America/New_York")).timestamp())
    assert decision_ts(dt.date(2026, 3, 9), 1, "America/New_York") == want


def test_forecast_series_groups_by_local_day():
    from pwb.forecasts import forecast_max_series

    class C:
        def get_json(self, url, params=None, cache=True):
            t = [f"2026-01-15T{h:02d}:00" for h in range(24)] + [f"2026-01-16T{h:02d}:00" for h in range(24)]
            v = [1.0] * 24 + [2.0] * 23 + [None]
            return {"hourly": {"time": t, params["hourly"]: v}}

    s = forecast_max_series(C(), 0, 0, "UTC", dt.date(2026, 1, 15), dt.date(2026, 1, 16), lead=1)
    assert s == {dt.date(2026, 1, 15): 1.0, dt.date(2026, 1, 16): None}


def test_model_param_is_sent():
    from pwb.forecasts import MODELS, forecast_max_series
    c = FakeClient({"temperature_2m_previous_day2": [5.0] * 24})
    forecast_max_series(c, 0, 0, "UTC", dt.date(2026, 1, 15), dt.date(2026, 1, 15), 2, model="gfs_seamless")
    assert c.params["models"] == "gfs_seamless" and len(MODELS) == 8
    forecast_max_series(c, 0, 0, "UTC", dt.date(2026, 1, 15), dt.date(2026, 1, 15), 2)
    assert "models" not in c.params
