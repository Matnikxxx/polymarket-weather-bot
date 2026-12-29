import datetime as dt
import json
import math
import pathlib

import pytest

from pwb.markets import parse_bracket, parse_event

FX = pathlib.Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FX / f"{name}.json").read_text())


def f2c(f):
    return (f - 32) * 5 / 9


def test_parse_bracket_celsius():
    assert parse_bracket("7°C") == (6.5, 7.5, "C")
    assert parse_bracket("6°C or below") == (-math.inf, 6.5, "C")
    assert parse_bracket("16°C or higher") == (15.5, math.inf, "C")
    assert parse_bracket("-3°C") == (-3.5, -2.5, "C")


def test_parse_bracket_fahrenheit():
    lo, hi, u = parse_bracket("60°F to 61°F")
    assert (lo, hi, u) == (pytest.approx(f2c(59.5)), pytest.approx(f2c(61.5)), "F")
    assert parse_bracket("59°F or below") == (-math.inf, pytest.approx(f2c(59.5)), "F")
    assert parse_bracket("28-29°F") == (pytest.approx(f2c(27.5)), pytest.approx(f2c(29.5)), "F")


def test_parse_event_paris():
    e = parse_event(load("event_paris_c"))
    assert len(e.brackets) == 11 and e.station == "LFPB" and e.unit == "C" and e.rule == "metar"
    won = [b.label for b in e.brackets if b.won]
    assert won == ["12°C"]
    assert all(e.brackets[i].hi_c == pytest.approx(e.brackets[i + 1].lo_c) for i in range(10))
    assert e.city == "paris" and e.date == dt.date(2026, 12, 28)
    assert e.brackets[0].fee_rate == 0.01


def test_parse_event_austin():
    e = parse_event(load("event_austin_f"))
    assert e.station == "KAUS" and e.unit == "F"
    assert all(b.won is None for b in e.brackets)   # not resolved yet


def test_parse_event_old_wunderground():
    e = parse_event(load("event_nyc_wu"))
    assert e.rule == "wunderground" and e.station == "KLGA" and e.date == dt.date(2025, 12, 30)


def test_fetch_closed_events_uses_keyset_cursor():
    from pwb.markets import fetch_closed_events

    class C:
        calls = []

        def get_json(self, url, params=None, cache=True):
            self.calls.append((url, dict(params)))
            if "after_cursor" not in params:
                return {"events": [{"slug": "a"}, {"slug": "b"}], "next_cursor": "k1"}
            return {"events": [{"slug": "c"}], "next_cursor": None}

    c = C()
    assert [e["slug"] for e in fetch_closed_events(c)] == ["a", "b", "c"]
    assert all(u.endswith("/events/keyset") and "offset" not in p for u, p in c.calls)
    assert c.calls[1][1]["after_cursor"] == "k1"


def test_event_with_missing_token_ids_is_skipped():
    raw = load("event_paris_c")
    del raw["markets"][3]["clobTokenIds"]
    assert parse_event(raw) is None


def test_parse_event_noaa_timeseries_era():
    e = parse_event(load("event_london_noaa"))
    assert e.station == "EGLC" and e.rule == "noaa" and e.unit == "C"
