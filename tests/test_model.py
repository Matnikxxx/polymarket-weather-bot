import datetime as dt
import json
import pathlib

import pytest

from pwb.markets import parse_event
from pwb.model import ErrorStats, brier, bracket_probs, calibration

FX = pathlib.Path(__file__).parent / "fixtures"


def paris():
    return parse_event(json.loads((FX / "event_paris_c.json").read_text())).brackets


def test_probs_sum_to_one_and_peak_at_forecast():
    b = paris()
    p = bracket_probs(12.0, 0.0, 1.0, b)
    assert sum(p) == pytest.approx(1)
    assert b[p.index(max(p))].label == "12°C"
    assert p[[x.label for x in b].index("12°C")] == pytest.approx(0.3829, abs=1e-3)


def synthetic_events(n_days, city="x", lead=1):
    # synthetic=True: test-only data, never written to data/
    d0 = dt.date(2026, 1, 1)
    return [{"synthetic": True, "city": city, "date": (d0 + dt.timedelta(days=i)).isoformat(),
             "obs_max_c": 10.0 + (i + 1), "forecasts": {str(lead): 10.0}} for i in range(n_days)]


def test_error_stats_is_causal():
    s = ErrorStats(synthetic_events(40))
    bias, sigma, n = s.stats("x", 1, before=dt.date(2026, 2, 1))
    assert n == 31 and bias == pytest.approx(16)


def test_error_stats_needs_30():
    assert ErrorStats(synthetic_events(29)).stats("x", 1, before=dt.date(2026, 3, 1)) is None


def test_sigma_floor():
    ev = [{**e, "obs_max_c": 10.0} for e in synthetic_events(40)]
    assert ErrorStats(ev).stats("x", 1, before=dt.date(2026, 3, 1))[1] == 0.5


def test_brier():
    assert brier([0.5, 0.5], 0) == 0.5
    assert brier([1.0, 0.0], 0) == 0.0


def test_calibration_bins():
    rows = calibration([(0.05, False), (0.07, True), (0.95, True)], bins=10)
    first = [r for r in rows if r["bin_lo"] == 0.0][0]
    assert first["n"] == 2 and first["freq"] == 0.5 and first["mean_p"] == pytest.approx(0.06)
