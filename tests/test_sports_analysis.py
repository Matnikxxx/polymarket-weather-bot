import datetime as dt

import pytest

from pwb.sports import analysis

UTC = dt.timezone.utc
KICK = int(dt.datetime(2026, 12, 27, 19, tzinfo=UTC).timestamp())
SNAP = int(dt.datetime(2026, 12, 25, 18, tzinfo=UTC).timestamp())


def tr(ts, price, size, token, side="BUY"):
    return {"ts": ts, "token": token, "side": side, "price": price, "size": size}


def game(trades_by_outcome, winner=0, bf=(2.0, 4.0, 4.0), close=(2.0, 4.0, 4.0), rate=0.05, day=27):
    """synthetic=True test game; Betfair no-vig probs 0.5 / 0.25 / 0.25 by default."""
    out = []
    for i, k in enumerate("HDA"):
        out.append({"condition_id": k, "yes_token": k + "y", "no_token": k + "n", "won": i == winner,
                    "fee_rate": rate, "trades": trades_by_outcome.get(k, [])})
    return {"synthetic": True, "slug": f"g{day}", "league": "epl", "kickoff_ts": KICK, "snap_ts": SNAP,
            "created_ts": SNAP - 7 * 86400, "winner_idx": winner, "bf_snap": list(bf), "bf_close": list(close),
            "avg_close": list(close), "date": f"2026-12-{day:02d}", "outcomes": out}


def test_buys_cheap_home_and_books_pnl_fee_and_clv():
    g = game({"H": [tr(SNAP - 60, 0.40, 50, "Hy"), tr(SNAP + 600, 0.41, 100, "Hy")]}, winner=0, close=(1.8, 4.5, 5.0))
    r = analysis.run([g], margin=0.05)
    assert r["metrics"]["n_trades"] == 1
    t = r["trades"][0]
    sh = 10 / 0.41
    assert t["side"] == "YES" and t["outcome"] == "H" and t["shares"] == pytest.approx(sh)
    assert t["fee"] == pytest.approx(sh * 0.05 * 0.41 * 0.59)
    assert t["pnl"] == pytest.approx(sh - 10 - t["fee"])
    close_h = (1 / 1.8) / (1 / 1.8 + 1 / 4.5 + 1 / 5.0)
    assert t["clv"] == pytest.approx(close_h - 0.41)


def test_no_trade_without_edge_and_no_fill_outside_window():
    fair = game({"H": [tr(SNAP - 60, 0.49, 50, "Hy"), tr(SNAP + 60, 0.49, 50, "Hy")]})
    assert analysis.run([fair], margin=0.05)["metrics"]["n_trades"] == 0
    late = game({"H": [tr(SNAP - 60, 0.40, 50, "Hy"), tr(SNAP + 4 * 3600, 0.40, 50, "Hy")]})
    r = analysis.run([late], margin=0.05)
    assert r["metrics"]["n_trades"] == 0 and r["metrics"]["no_fill"] == 1


def test_causal_reference_and_fills_ignore_trades_before_decision():
    # the only cheap print is before SNAP: it may set the reference, but cannot be filled
    g = game({"H": [tr(SNAP - 60, 0.40, 50, "Hy"), tr(SNAP + 60, 0.60, 50, "Hy")]})
    assert analysis.run([g], margin=0.05)["metrics"]["n_trades"] == 0


def test_no_side_wins_when_outcome_loses():
    # Away no-vig 0.25 -> NO worth 0.75; NO trades at 0.65
    g = game({"A": [tr(SNAP - 60, 0.65, 50, "An"), tr(SNAP + 60, 0.65, 50, "An")]}, winner=0)
    t = analysis.run([g], margin=0.05)["trades"][0]
    assert t["side"] == "NO" and t["outcome"] == "A" and t["won"] and t["pnl"] > 0


def test_skips_games_without_snapshot_odds_or_decision_after_kickoff():
    g = game({"H": [tr(SNAP - 60, 0.40, 50, "Hy"), tr(SNAP + 60, 0.40, 50, "Hy")]})
    assert analysis.run([{**g, "bf_snap": None}], 0.05)["metrics"]["n_trades"] == 0
    assert analysis.run([{**g, "snap_ts": KICK}], 0.05)["metrics"]["n_trades"] == 0


def test_accuracy_scores_sources_on_the_same_games():
    t = KICK - 3600
    g = game({k: [tr(t - 60, p, 10, k + "y")] for k, p in zip("HDA", (0.6, 0.2, 0.2))}, winner=0)
    nog = game({}, winner=0, day=26)                           # no Polymarket prices: excluded for all sources
    a = analysis.accuracy([g, nog])
    assert a["n"] == 1
    assert a["polymarket"]["brier"] == pytest.approx(0.4 ** 2 + 0.2 ** 2 + 0.2 ** 2)
    assert a["bf_close"]["brier"] == pytest.approx(0.5 ** 2 + 0.25 ** 2 + 0.25 ** 2)


def test_report_writes_verdict(tmp_path):
    from pwb.sports import report
    m = {"n_trades": 3, "staked": 30.0, "fees": 0.3, "pnl": -1.0, "roi": -1 / 30, "win_rate": 0.3, "no_fill": 1,
         "avg_clv": -0.01, "clv_positive_share": 0.4, "by_city": {}, "by_side": {}, "by_k": {}}
    res = {"accuracy": {"all": {"n": 5, "polymarket": {"brier": 0.6, "logloss": 1.0},
                                "bf_close": {"brier": 0.58, "logloss": 0.98}, "bf_snap": {"brier": 0.59, "logloss": 0.99},
                                "avg_close": {"brier": 0.585, "logloss": 0.985}}},
           "n_games": 5, "windows": {"train": ["a", "b"]}, "train_by_margin": {0.05: m}, "chosen_margin": 0.05,
           "validation": m, "test": m, "walk_forward": [{"month": "2026-01", "margin": 0.05, "n_trades": 3,
                                                          "pnl": -1.0, "roi": -0.03, "avg_clv": -0.01}]}
    path = tmp_path / "SPORTS.md"
    report.write(res, path=str(path), collection={"by_league": {}})
    text = path.read_text()
    assert "## Verdict" in text and "No demonstrated edge" in text and "0.6000" in text


def test_main_filters_leagues_and_tags_outputs(tmp_path):
    import json
    gs = []
    for d in range(1, 29):
        for lg in ("epl", "elc"):
            g = game({}, day=d)
            g.update(league=lg, slug=f"{lg}{d}", date=f"2026-11-{d:02d}")
            gs.append(g)
    p = tmp_path / "g.jsonl"
    p.write_text("\n".join(json.dumps(g) for g in gs))
    res = analysis.main(str(p), str(tmp_path), leagues={"elc"}, tag="soccer_minor")
    assert res["n_games"] == 28 and (tmp_path / "soccer_minor_backtest.json").exists()
