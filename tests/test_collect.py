import datetime as dt
import json
import pathlib

from pwb.collect import StationData, collect_event

FX = pathlib.Path(__file__).parent / "fixtures"
UTC = dt.timezone.utc


from pwb.forecasts import decision_ts

T1 = decision_ts(dt.date(2026, 12, 28), 1, "Europe/Paris")


class FakeClient:
    calls = 0

    def get_json(self, url, params=None, cache=True):
        if "trades" in url:
            assert cache is False                           # trades are not cached raw (size)
            FakeClient.calls += 1
            mk = lambda ts: {"timestamp": ts, "token_id": "Y", "side": "BUY", "price": 0.2, "size": 5}
            return {"data": [mk(T1 - 7 * 3600), mk(T1 - 600), mk(T1 + 1800), mk(T1 + 3600)],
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
    assert len(out["brackets"]) == 11
    # only trades within [t - 6h, t + 1h) of a decision time are kept
    assert [t["ts"] for t in out["brackets"][0]["trades"]] == [T1 - 600, T1 + 1800]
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


def test_run_resumes_without_refetching(tmp_path, monkeypatch):
    from pwb import collect
    raw = json.loads((FX / "event_paris_c.json").read_text())
    monkeypatch.setattr(collect.markets, "fetch_closed_events", lambda c: iter([raw]))
    monkeypatch.setattr(collect, "station_data", lambda c, st, a, b: station_data())
    FakeClient.calls = 0
    collect.run(FakeClient(), ["paris"], out_dir=str(tmp_path), results_dir=str(tmp_path), workers=1)
    first = FakeClient.calls
    s = collect.run(FakeClient(), ["paris"], out_dir=str(tmp_path), results_dir=str(tmp_path), workers=1)
    assert first == 11 and FakeClient.calls == 11
    assert (tmp_path / "events.jsonl").read_text().count("\n") == 1 and s["counts"] == {"ok": 1, "no_forecast_lead_3": 1}


def test_failed_event_is_not_written_and_run_continues(tmp_path, monkeypatch):
    from pwb import collect
    from pwb.http import HttpError
    raw = json.loads((FX / "event_paris_c.json").read_text())
    other = {**raw, "slug": raw["slug"].replace("28", "27")}
    monkeypatch.setattr(collect.markets, "fetch_closed_events", lambda c: iter([raw, other]))
    monkeypatch.setattr(collect, "station_data", lambda c, st, a, b: station_data())
    real = collect.collect_event

    def flaky(client, r, sd):
        if r["slug"] == raw["slug"]:
            raise HttpError("u", 429)
        return real(client, r, sd)

    monkeypatch.setattr(collect, "collect_event", flaky)
    s = collect.run(FakeClient(), ["paris"], out_dir=str(tmp_path), results_dir=str(tmp_path), workers=2)
    lines = (tmp_path / "events.jsonl").read_text().splitlines()
    assert len(lines) == 1 and json.loads(lines[0])["slug"] == other["slug"]
    assert s["failed_will_retry"] == 1


def test_station_failure_writes_nothing_and_other_stations_continue(tmp_path, monkeypatch):
    from pwb import collect
    from pwb.http import HttpError
    paris = json.loads((FX / "event_paris_c.json").read_text())
    nyc = json.loads((FX / "event_nyc_wu.json").read_text())

    def sd(c, st, a, b):
        if st == "KLGA":
            raise HttpError("u", 503)
        return station_data()

    monkeypatch.setattr(collect.markets, "fetch_closed_events", lambda c: iter([nyc, paris]))
    monkeypatch.setattr(collect, "station_data", sd)
    s = collect.run(FakeClient(), ["paris", "nyc"], out_dir=str(tmp_path), results_dir=str(tmp_path), workers=1)
    lines = (tmp_path / "events.jsonl").read_text().splitlines()
    assert [json.loads(l)["city"] for l in lines] == ["paris"]
    assert s["failed_will_retry"] == 1
