"""All events here are synthetic (synthetic=True), built in the test and never written to data/."""
import copy
import datetime as dt
import math

import pytest

from pwb import backtest
from pwb.forecasts import decision_ts

D = dt.date(2026, 3, 15)
T1 = decision_ts(D, 1, "UTC")


def ev(date, obs, trades=None, won_mid=True):
    br = [{"label": "low", "lo_c": -math.inf, "hi_c": 0.0, "yes_token": "L", "no_token": "nL", "won": False},
          {"label": "mid", "lo_c": 0.0, "hi_c": 100.0, "yes_token": "M", "no_token": "nM", "won": won_mid},
          {"label": "high", "lo_c": 100.0, "hi_c": math.inf, "yes_token": "H", "no_token": "nH", "won": False}]
    for b in br:
        b.update(condition_id=b["label"], fee_rate=0.01, trades=[])
    br[1]["trades"] = trades or []
    return {"synthetic": True, "slug": f"x-{date}", "city": "x", "date": date.isoformat(), "unit": "C", "skip": None,
            "meta": {"tz": "UTC"}, "created_ts": int(dt.datetime(2020, 1, 1).timestamp()), "obs_max_c": obs,
            "forecasts": {"1": 50.0, "2": 50.0, "3": 50.0}, "winner_idx": 1 if won_mid else 0, "brackets": br}


def history():
    return [ev(D - dt.timedelta(days=i), 50.0 + (0.6 if i % 2 else -0.6)) for i in range(2, 45)]


def tr(ts, price, size, side="BUY", token="M"):
    return {"ts": ts, "token": token, "side": side, "price": price, "size": size}


def run_one(trades, margin=0.05, won_mid=True):
    return backtest.run(history() + [ev(D, 50.0, trades, won_mid)], margin=margin, start=D, end=D + dt.timedelta(1),
                        ks=(1,))


def test_pnl_accounting():
    r = run_one([tr(T1 - 60, 0.40, 10), tr(T1 + 60, 0.40, 100)])
    m, t = r["metrics"], r["trades"]
    assert m["n_trades"] == 1 and t[0]["shares"] == pytest.approx(25)
    fee = 25 * 0.01 * 0.4 * 0.6
    assert m["fees"] == pytest.approx(fee) and m["pnl"] == pytest.approx(25 - 10 - fee)


def test_loss_when_bracket_loses():
    r = run_one([tr(T1 - 60, 0.40, 10), tr(T1 + 60, 0.40, 100)], won_mid=False)
    assert r["metrics"]["pnl"] == pytest.approx(-10 - 25 * 0.01 * 0.4 * 0.6)


def test_no_fill_counted():
    r = run_one([tr(T1 - 60, 0.40, 10), tr(T1 + 60, 0.40, 100, side="SELL")])
    assert r["metrics"]["n_trades"] == 0 and r["metrics"]["no_fill"] == 1


def test_margin_blocks_small_edges():
    # model p(mid) ~ 1, so use a price that leaves an edge smaller than the margin
    r = run_one([tr(T1 - 60, 0.97, 10), tr(T1 + 60, 0.97, 100)], margin=0.05)
    assert r["metrics"]["n_trades"] == 0


def test_no_lookahead():
    base = history() + [ev(D, 50.0, [tr(T1 - 60, 0.40, 10), tr(T1 + 60, 0.40, 100)])]
    later = copy.deepcopy(base)
    later[-1]["brackets"][1]["trades"].append(tr(T1 + 3600, 0.01, 1e6))             # after the fill hour
    later.append(ev(D + dt.timedelta(days=1), -40.0))                                # a future outcome
    a = backtest.run(base, 0.05, start=D, end=D + dt.timedelta(1), ks=(1,))
    b = backtest.run(later, 0.05, start=D, end=D + dt.timedelta(1), ks=(1,))
    assert a["trades"] == b["trades"]


def test_splits_by_date():
    evs = [ev(D + dt.timedelta(days=i), 1.0) for i in range(8)]
    s = backtest.splits(evs)
    assert [len(v) for v in s.values()] == [4, 2, 2] and list(s) == ["train", "validation", "test"]


def test_compare_market_and_model_brier():
    from pwb.report import compare
    e = ev(D, 50.0, [tr(T1 - 60, 0.40, 10)])
    for b, tok, p in zip(e["brackets"], "LMH", (0.30, 0.40, 0.30)):
        b["trades"] = [tr(T1 - 60, p, 10, token=tok)]
    c = compare(history() + [e], start=D, end=D + dt.timedelta(1), ks=(1,))
    row = c["by_lead"]["2"]
    assert row["n"] == 1
    assert row["brier_market"] == pytest.approx(0.3 ** 2 + 0.6 ** 2 + 0.3 ** 2)
    assert row["brier_v1"] < 0.01
    assert sum(r["n"] for r in c["market_calibration"]) == 3


def test_limit_order_fills_cheap_trades_only():
    # the next-hour average (0.96) would fail the margin, but a limit order at t still gets the 0.93 trade
    r = run_one([tr(T1 - 60, 0.93, 10), tr(T1 + 60, 0.99, 100), tr(T1 + 120, 0.93, 5)], margin=0.05)
    assert r["metrics"]["n_trades"] == 1
    t = r["trades"][0]
    assert t["shares"] == pytest.approx(5) and t["price"] == pytest.approx(0.93)


def v2(e, so_far=None):
    e["fc_models"] = {"a": {"1": 50.0, "2": 50.0, "3": 50.0}, "b": {"1": 50.2, "2": 50.2, "3": 50.2}}
    e["obs_so_far"] = {"0": so_far, "1": None, "2": None}
    return e


T0 = decision_ts(D, 0, "UTC")


def test_v2_trades_on_blended_forecast():
    hist = [v2(e) for e in history()]
    r = backtest.run(hist + [v2(ev(D, 50.0, [tr(T1 - 60, 0.40, 10), tr(T1 + 60, 0.40, 100)]))], 0.05, start=D,
                     end=D + dt.timedelta(1), ks=(1,), model="v2")
    assert r["metrics"]["n_trades"] == 1 and r["trades"][0]["bracket"] == "mid"


def test_v2_floor_rules_out_an_already_beaten_bracket():
    hist = [v2(e) for e in history()]
    trades = [tr(T0 - 60, 0.40, 10), tr(T0 + 60, 0.40, 100)]
    no_floor = backtest.run(hist + [v2(ev(D, 50.0, trades))], 0.05, start=D, end=D + dt.timedelta(1), ks=(0,),
                            model="v2")
    floor = backtest.run(hist + [v2(ev(D, 101.0, trades, won_mid=False), so_far=100.4)], 0.05, start=D,
                         end=D + dt.timedelta(1), ks=(0,), model="v2")
    assert no_floor["metrics"]["n_trades"] == 1
    assert floor["metrics"]["n_trades"] == 0


def test_compare_scores_models_on_the_same_events():
    from pwb.report import compare
    hist = [v2(e) for e in history()]
    e = v2(ev(D, 50.0))
    for b, tok, p in zip(e["brackets"], "LMH", (0.30, 0.40, 0.30)):
        b["trades"] = [tr(T1 - 60, p, 10, token=tok)]
    plain = ev(D + dt.timedelta(1), 50.0)                     # no v2 inputs: must be left out of both
    for b, tok, p in zip(plain["brackets"], "LMH", (0.30, 0.40, 0.30)):
        b["trades"] = [tr(decision_ts(D + dt.timedelta(1), 1, "UTC") - 60, p, 10, token=tok)]
    c = compare(hist + [e, plain], start=D, end=D + dt.timedelta(2), ks=(1,), models=("v1", "v2"))
    assert c["by_lead"]["2"]["n"] == 1 and {"brier_v1", "brier_v2", "brier_market"} <= set(c["by_lead"]["2"])
