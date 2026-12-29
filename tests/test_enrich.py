import datetime as dt

from pwb.enrich import obs_so_far
from pwb.forecasts import decision_ts

UTC = dt.timezone.utc


def test_obs_so_far_is_causal_and_local_date_only():
    d, tz = dt.date(2026, 7, 4), "America/New_York"
    t0 = decision_ts(d, 0, tz)                                     # 12:00 EDT = 16:00Z
    rows = [(dt.datetime(2026, 7, 4, 3, 0, tzinfo=UTC), "KLGA 040300Z 33/20 A3000"),    # 23:00 on the 3rd
            (dt.datetime(2026, 7, 4, 14, 0, tzinfo=UTC), "KLGA 041400Z 24/20 A3000"),   # 10:00, counts
            (dt.datetime(2026, 7, 4, 16, 0, tzinfo=UTC), "KLGA 041600Z 29/20 A3000")]   # at t, excluded
    assert dt.datetime.fromtimestamp(t0, UTC).hour == 16
    out = obs_so_far(rows, d, tz)
    assert out["0"] == 24.0 and out["1"] is None and out["2"] is None
