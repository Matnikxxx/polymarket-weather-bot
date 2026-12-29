import datetime as dt
import json
import pathlib

from pwb.markets import parse_event
from pwb.metar import daily_max_c, metar_temp_c, resolve_bracket

FX = pathlib.Path(__file__).parent / "fixtures"
UTC = dt.timezone.utc


def brackets(name):
    return parse_event(json.loads((FX / f"{name}.json").read_text())).brackets


def label(bs, i):
    return bs[i].label


def test_t_group_preferred():
    assert metar_temp_c("KLGA 281551Z 31012KT 10SM FEW250 06/M08 A3012 RMK AO2 SLP199 T00561078") == 5.6
    assert metar_temp_c("KLGA 281551Z 31012KT 10SM M02/M08 A3012 RMK AO2 T10171078") == -1.7


def test_body_group_and_negative():
    assert metar_temp_c("LFPB 280100Z AUTO 24010KT 5000 OVC008 M11/M17 Q1021") == -11.0
    assert metar_temp_c("LFPB 280100Z AUTO 24010KT 5000 OVC008 11/09 Q1021") == 11.0
    assert metar_temp_c("LFPB 280100Z AUTO 24010KT 5000 OVC008 Q1021") is None


def test_local_date_boundary_new_york():
    rows = [(dt.datetime(2026, 7, 4, 3, 30, tzinfo=UTC), "KLGA 040330Z 30/20 A3000"),
            (dt.datetime(2026, 7, 4, 15, 0, tzinfo=UTC), "KLGA 041500Z 25/20 A3000")]
    assert daily_max_c(rows, dt.date(2026, 7, 4), "America/New_York") == 25.0
    assert daily_max_c(rows, dt.date(2026, 7, 5), "America/New_York") is None


def test_round_half_up():
    c = brackets("event_paris_c")             # 6 or below, 7 .. 15, 16 or higher
    assert label(c, resolve_bracket(16.5, c, "C")) == "16°C or higher"
    assert label(c, resolve_bracket(12.5, c, "C")) == "13°C"
    assert label(c, resolve_bracket(12.4, c, "C")) == "12°C"
    assert label(c, resolve_bracket(-8.5, c, "C")) == "6°C or below"
    f = brackets("event_austin_f")
    assert label(f, resolve_bracket(17.8, f, "F")) == "64°F to 65°F"     # 64.04 °F
    assert label(f, resolve_bracket(18.3, f, "F")) == "64°F to 65°F"     # 64.94 °F -> 65
    assert label(f, resolve_bracket(19.0, f, "F")) == "66°F to 67°F"     # 66.2 °F


def test_round_half_up_negative_values():
    from pwb.metar import rounded_value
    assert rounded_value(-8.5, "C") == -8
    assert rounded_value(-1.7, "C") == -2
    assert rounded_value(-22.5, "F") == -8       # exactly -8.5 °F


def test_metar_range_end_is_inclusive():
    from pwb.metar import fetch_metars_range

    class C:
        def get_text(self, url, params=None, cache=True):
            self.p = params
            return "station,valid,metar\nKLGA,2026-07-05 03:51,KLGA 050351Z 30/20 A3000\n"

    c = C()
    rows = fetch_metars_range(c, "KLGA", dt.date(2026, 7, 1), dt.date(2026, 7, 4))
    assert (c.p["year2"], c.p["month2"], c.p["day2"]) == (2026, 7, 5)       # IEM's end day is exclusive
    assert rows[0][0] == dt.datetime(2026, 7, 5, 3, 51, tzinfo=UTC)


def test_madis_high_frequency_rows_dropped():
    from pwb.metar import fetch_metars_range

    class C:
        def get_text(self, url, params=None, cache=True):
            return ("station,valid,metar\nLGA,2026-07-04 00:00,KLGA 040000Z 25/20 A3000 RMK T02500200\n"
                    "LGA,2026-07-04 00:05,KLGA 040005Z AUTO 31/20 A3000 RMK T03100200 MADISHF\n")

    rows = fetch_metars_range(C(), "KLGA", dt.date(2026, 7, 4), dt.date(2026, 7, 4))
    assert [r[1][:12] for r in rows] == ["KLGA 040000Z"]
