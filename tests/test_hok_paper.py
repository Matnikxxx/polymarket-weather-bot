import datetime as dt
import json

import pytest

from pwb import hok_paper as hp
from pwb.tennis.elo import Ratings

NOW = 1_800_000_000


def ev(slug, start, prices=("0.5", "0.5"), rate=0.05, teams=("A", "B")):
    return {"slug": slug, "id": "e" + slug, "markets": [{
        "id": "m" + slug, "conditionId": "c" + slug, "sportsMarketType": "moneyline", "outcomes": json.dumps(list(teams)),
        "clobTokenIds": json.dumps(["T1" + slug, "T2" + slug]), "outcomePrices": json.dumps(list(prices)),
        "gameStartTime": f"{dt.datetime.fromtimestamp(start, dt.timezone.utc):%Y-%m-%d %H:%M:%S}+00",
        "acceptingOrders": True, "closed": False, "feesEnabled": True, "feeSchedule": {"rate": rate}}]}


def rated(a_beats_b=True):
    r = Ratings()
    for i in range(12):
        r.update("hok:a", f"hok:x{i}", True)
        r.update("hok:b", f"hok:y{i}", False)
    return r


def book(asks):
    return {"asks": [{"price": str(p), "size": str(s)} for p, s in asks], "bids": [{"price": "0.30", "size": "10"}]}


def test_opens_favoured_side_within_window_walking_asks_up_to_limit():
    r = rated()
    e = ev("x", NOW + 3600)
    books = {"T1x": book([(0.62, 100), (0.55, 4), (0.99, 100)]), "T2x": book([(0.50, 100)])}
    rows = hp.open_positions([e], r, lambda tok: books[tok], last_price=lambda cid: 0.50, ledger=[], now=NOW)
    assert len(rows) == 1
    p = rows[0]
    assert p["side"] == 0 and p["team"] == "A" and p["elo"] > 0.8
    assert p["shares"] == pytest.approx(4 + (10 - 4 * 0.55) / 0.62)   # 0.99 is above the limit; asks sorted cheapest first
    assert p["fee"] > 0


def test_skips_outside_window_unrated_small_edge_and_duplicates():
    r = rated()
    books = {"T1x": book([(0.5, 100)]), "T2x": book([(0.5, 100)])}
    lp = lambda cid: 0.5
    assert hp.open_positions([ev("x", NOW + 3 * 3600)], r, lambda t: books[t], lp, [], NOW) == []
    assert hp.open_positions([ev("x", NOW + 3600, teams=("A", "new"))], r, lambda t: books[t], lp, [], NOW) == []
    assert hp.open_positions([ev("x", NOW + 3600)], r, lambda t: books[t], lambda cid: 0.95, [], NOW) == []
    assert hp.open_positions([ev("x", NOW + 3600)], r, lambda t: books[t], lp, [{"type": "open", "key": "x"}], NOW) == []


def test_settle_by_side():
    led = [{"type": "open", "key": "x", "market_id": "mx", "side": 1, "shares": 20.0, "stake": 10.0, "fee": 0.1}]
    s = hp.settle(led, lambda mid: {"closed": True, "outcomePrices": json.dumps(["0", "1"])}, NOW)
    assert s[0]["won"] is True and s[0]["pnl"] == pytest.approx(20 - 10 - 0.1)
    assert hp.settle(led, lambda mid: {"closed": False, "outcomePrices": '["0.4","0.6"]'}, NOW) == []


def test_nhl_config_uses_home_advantage_and_its_own_margin():
    cfg = hp.LEAGUES["nhl"]
    assert cfg["margin"] == 0.12 and cfg["ledger"] == "paper/nhl_ledger.jsonl"
    r = hp.new_ratings("nhl")
    assert r.prob("a", "b") < 0.5                       # second-named (home) team favoured at equal ratings
    for i in range(12):
        r.update("nhl:a", f"nhl:x{i}", True)
        r.update("nhl:b", f"nhl:y{i}", False)
    books = {"T1x": book([(0.5, 100)]), "T2x": book([(0.5, 100)])}
    e = ev("x", NOW + 3600)
    # a small edge that passes HOK's 0.03 margin but not NHL's 0.12 -> no NHL position
    lp = lambda cid: round(r.prob("nhl:a", "nhl:b") - 0.05, 4)
    assert hp.open_positions([e], r, lambda t: books[t], lp, [], NOW, league="nhl") == []
    lp2 = lambda cid: round(r.prob("nhl:a", "nhl:b") - 0.2, 4)
    rows = hp.open_positions([e], r, lambda t: books[t], lp2, [], NOW, league="nhl")
    assert len(rows) == 1 and rows[0]["league"] == "nhl"
