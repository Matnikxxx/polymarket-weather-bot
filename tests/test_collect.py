import datetime as dt
import json
import pathlib

from pwb.collect import StationData, collect_event

FX = pathlib.Path(__file__).parent / "fixtures"
UTC = dt.timezone.utc


class FakeClient:
    def get_json(self, url, params=None, cache=True):
        if "trades" in url:
            return {"data": [{"timestamp": 1798400000, "token_id": "Y", "side": "BUY", "price": 0.2, "size": 5}],
                    "pagination": {"next_cursor": None}}
        raise AssertionError(url)


def station_data():
    rows = [(dt.datetime(2026, 12, 28, 11, 0, tzinfo=UTC), "LFPB 281100Z 11/09 Q1021"),
            (dt.datetime(2026, 12, 28, 13, 30, tzinfo=UTC), "LFPB 281330Z 12/09 Q1021"),
            (dt.datetime(2026, 12, 28, 23, 30, tzinfo=UTC), "LFPB 282330Z 14/09 Q1021")]   # 00:30 local on the 29th
    fc = {1: {dt.date(2026, 12, 28): 11.8}, 2: {dt.date(2026, 12, 28): 12.1}, 3: {}}
    return StationData({"lat": 48.97, "lon": 2.43, "tz": "Europe/Paris"}, rows, fc)


def test_collect_event_end_to_end():
    raw = json.loads((FX / "event_paris_c.json").read_text())
    out = collect_event(FakeClient(), raw, station_data())
    assert out["skip"] is None
    assert len(out["brackets"]) == 11 and all(len(b["trades"]) == 1 for b in out["brackets"])
    assert out["obs_max_c"] == 12.0
    assert out["forecasts"] == {"1": 11.8, "2": 12.1, "3": None}
    assert out["brackets"][out["resolved_idx_recomputed"]]["label"] == "12°C"
    assert out["winner_idx"] == out["resolved_idx_recomputed"]
    assert out["meta"]["tz"] == "Europe/Paris" and out["date"] == "2026-12-28"


def test_collect_event_skips_without_station():
    raw = json.loads((FX / "event_paris_c.json").read_text())
    raw["description"] = raw["description"].replace("(LFPB)", "")
    raw["resolutionSource"] = ""
    assert collect_event(FakeClient(), raw, None)["skip"] == "no_station"
