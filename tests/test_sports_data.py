import datetime as dt
import json
from pathlib import Path

import pytest

from pwb.sports import fd, pm

FX = Path(__file__).parent / "fixtures"
UTC = dt.timezone.utc


def ts(*a):
    return int(dt.datetime(*a, tzinfo=UTC).timestamp())


def test_parse_csv_kickoff_is_london_time_and_odds_parsed():
    g = fd.parse_csv((FX / "fd_E0_2526.csv").read_text(encoding="utf-8-sig"), "epl")
    assert len(g) == 1
    x = g[0]
    assert (x["home"], x["away"], x["result"]) == ("Liverpool", "Bournemouth", "H")
    assert x["kickoff_ts"] == ts(2025, 8, 15, 19, 0)              # 20:00 BST
    assert x["bf_snap"] == [1.34, 6.6, 9.4] and x["bf_close"] == [1.32, 6.8, 10.0]
    w = fd.parse_csv((FX / "fd_E0_2627.csv").read_text(encoding="utf-8-sig"), "epl")
    assert w[-1]["kickoff_ts"] == ts(2026, 12, 27, 19, 0)         # 19:00 GMT


def test_novig_sums_to_one_and_missing_stays_missing():
    p = fd.novig([2.0, 4.0, 4.0])
    assert p == pytest.approx([0.5, 0.25, 0.25])
    assert fd.novig([1.34, 6.6, 9.4])[0] == pytest.approx((1 / 1.34) / (1 / 1.34 + 1 / 6.6 + 1 / 9.4))
    assert fd.novig([2.0, None, 4.0]) is None


@pytest.mark.parametrize("kick,snap", [
    ((2026, 12, 27, 19, 0), (2026, 12, 25, 18, 0)),   # Sunday -> Friday 18:00 GMT
    ((2026, 8, 15, 14, 0), (2026, 8, 14, 17, 0)),     # Saturday -> Friday 18:00 BST
    ((2026, 8, 14, 19, 0), (2026, 8, 14, 17, 0)),     # Friday evening -> same Friday
    ((2026, 12, 28, 20, 0), (2026, 12, 25, 18, 0)),   # Monday -> previous Friday
    ((2026, 12, 30, 19, 30), (2026, 12, 29, 18, 0)),  # Wednesday -> Tuesday
    ((2026, 12, 29, 19, 45), (2026, 12, 29, 18, 0)),  # Tuesday evening -> same Tuesday
])
def test_snapshot_time(kick, snap):
    assert fd.snapshot_ts(ts(*kick)) == ts(*snap)


def test_parse_pm_event_orders_home_draw_away():
    for name, kick, won, rate in (("pm_epl_cry_ars", ts(2026, 12, 27, 19), 1, 0.05),
                                  ("pm_epl_liv_bou", ts(2025, 8, 15, 19), 0, 0.0)):
        e = pm.parse_event(json.loads((FX / f"{name}.json").read_text()))
        assert e["kickoff_ts"] == kick and len(e["outcomes"]) == 3
        assert [o["won"] for o in e["outcomes"]].index(True) == won
        assert all(o["fee_rate"] == rate for o in e["outcomes"])
        assert len({o["yes_token"] for o in e["outcomes"]}) == 3


def test_match_by_kickoff_and_names():
    games = fd.parse_csv((FX / "fd_E0_2627.csv").read_text(encoding="utf-8-sig"), "epl")
    ev = pm.parse_event(json.loads((FX / "pm_epl_cry_ars.json").read_text()))
    fake_city = {**ev, "slug": "x", "home": "Manchester City FC", "away": "AFC Bournemouth",
                 "kickoff_ts": ts(2026, 8, 23, 13, 0)}
    m = pm.match(games, [ev, fake_city])
    assert {(g["home"], e["slug"]) for g, e in m} == {("Crystal Palace", ev["slug"]), ("Man City", "x")}


def test_match_rejects_wrong_teams_at_same_time():
    games = fd.parse_csv((FX / "fd_E0_2627.csv").read_text(encoding="utf-8-sig"), "epl")
    ev = pm.parse_event(json.loads((FX / "pm_epl_cry_ars.json").read_text()))
    wrong = {**ev, "home": "Everton FC", "away": "Chelsea FC"}
    assert pm.match(games, [wrong]) == []


@pytest.mark.parametrize("fd_name,pm_name", [("Wolves", "Wolverhampton Wanderers FC"), ("Espanol", "RCD Espanyol de Barcelona"),
                                             ("Rennes", "Stade Rennais FC"), ("Hamburg", "Hamburger SV"),
                                             ("Paris SG", "Paris Saint-Germain FC"), ("Man United", "Manchester United FC")])
def test_team_aliases_match(fd_name, pm_name):
    assert pm.sim(fd_name, pm_name) >= 0.9


def test_exact_name_beats_partial_name():
    assert pm.sim("Paris SG", "Paris Saint-Germain FC") > pm.sim("Paris SG", "Paris FC")
    assert pm.sim("Paris FC", "Paris FC") > pm.sim("Paris FC", "Paris Saint-Germain FC")


@pytest.mark.parametrize("fd_name,pm_name", [("M'gladbach", "Borussia Mönchengladbach"), ("Inter", "FC Internazionale Milano"),
                                             ("Lyon", "Olympique Lyonnais"), ("Brest", "Stade Brestois 29")])
def test_substring_names_still_match(fd_name, pm_name):
    assert pm.sim(fd_name, pm_name) >= 0.6
