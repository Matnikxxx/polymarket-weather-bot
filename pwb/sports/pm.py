"""Polymarket soccer game events (home win / draw / away win) and matching them to football-data games."""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import unicodedata

GAMMA = "https://gamma-api.polymarket.com/events/keyset"
DROP = {"fc", "afc", "cf", "sc", "ac", "ssc", "as", "ss", "us", "rc", "rcd", "ud", "cd", "sd", "sv", "vfb", "vfl", "tsg",
        "fsv", "bc", "club", "de", "calcio", "1899", "1846", "1848", "1907", "1909", "1910", "1913", "04", "05", "1"}
ALIAS = {"man": "manchester", "utd": "united", "nott": "nottingham", "m": "", "ath": "atletico", "ein": "eintracht",
         "sp": "sporting", "st": "saint", "psg": "paris saint germain", "sg": "saint germain", "mgladbach": "monchengladbach",
         "wolves": "wolverhampton", "espanol": "espanyol", "rennes": "rennais", "hamburg": "hamburger"}


def norm(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    words = [ALIAS.get(w, w) for w in re.split(r"[^a-z0-9]+", s) if w]
    return " ".join(w for w in words if w and w not in DROP)


def sim(a: str, b: str) -> float:
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    wa, wb = set(a.split()), set(b.split())
    if wa <= wb or wb <= wa:                     # one name is the other plus words ("Dortmund" / "Borussia Dortmund")
        return 0.9 + 0.05 * len(wa & wb) / len(wa | wb)
    if any(x in y for x in wa for y in wb if len(x) >= 4) or any(y in x for x in wa for y in wb if len(y) >= 4):
        return 0.85                              # a word inside a word ("gladbach" / "monchengladbach")
    return difflib.SequenceMatcher(None, a, b).ratio()


def _ts(s: str | None) -> int | None:
    if not s:
        return None
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00").replace(" ", "T")).timestamp())


def parse_event(raw: dict) -> dict | None:
    """Home/draw/away markets in that order, from Polymarket's own resolution; None if not a resolved 3-way game."""
    parts = re.split(r"\s+vs\.?\s+", (raw.get("title") or "").strip(), maxsplit=1)
    mk = raw.get("markets") or []
    if len(parts) != 2 or len(mk) != 3:
        return None
    home, away = (p.strip() for p in parts)
    slots = {}
    for m in mk:
        g = (m.get("groupItemTitle") or "").strip()
        key = "D" if g.lower().startswith("draw") else "H" if g == home else "A" if g == away else None
        try:
            yes, no = json.loads(m["clobTokenIds"])
            prices = [float(x) for x in json.loads(m["outcomePrices"])]
        except (KeyError, TypeError, ValueError):
            return None
        if key is None or key in slots or sorted(prices) != [0.0, 1.0]:
            return None
        fs = m.get("feeSchedule") or {}
        slots[key] = {"condition_id": m["conditionId"], "yes_token": yes, "no_token": no, "won": prices[0] == 1.0,
                      "fee_rate": float(fs.get("rate", 0.0)) if m.get("feesEnabled") else 0.0}
    if set(slots) != {"H", "D", "A"} or sum(slots[k]["won"] for k in "HDA") != 1:
        return None
    kick = _ts(mk[0].get("gameStartTime")) or _ts(raw.get("startTime"))
    return {"slug": raw["slug"], "home": home, "away": away, "kickoff_ts": kick, "created_ts": _ts(raw.get("startDate")),
            "outcomes": [slots[k] for k in "HDA"]}


def fetch_events(client, series_id: str):
    params = {"series_id": series_id, "closed": "true", "limit": 100}
    while True:
        d = client.get_json(GAMMA, params)
        yield from d.get("events") or []
        nxt = d.get("next_cursor")
        if not nxt or not d.get("events"):
            return
        params = {**params, "after_cursor": nxt}


def match(games: list[dict], events: list[dict], max_dt_s: int = 3 * 3600, min_sim: float = 0.6):
    """Pair each game with the Polymarket event in its league kicking off within max_dt_s whose home and away names
    both match; ambiguous or weak matches are dropped (missing stays missing)."""
    out, used = [], set()
    for g in games:
        cands = []
        for i, e in enumerate(events):
            if e["kickoff_ts"] is None or abs(e["kickoff_ts"] - g["kickoff_ts"]) > max_dt_s:
                continue
            sh, sa = sim(g["home"], e["home"]), sim(g["away"], e["away"])
            if min(sh, sa) >= min_sim:
                cands.append((sh + sa, i))
        cands.sort(reverse=True)
        if cands and (len(cands) == 1 or cands[0][0] > cands[1][0]) and cands[0][1] not in used:
            used.add(cands[0][1])
            out.append((g, events[cands[0][1]]))
    return out
