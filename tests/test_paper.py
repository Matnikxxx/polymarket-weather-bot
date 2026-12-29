import json

import pytest

from pwb import paper

DAY = 86400
NOW = 1_800_000_000


def mk(mid="m1", end_in=30 * DAY, vol=1e5, accepting=True, closed=False):
    import datetime as dt
    end = dt.datetime.fromtimestamp(NOW + end_in, dt.timezone.utc).isoformat().replace("+00:00", "Z")
    return {"id": mid, "question": "Will X?", "outcomes": json.dumps(["Yes", "No"]),
            "clobTokenIds": json.dumps(["Y" + mid, "N" + mid]), "endDate": end, "volumeNum": vol,
            "acceptingOrders": accepting, "closed": closed, "feesEnabled": False}


def book(asks):
    return {"asks": [{"price": str(p), "size": str(s)} for p, s in asks], "bids": [{"price": "0.01", "size": "100"}]}


def test_horizon_windows():
    assert paper.horizon_for(30 * DAY) == "30" and paper.horizon_for(7 * DAY) == "7" and paper.horizon_for(DAY) == "1"
    assert paper.horizon_for(15 * DAY) is None and paper.horizon_for(3 * 3600) is None


def test_fill_walks_asks_cheapest_first():
    f = paper.fill(book([(0.12, 10), (0.10, 50)]), 10.0)
    assert f["shares"] == pytest.approx(60) and f["spent"] == pytest.approx(6.2) and f["best_ask"] == 0.10
    assert paper.fill(book([]), 10.0) is None


def test_open_positions_rules_and_dedupe():
    ev = {"id": "e1", "slug": "ev"}
    cands = [(ev, mk("a"), "politics"), (ev, mk("b", end_in=15 * DAY), "politics"), (ev, mk("c", vol=1e3), "politics"),
             (ev, mk("d"), "politics")]
    books = {"Ya": book([(0.08, 1000)]), "Yb": book([(0.08, 1000)]), "Yc": book([(0.08, 1000)]),
             "Yd": book([(0.30, 1000)])}
    new = paper.open_positions(cands, lambda tok: books[tok], ledger=[], now=NOW)
    assert [p["market_id"] for p in new] == ["a"]
    p = new[0]
    assert p["type"] == "open" and p["horizon"] == "30" and p["price"] == pytest.approx(0.08) and p["stake"] == 10.0
    again = paper.open_positions(cands, lambda tok: books[tok], ledger=new, now=NOW)
    assert again == []


def test_settle_once_with_pnl():
    pos = {"type": "open", "key": "a|30", "market_id": "a", "shares": 125.0, "stake": 10.0, "fee": 0.0, "event_id": "e"}
    res = {"a": {"closed": True, "outcomePrices": json.dumps(["1", "0"])}}
    s = paper.settle([pos], lambda mid: res[mid], now=NOW)
    assert s[0]["type"] == "settle" and s[0]["won"] and s[0]["pnl"] == pytest.approx(115.0)
    assert paper.settle([pos] + s, lambda mid: res[mid], now=NOW) == []
    unres = {"a": {"closed": True, "outcomePrices": json.dumps(["0.5", "0.5"])}}
    assert paper.settle([pos], lambda mid: unres[mid], now=NOW) == []


def test_ledger_is_append_only(tmp_path):
    p = tmp_path / "l.jsonl"
    paper.append(str(p), [{"type": "open", "key": "a|30"}])
    paper.append(str(p), [{"type": "settle", "key": "a|30"}])
    assert [json.loads(l)["type"] for l in p.read_text().splitlines()] == ["open", "settle"]
