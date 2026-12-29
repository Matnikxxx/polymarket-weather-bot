import pytest

from pwb.trades import fee_usd, fetch_trades, fill_buy, ref_price

T = 1_800_000_000


def tr(ts, price, size, side="BUY", token="Y"):
    return {"ts": ts, "token": token, "side": side, "price": price, "size": size}


def test_ref_price_is_strictly_before_t():
    trades = [tr(T - 10, 0.30, 5), tr(T, 0.40, 5), tr(T - 5, 0.33, 5, token="N")]
    assert ref_price(trades, "Y", T) == 0.30
    assert ref_price(trades, "Y", T - 10) is None


def test_fill_walks_real_buys_only():
    trades = [tr(T + 5, 0.30, 10), tr(T + 6, 0.20, 50, side="SELL"), tr(T + 7, 0.35, 100)]
    shares, avg = fill_buy(trades, "Y", T, max_usd=10)
    assert shares == pytest.approx(10 + 7 / 0.35)
    assert avg == pytest.approx(10 / shares)


def test_fill_partial_when_volume_runs_out():
    shares, avg = fill_buy([tr(T + 5, 0.50, 4)], "Y", T, max_usd=10)
    assert (shares, avg) == (4, 0.50)


def test_no_trades_in_window_is_none():
    assert fill_buy([tr(T + 3600, 0.3, 100), tr(T - 1, 0.3, 100)], "Y", T, max_usd=10) is None


def test_fee_formula():
    assert fee_usd(100, 0.5) == pytest.approx(0.25)
    assert fee_usd(100, 0.3) == pytest.approx(0.21)


class FakeClient:
    def __init__(self):
        self.calls = []

    def get_json(self, url, params=None, cache=True):
        self.calls.append(dict(params))
        raw = lambda ts: {"timestamp": ts, "token_id": "Y", "side": "BUY", "price": 0.5, "size": 1, "outcome": "Yes"}
        if "cursor" not in params:
            return {"data": [raw(T + 2), raw(T + 1)], "pagination": {"has_more": True, "next_cursor": "c1"}}
        return {"data": [raw(T)], "pagination": {"has_more": False, "next_cursor": None}}


def test_fetch_trades_pages_by_cursor():
    c = FakeClient()
    out = fetch_trades(c, "0xabc")
    assert [t["ts"] for t in out] == [T, T + 1, T + 2]
    assert [p.get("cursor") for p in c.calls] == [None, "c1"]
    assert all(p["condition"] == "0xabc" and p["limit"] == 1000 and "offset" not in p for p in c.calls)


def test_fill_respects_limit_price():
    trades = [tr(T + 5, 0.99, 100), tr(T + 6, 0.93, 5), tr(T + 7, 0.95, 100)]
    shares, avg = fill_buy(trades, "Y", T, max_usd=10, max_price=0.94)
    assert (shares, avg) == (5, 0.93)
    assert fill_buy(trades, "Y", T, max_usd=10, max_price=0.90) is None
