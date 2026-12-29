import json
from pathlib import Path

from pwb.sports import collect, fd

FX = Path(__file__).parent / "fixtures"


class FakeClient:
    def __init__(self):
        self.ev = json.loads((FX / "pm_epl_cry_ars.json").read_text())

    def get_text(self, url, params=None):
        return (FX / "fd_E0_2627.csv").read_text(encoding="utf-8-sig")

    def get_json(self, url, params=None, cache=True):
        if "keyset" in url:
            return {"events": [self.ev], "next_cursor": None}
        tok = json.loads(self.ev["markets"][0]["clobTokenIds"])[0]
        snap = fd.snapshot_ts(1798398000)
        return {"data": [{"timestamp": snap - 30 * 86400, "token_id": tok, "side": "BUY", "price": 0.2, "size": 5},
                         {"timestamp": snap + 60, "token_id": tok, "side": "BUY", "price": 0.2, "size": 5},
                         {"timestamp": 1798398000 + 600, "token_id": tok, "side": "BUY", "price": 0.1, "size": 5}],
                "pagination": {"next_cursor": None}}


def test_collect_matches_keeps_window_trades_and_resumes(tmp_path):
    s = collect.run(FakeClient(), divs=("E0",), seasons=("2627",), out_dir=str(tmp_path), results_dir=str(tmp_path))
    rows = [json.loads(l) for l in (tmp_path / "games.jsonl").read_text().splitlines()]
    assert len(rows) == 1 and rows[0]["home"] == "Crystal Palace" and rows[0]["winner_idx"] == 1
    tr = rows[0]["outcomes"][0]["trades"]
    assert len(tr) == 1                                 # only the trade inside the decision window
    assert s["by_league"]["epl"]["matched"] == 1 and s["by_league"]["epl"]["result_mismatch"] == 0
    collect.run(FakeClient(), divs=("E0",), seasons=("2627",), out_dir=str(tmp_path), results_dir=str(tmp_path))
    assert len((tmp_path / "games.jsonl").read_text().splitlines()) == 1
