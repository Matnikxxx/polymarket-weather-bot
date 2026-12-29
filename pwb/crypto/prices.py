"""Binance BTCUSDT 1-second closes from data.binance.vision daily files (public, no key)."""
from __future__ import annotations

import datetime as dt
import io
import os
import zipfile

import numpy as np
import requests

URL = "https://data.binance.vision/data/spot/daily/klines/{sym}/1s/{sym}-1s-{d}.zip"


def parse_day(text: str, day0: int) -> np.ndarray:
    """86,400 closes; second i is the close of [day0 + i, day0 + i + 1). Missing seconds carry the last close."""
    out = np.full(86400, np.nan)
    for line in text.splitlines():
        if not line or not line[0].isdigit():
            continue
        f = line.split(",")
        t = int(f[0])
        t = t // 1_000_000 if t > 10**14 else t // 1000          # microseconds (2025+) or milliseconds
        i = t - day0
        if 0 <= i < 86400:
            out[i] = float(f[4])
    first = np.flatnonzero(~np.isnan(out))
    if len(first) == 0:
        raise ValueError("empty day")
    out[: first[0]] = out[first[0]]
    for i in range(1, 86400):
        if np.isnan(out[i]):
            out[i] = out[i - 1]
    return out


def load_day(d: dt.date, sym: str = "BTCUSDT", cache_dir: str = "data/raw/binance") -> np.ndarray:
    os.makedirs(cache_dir, exist_ok=True)
    path = os.path.join(cache_dir, f"{sym}-{d}.npy")
    if os.path.exists(path):
        return np.load(path)
    r = requests.get(URL.format(sym=sym, d=d.isoformat()), timeout=120)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        text = z.read(z.namelist()[0]).decode()
    day0 = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
    arr = parse_day(text, day0)
    np.save(path, arr)
    return arr


class Series:
    def __init__(self, t0: int, closes: np.ndarray):
        self.t0, self.c = t0, closes

    @classmethod
    def load(cls, a: dt.date, b: dt.date, **kw) -> "Series":
        days = [a + dt.timedelta(i) for i in range((b - a).days + 1)]
        t0 = int(dt.datetime(a.year, a.month, a.day, tzinfo=dt.timezone.utc).timestamp())
        return cls(t0, np.concatenate([load_day(d, **kw) for d in days]))

    def at(self, t: int):
        """Last close known at time t (the second [t-1, t))."""
        i = t - 1 - self.t0
        return float(self.c[i]) if 0 <= i < len(self.c) else None

    def twap(self, a: int, b: int):
        i, j = a - self.t0, b - self.t0
        return float(self.c[i:j].mean()) if 0 <= i < j <= len(self.c) else None

    def sigma(self, t: int, lookback: int = 3600):
        """Std of 1-second log returns over [t - lookback, t)."""
        i, j = t - lookback - self.t0, t - self.t0
        if i < 1 or j > len(self.c):
            return None
        r = np.diff(np.log(self.c[i - 1:j]))
        return float(r.std())
