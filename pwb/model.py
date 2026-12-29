"""Forecast -> bracket probabilities. Per-city, per-lead forecast error (bias, spread) is learned only from target
dates before the decision, and the true daily max is modelled as Normal(forecast + bias, sigma)."""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import math

MIN_N = 30
SIGMA_FLOOR = 0.5


class ErrorStats:
    def __init__(self, events: list[dict]):
        self._by = collections.defaultdict(list)          # (city, lead) -> sorted [(date, error)]
        for e in events:
            if e.get("obs_max_c") is None:
                continue
            for lead, f in (e.get("forecasts") or {}).items():
                if f is not None:
                    self._by[(e["city"], int(lead))].append((dt.date.fromisoformat(e["date"]), e["obs_max_c"] - f))
        for v in self._by.values():
            v.sort()
        self._dates = {k: [d for d, _ in v] for k, v in self._by.items()}

    def stats(self, city: str, lead: int, before: dt.date) -> tuple[float, float, int] | None:
        k = (city, lead)
        n = bisect.bisect_left(self._dates.get(k, []), before)
        if n < MIN_N:
            return None
        errs = [x for _, x in self._by[k][:n]]
        bias = sum(errs) / n
        sigma = math.sqrt(sum((x - bias) ** 2 for x in errs) / (n - 1))
        return bias, max(sigma, SIGMA_FLOOR), n


def _cdf(x: float, mu: float, sigma: float) -> float:
    if x == math.inf:
        return 1.0
    if x == -math.inf:
        return 0.0
    return 0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2))))


def bracket_probs(forecast_c: float, bias: float, sigma: float, brackets) -> list[float]:
    mu = forecast_c + bias
    lo = lambda b: b.lo_c if hasattr(b, "lo_c") else b["lo_c"]
    hi = lambda b: b.hi_c if hasattr(b, "hi_c") else b["hi_c"]
    p = [_cdf(hi(b), mu, sigma) - _cdf(lo(b), mu, sigma) for b in brackets]
    s = sum(p)
    return [x / s for x in p]


def brier(probs: list[float], won_idx: int) -> float:
    return sum((p - (i == won_idx)) ** 2 for i, p in enumerate(probs))


def calibration(pairs: list[tuple[float, bool]], bins: int = 10) -> list[dict]:
    out = []
    for i in range(bins):
        lo, hi = i / bins, (i + 1) / bins
        sel = [(p, y) for p, y in pairs if lo <= p < hi or (i == bins - 1 and p == 1.0)]
        if sel:
            out.append({"bin_lo": lo, "bin_hi": hi, "n": len(sel), "mean_p": sum(p for p, _ in sel) / len(sel),
                        "freq": sum(y for _, y in sel) / len(sel)})
    return out
