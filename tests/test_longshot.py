import json

import pytest

from pwb import longshot

DAY = 86400
END = 1_800_000_000


def raw_market(yes_won=False, end=END, start=END - 90 * DAY, vol=1e5, fees=False, closed=None):
    return {"id": "m1", "question": "Will X happen?", "conditionId": "c1", "clobTokenIds": json.dumps(["Y", "N"]),
            "outcomes": json.dumps(["Yes", "No"]), "outcomePrices": json.dumps(["1", "0"] if yes_won else ["0", "1"]),
            "volumeNum": vol, "startDate": "2026-01-01T00:00:00Z", "endDate": "2027-01-15T08:00:00Z",
            "closedTime": closed, "feesEnabled": fees, "feeSchedule": {"rate": 0.02} if fees else None,
            "_start_ts": start, "_end_ts": end}


def test_parse_market_binary_only():
    m = longshot.parse_market(raw_market(yes_won=True), {"id": "e1", "slug": "ev"}, "politics")
    assert m["yes_won"] is True and m["yes_token"] == "Y" and m["event_id"] == "e1" and m["fee_rate"] == 0.0
    bad = raw_market()
    bad["outcomes"] = json.dumps(["Trump", "Harris"])
    assert longshot.parse_market(bad, {"id": "e1", "slug": "ev"}, "politics") is None
    unres = raw_market()
    unres["outcomePrices"] = json.dumps(["0.5", "0.5"])
    assert longshot.parse_market(unres, {"id": "e1", "slug": "ev"}, "politics") is None


def test_price_at_is_causal():
    t = END - 7 * DAY
    pts = [{"timestamp": t - 2 * 43200, "price": 0.05, "resolution_seconds": 43200},
           {"timestamp": t - 43200, "price": 0.06, "resolution_seconds": 43200},     # closes exactly at t: usable
           {"timestamp": t - 100, "price": 0.50, "resolution_seconds": 43200},       # still open at t: not usable
           {"timestamp": t, "price": 0.0, "resolution_seconds": 0}]                  # terminal tick: ignored
    assert longshot.price_at(pts, t) == (0.06, t - 43200)
    assert longshot.price_at(pts, t - 3 * 43200) is None


def test_decisions_skip_closed_or_unstarted_markets():
    m = {"start_ts": END - 10 * DAY, "end_ts": END, "closed_ts": END - 3 * DAY}
    ds = longshot.decision_times(m)
    assert ds == {"7": END - 7 * DAY}                    # 30d is before start, 1d is after it closed


def bet(price, yes_won, side="NO", horizon="7", t=END - 7 * DAY, rate=0.0):
    return {"id": f"{price}{yes_won}{side}", "event_id": "e", "category": "politics", "yes_won": yes_won,
            "fee_rate": rate, "closed_ts": END, "end_ts": END, "decisions": {horizon: [price, t]}}


def test_buy_no_on_longshot_pnl_with_spread_and_fee():
    r = longshot.run([bet(0.05, False, rate=0.02)], lo=0.02, hi=0.10, horizon="7", spread=0.01)
    t = r["trades"][0]
    cost = 0.95 + 0.01
    assert t["side"] == "NO" and t["price"] == pytest.approx(cost)
    shares = 10 / cost
    fee = shares * 0.02 * cost * (1 - cost)
    assert t["pnl"] == pytest.approx(shares - 10 - fee)
    lost = longshot.run([bet(0.05, True)], lo=0.02, hi=0.10, horizon="7", spread=0.01)["trades"][0]
    assert lost["pnl"] == pytest.approx(-10)


def test_run_filters_by_price_range_and_horizon():
    ms = [bet(0.01, False), bet(0.05, False), bet(0.15, False), bet(0.05, False, horizon="30")]
    r = longshot.run(ms, lo=0.02, hi=0.10, horizon="7")
    assert r["metrics"]["n_trades"] == 1


def test_calibration_by_event_cluster():
    ms = [bet(0.05, False), bet(0.05, True), bet(0.5, True)]
    cal = longshot.calibration(ms, "7")
    row = [c for c in cal if c["lo"] == 0.05][0]
    assert row["n"] == 2 and row["yes_rate"] == pytest.approx(0.5) and row["mean_price"] == pytest.approx(0.05)


def test_main_writes_report(tmp_path):
    ms = []
    for i in range(400):
        b = bet(0.05, i % 25 == 0)
        b.update(id=str(i), event_id=str(i // 2), end_ts=END + i * DAY, closed_ts=END + i * DAY,
                 decisions={"7": [0.05, END + i * DAY - 7 * DAY]})
        ms.append(b)
    p = tmp_path / "m.jsonl"
    p.write_text("\n".join(json.dumps(m) for m in ms))
    res = longshot.main(str(p), str(tmp_path), md=str(tmp_path / "L.md"))
    assert res["chosen"]["side"] == "NO" and (tmp_path / "L.md").read_text().count("## Verdict") == 1
