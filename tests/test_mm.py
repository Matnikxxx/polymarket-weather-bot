import numpy as np
import pytest

from pwb.crypto import mm, prices

DAY0 = 1798416000
S, E = DAY0 + 3600, DAY0 + 7200


def flat(n=4 * 3600, v=100.0):
    rng = np.random.default_rng(1)
    return prices.Series(DAY0, v * (1 + rng.normal(0, 1e-6, n)))


def mkt(up_won, trades, rate=0.01, rebate=0.2):
    return {"synthetic": True, "slug": "m", "series": "1h", "up_won": up_won, "start_ts": S, "end_ts": E,
            "fee_rate": rate, "rebate_rate": rebate, "date": "2026-12-28", "trades": trades}


def T(ts, side, price, size):
    return [ts, side, price, size]


def test_fill_only_when_taker_trades_through_our_quote():
    # fair ~0.5, half-spread 0.02 -> bid 0.48 / ask 0.52, quotes live from t + 2 s
    t = S + 15
    tr = [T(t + 5, 1, 0.52, 100),      # at our ask: not strictly through -> no fill (queue unknown)
          T(t + 6, 1, 0.55, 100),      # through our ask -> we sell Up at 0.52
          T(t + 7, -1, 0.45, 100)]     # through our bid -> we buy Up at 0.48
    r = mm.run([mkt(True, tr)], flat(), half_spread=0.02, quote_usd=10, latency=2)
    f = r["fills"]
    assert [(x["side"], x["price"]) for x in f] == [("SELL", 0.52), ("BUY", 0.48)]
    assert f[0]["shares"] == pytest.approx(10 / 0.52) and f[1]["shares"] == pytest.approx(10 / 0.48)


def test_settlement_pnl_and_rebate():
    t = S + 15
    tr = [T(t + 6, -1, 0.40, 1000)]    # we buy 10/0.48 Up shares at 0.48
    r = mm.run([mkt(True, tr)], flat(), half_spread=0.02, quote_usd=10, latency=2)
    sh = 10 / 0.48
    fee = sh * 0.01 * 0.48 * 0.52
    assert r["metrics"]["pnl_ex_rebate"] == pytest.approx(sh - 10)          # Up won: shares pay $1
    assert r["metrics"]["rebate"] == pytest.approx(0.2 * fee)
    lost = mm.run([mkt(False, tr)], flat(), half_spread=0.02, quote_usd=10, latency=2)
    assert lost["metrics"]["pnl_ex_rebate"] == pytest.approx(-10)


def test_inventory_cap_stops_buying():
    trs = [T(S + 15 * k + 6, -1, 0.40, 1000) for k in range(1, 40)]
    r = mm.run([mkt(True, trs)], flat(), half_spread=0.02, quote_usd=10, latency=2, max_inventory_usd=30)
    buys = [x for x in r["fills"] if x["side"] == "BUY"]
    assert len(buys) == 3


def test_no_quotes_before_start_reference_or_in_last_minute():
    tr = [T(E - 30, 1, 0.99, 1000), T(S - 100, 1, 0.99, 1000)]
    assert mm.run([mkt(True, tr)], flat(), half_spread=0.02, quote_usd=10, latency=2)["fills"] == []
