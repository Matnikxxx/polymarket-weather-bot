import math

import numpy as np
import pytest

from pwb.crypto import lag, prices

DAY0 = 1798416000
S, E = DAY0 + 3600, DAY0 + 7200


def test_ncdf_matches_erf():
    for z in (-3, -1, -0.2, 0, 0.5, 2.5):
        assert lag.ncdf(np.array([z]))[0] == pytest.approx(0.5 * (1 + math.erf(z / math.sqrt(2))), abs=1e-6)


def series_with_jump(j):
    rng = np.random.default_rng(2)
    t0 = DAY0 - 3600                            # an hour of history before the market for the volatility estimate
    c = 100 * (1 + rng.normal(0, 2e-5, 5 * 3600))   # flat with noise: fair stays near 0.5 until the jump
    c[j - t0:] *= 1.004                         # a sharp move up at second j
    return prices.Series(t0, c)


def test_detects_jump_and_measures_catch_up_and_delayed_prices():
    J = S + 1800
    px = series_with_jump(J)
    trades = [[J - 20, 1, 0.50, 50], [J + 3, 1, 0.55, 50], [J + 9, 1, 0.97, 50], [J + 30, 1, 0.98, 50]]
    m = {"synthetic": True, "slug": "m", "series": "1h", "up_won": True, "start_ts": S, "end_ts": E, "fee_rate": 0.01,
         "date": "2026-12-28", "trades": trades}
    ev = lag.events(m, px, min_jump=0.08)
    assert len(ev) == 1
    e = ev[0]
    assert abs(e["t"] - J) <= 5 and e["dir"] == 1 and e["fair_after"] > 0.75
    assert e["catch_up_s"] == pytest.approx(J + 9 - e["t"], abs=0)          # first trade within 3c of new fair
    assert e["entry"]["0"]["price"] == 0.55 and e["entry"]["10"]["price"] in (0.97, 0.98)
    assert 0.4 < e["fair_before"] < 0.6
