import pathlib
import re

FORBIDDEN = [r"private_key", r"api_key", r"secret", r"sign_?order", r"post_?order", r"/order", r"eth_account", r"py_clob_client"]


def test_no_trading_code():
    root = pathlib.Path(__file__).resolve().parents[1] / "pwb"
    hits = []
    for f in root.rglob("*.py"):
        text = f.read_text()
        for pat in FORBIDDEN:
            if re.search(pat, text, re.I):
                hits.append(f"{f.name}: {pat}")
    assert not hits, hits
