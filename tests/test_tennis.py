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


def match(slug, p1, p2, p1_won, start, trades=(), tour="atp", rate=0.0):
    return {"synthetic": True, "slug": slug, "tour": tour, "p1": p1, "p2": p2, "p1_won": p1_won, "start_ts": start,
            "fee_rate": rate, "volume": 1e5, "trades": list(trades)}


def test_ratings_use_only_results_known_before_decision():
    from pwb.tennis import analysis
    H = 3600
    ms = [match(f"m{i}", "a", f"x{i}", True, i * 10 * H, [[i * 10 * H + 2 * H, 1, 0.9, 1]]) for i in range(12)]
    ms += [match(f"n{i}", "b", f"y{i}", False, i * 10 * H, [[i * 10 * H + 2 * H, 1, 0.1, 1]]) for i in range(12)]
    # a vs b starts 1 h after the last of these results is known -> both rated; a strongly favoured
    late = 11 * 10 * H + 2 * H + 3 * H
    ms.append(match("ab", "a", "b", True, late, [[late - 2 * H, 1, 0.5, 100], [late - 30 * 60, 1, 0.55, 100]]))
    rows = analysis.predictions(ms, lead_s=H, min_matches=10)
    r = [x for x in rows if x["slug"] == "ab"][0]
    assert r["elo"] > 0.8 and r["ref"] == 0.5
    # the same match placed before b's results are known has b unrated -> no prediction
    ms[-1] = match("ab", "a", "b", True, 5 * 10 * H, [])
    assert not [x for x in analysis.predictions(ms, lead_s=H, min_matches=10) if x["slug"] == "ab"]


def test_backtest_fills_before_start_and_settles():
    from pwb.tennis import analysis
    H = 3600
    row = {"slug": "ab", "tour": "atp", "date": "2026-06-01", "t": 10 * H, "start_ts": 11 * H, "elo": 0.8,
           "ref": 0.5, "p1_won": True, "fee_rate": 0.0,
           "trades": [[10 * H + 60, 1, 0.52, 100], [11 * H + 60, 1, 0.40, 100]]}
    r = analysis.run([row], margin=0.1)
    assert r["metrics"]["n_trades"] == 1
    x = r["trades"][0]
    assert x["side"] == "P1" and x["price"] == 0.52 and x["pnl"] == pytest.approx(10 / 0.52 - 10)


def test_fixed_k_and_home_advantage():
    r = elo.Ratings(k_fixed=20, home=100)
    assert r.prob("a", "b") == pytest.approx(1 / (1 + 10 ** (100 / 400)))   # b (second, home) favoured
    r.update("a", "b", a_won=True)
    assert r.r["a"] == pytest.approx(1500 + 20 * (1 - 1 / (1 + 10 ** (100 / 400))))


def test_nhl_full_and_short_names_share_a_rating():
    from pwb.tennis.analysis import _key
    assert _key("nhl", "Washington Capitals") == _key("nhl", "Capitals") == "nhl:capitals"
    assert _key("nhl", "Toronto Maple Leafs") == _key("nhl", "Maple Leafs")
    assert _key("atp", "Musetti") == "atp:musetti"
