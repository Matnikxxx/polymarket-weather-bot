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


def blend_events(n_days):
    # synthetic=True: model "good" is off by ±0.5, model "bad" by ±3; truth = 10 + i % 3
    d0, out = dt.date(2026, 1, 1), []
    for i in range(n_days):
        truth = 10.0 + i % 3
        s = 1 if i % 2 else -1
        out.append({"synthetic": True, "city": "x", "date": (d0 + dt.timedelta(days=i)).isoformat(), "obs_max_c": truth,
                    "fc_models": {"good": {"1": truth + 0.5 * s}, "bad": {"1": truth + 3 * s}}})
    return out


def test_blend_weights_favour_the_better_model():
    from pwb.model import Blend
    b = Blend(blend_events(60))
    f, bias, sigma, n = b.stats("x", 1, dt.date(2026, 2, 20), {"good": 12.0, "bad": 20.0})
    assert 12.0 < f < 12.3 and n == 50 and sigma < 1.0


def test_blend_is_causal_and_needs_30():
    from pwb.model import Blend
    ev = blend_events(60)
    later = ev + [{**ev[-1], "date": "2026-12-31", "obs_max_c": 99.0}]
    a = Blend(ev).stats("x", 1, dt.date(2026, 2, 20), {"good": 12.0, "bad": 20.0})
    assert Blend(later).stats("x", 1, dt.date(2026, 2, 20), {"good": 12.0, "bad": 20.0}) == a
    assert Blend(ev).stats("x", 1, dt.date(2026, 1, 30), {"good": 12.0, "bad": 20.0}) is None


def test_floor_truncates_and_renormalises():
    b = paris()
    labels = [x.label for x in b]
    p = bracket_probs(12.0, 0.0, 1.0, b, floor_c=12.6)          # 12.6 rounds to 13: 12°C is now impossible
    assert sum(p) == pytest.approx(1) and p[labels.index("12°C")] == 0.0 and p[labels.index("11°C")] == 0.0
    assert p[labels.index("13°C")] > 0.5


def test_floor_far_above_forecast_still_allows_more_warming():
    # noon reading 14.2 beats the forecast of 5: the afternoon can still warm, so 15°C keeps real probability
    b = paris()
    labels = [x.label for x in b]
    p = bracket_probs(5.0, 0.0, 1.0, b, floor_c=14.2)
    assert sum(p) == pytest.approx(1) and p[labels.index("13°C")] == 0.0
    assert p[labels.index("14°C")] > 0.1 and p[labels.index("15°C")] > 0.1


def test_sparse_model_does_not_shrink_the_error_sample():
    from pwb.model import Blend
    ev = blend_events(60)
    for i, e in enumerate(ev):                      # model "rare" exists on only the last 32 days, and is poor
        e["fc_models"]["rare"] = {"1": e["obs_max_c"] + (2.0 if i % 2 else -2.0) if i >= 28 else None}
    f, bias, sigma, n = Blend(ev).stats("x", 1, dt.date(2026, 3, 1), {"good": 12.0, "bad": 20.0, "rare": 12.0})
    assert n == 59 and sigma < 1.0
