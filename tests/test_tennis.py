import json

import pytest

from pwb.tennis import collect, elo


def raw_event(won_first=True, start="2026-05-13 18:36:54+00", extra=True):
    mk = [{"conditionId": "c1", "sportsMarketType": "moneyline", "outcomes": json.dumps(["Nico Hipfl", "Pablo Ramos"]),
           "clobTokenIds": json.dumps(["A", "B"]), "outcomePrices": json.dumps(["1", "0"] if won_first else ["0", "1"]),
           "gameStartTime": start, "volumeNum": 1234.5, "feesEnabled": True, "feeSchedule": {"rate": 0.05}}]
    if extra:
        mk.append({"conditionId": "c2", "sportsMarketType": "tennis_completed_match", "outcomes": '["Yes","No"]'})
    return {"slug": "itf-hipfl-ramos-2026-05-13", "title": "ITF Hurghada: Nico Hipfl vs Pablo Ramos", "markets": mk}


def test_parse_event_takes_moneyline_only():
    m = collect.parse_event(raw_event(won_first=False), "itf")
    assert m["p1"] == "Nico Hipfl" and m["p2"] == "Pablo Ramos" and m["p1_won"] is False
    assert m["token1"] == "A" and m["fee_rate"] == 0.05 and m["tour"] == "itf"
    assert m["start_ts"] == 1778697414


def test_parse_event_rejects_unresolved():
    e = raw_event()
    e["markets"][0]["outcomePrices"] = json.dumps(["0.5", "0.5"])
    assert collect.parse_event(e, "atp") is None


def test_elo_expected_and_update():
    r = elo.Ratings()
    assert r.prob("a", "b") == pytest.approx(0.5)
    r.update("a", "b", a_won=True)
    assert r.prob("a", "b") > 0.5 and r.n["a"] == 1
    k0 = 250 / 5 ** 0.4
    assert r.r["a"] == pytest.approx(1500 + k0 * 0.5)


def test_elo_k_shrinks_with_experience():
    r = elo.Ratings()
    for _ in range(30):
        r.update("a", "c", True)
        r.update("b", "c", True)
    before = r.r["a"]
    r.update("a", "new", False)
    assert before - r.r["a"] < 250 / 5 ** 0.4
