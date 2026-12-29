import json
import math

import numpy as np
import pytest

from pwb.crypto import model, pm, prices

DAY0 = 1798416000                                   # 2026-12-28 00:00 UTC


def test_parse_kline_csv_forward_fills_missing_seconds():
    csv = (f"{DAY0}000000,1,1,1,100.0,0,0,0,0,0,0,0\n"
           f"{DAY0 + 2}000000,1,1,1,102.0,0,0,0,0,0,0,0\n")
    s = prices.parse_day(csv, DAY0)
    assert len(s) == 86400 and s[0] == 100.0 and s[1] == 100.0 and s[2] == 102.0 and s[-1] == 102.0


def test_twap_uses_only_the_window():
    p = prices.Series(DAY0, np.arange(1000, dtype=float))
    assert p.twap(DAY0 + 60, DAY0 + 120) == pytest.approx(np.mean(np.arange(60, 120)))
    assert p.at(DAY0 + 10) == 9.0          # value known at t = close of the second that ended at t
    assert p.at(DAY0) is None


def test_fair_prob_moves_with_price_and_time():
    up = model.fair_up(price=101.0, start=100.0, sigma_s=1e-4, secs_left=600)
    assert up > 0.5
    assert model.fair_up(100.0, 100.0, 1e-4, 600) == pytest.approx(0.5)
    late = model.fair_up(price=100.1, start=100.0, sigma_s=1e-4, secs_left=10)
    early = model.fair_up(price=100.1, start=100.0, sigma_s=1e-4, secs_left=3000)
    assert late > early > 0.5
    assert model.fair_up(100.0, 100.0, 1e-4, 600) == pytest.approx(
        0.5 * (1 + math.erf(0 / math.sqrt(2))))


def test_parse_market():
    raw = {"slug": "btc-updown-1h-1", "markets": [{"conditionId": "c", "clobTokenIds": json.dumps(["U", "D"]),
           "outcomes": json.dumps(["Up", "Down"]), "outcomePrices": json.dumps(["0", "1"]),
           "eventStartTime": "2026-12-29T14:00:00Z", "endDate": "2026-12-29T15:00:00Z", "feesEnabled": True,
           "feeSchedule": {"rate": 0.01}}]}
    m = pm.parse_event(raw)
    assert m["up_won"] is False and m["up_token"] == "U" and m["end_ts"] - m["start_ts"] == 3600
    assert m["fee_rate"] == 0.01


def T(ts, side, price, size=100):
    return [ts, side, price, size]


def test_fills_buy_up_from_taker_buys_and_down_from_taker_sells_after_latency():
    tr = [T(100, 1, 0.40), T(101, 1, 0.41), T(103, 1, 0.42), T(104, -1, 0.70), T(140, 1, 0.43)]
    up = model.fill(tr, "UP", t=100, latency=2, window=30, max_price=0.45, usd=10)
    assert up == (pytest.approx(10 / 0.42), pytest.approx(0.42))      # trades at 100/101 are before t + latency
    down = model.fill(tr, "DOWN", t=100, latency=2, window=30, max_price=0.35, usd=10)
    assert down[1] == pytest.approx(0.30)                             # taker sold Up at 0.70 -> Down offered at 0.30
    assert model.fill(tr, "DOWN", t=100, latency=2, window=30, max_price=0.25, usd=10) is None


def mkt(up_won, trades, start=DAY0 + 3600, end=DAY0 + 7200, rate=0.01, date="2026-12-28"):
    return {"synthetic": True, "slug": f"m{start}", "series": "1h", "up_won": up_won, "start_ts": start,
            "end_ts": end, "fee_rate": rate, "date": date, "trades": trades}


def flat_then_jump(jump_at, base=100.0, after=101.0, n=4 * 3600):
    c = np.full(n, base)
    c[jump_at - DAY0:] = after
    rng = np.random.default_rng(0)
    c = c * (1 + rng.normal(0, 1e-5, n))          # a little noise so sigma > 0
    return prices.Series(DAY0, c)


def test_backtest_buys_up_when_polymarket_lags_a_jump():
    from pwb.crypto import analysis
    S = DAY0 + 3600
    px = flat_then_jump(S + 1800)                  # +1% half-way through the hour
    t = S + 1800 + 15                              # first decision after the jump (15 s grid from S + 60)
    tr = [T(t - 30, 1, 0.50, 1000), T(t + 5, 1, 0.52, 1000)]
    r = analysis.run([mkt(True, tr)], px, margin=0.05, latency=2)
    assert r["metrics"]["n_trades"] == 1
    x = r["trades"][0]
    assert x["side"] == "UP" and x["price"] == pytest.approx(0.52) and x["won"]
    sh = 10 / 0.52
    assert x["pnl"] == pytest.approx(sh - 10 - sh * 0.01 * 0.52 * 0.48)


def test_backtest_no_trade_when_polymarket_already_moved():
    from pwb.crypto import analysis
    S = DAY0 + 3600
    px = flat_then_jump(S + 1800)
    t = S + 1800 + 15
    tr = [T(t - 10, 1, 0.97, 1000), T(t + 5, 1, 0.98, 1000)]
    assert analysis.run([mkt(True, tr)], px, margin=0.05, latency=2)["metrics"]["n_trades"] == 0


def test_resolution_check_counts_agreement():
    from pwb.crypto import analysis
    S = DAY0 + 3600
    px = flat_then_jump(S + 1800)
    r = analysis.resolution_check([mkt(True, []), mkt(False, [])], px)
    assert r["start_before"]["agree"] == 1 and r["start_before"]["n"] == 2
