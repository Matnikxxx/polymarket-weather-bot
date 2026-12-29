"""Forecast -> bracket probabilities. Per-city, per-lead forecast error (bias, spread) is learned only from target
dates before the decision, and the true daily max is modelled as Normal(forecast + bias, sigma)."""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import math

import numpy as np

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


class Blend:
    """v2: inverse-MSE blend of several models' forecasts, weights and residual stats from earlier dates only."""

    def __init__(self, events: list[dict]):
        rows = collections.defaultdict(list)                       # (city, lead) -> [(date, obs, {model: f})]
        self.models = sorted({m for e in events for m in (e.get("fc_models") or {})})
        for e in events:
            if e.get("obs_max_c") is None or not e.get("fc_models"):
                continue
            leads = {l for m in e["fc_models"].values() for l in m}
            for l in leads:
                rows[(e["city"], int(l))].append((dt.date.fromisoformat(e["date"]), e["obs_max_c"],
                                                  {m: v.get(l) for m, v in e["fc_models"].items()}))
        self._d, self._obs, self._F = {}, {}, {}
        for k, v in rows.items():
            v.sort(key=lambda r: r[0])
            self._d[k] = [r[0] for r in v]
            self._obs[k] = np.array([r[1] for r in v])
            self._F[k] = np.array([[np.nan if r[2].get(m) is None else r[2][m] for m in self.models] for r in v])

    def stats(self, city: str, lead: int, before: dt.date, fc_now: dict) -> tuple[float, float, float, int] | None:
        k = (city, lead)
        n = bisect.bisect_left(self._d.get(k, []), before)
        if n < MIN_N:
            return None
        obs, F = self._obs[k][:n], self._F[k][:n]
        err2 = (F - obs[:, None]) ** 2
        cnt = np.sum(~np.isnan(err2), axis=0)
        mse = np.where(cnt >= MIN_N, np.nansum(err2, axis=0) / np.maximum(cnt, 1), np.nan)
        now = np.array([np.nan if fc_now.get(m) is None else fc_now[m] for m in self.models])
        w = np.where(np.isnan(mse) | np.isnan(now), 0.0, 1.0 / np.maximum(np.nan_to_num(mse, nan=1.0), 1e-6))
        if w.sum() == 0:
            return None
        forecast = float(np.dot(w, np.nan_to_num(now)) / w.sum())
        # past blends with today's weights, renormalised over the models each past day actually has
        W = np.where(np.isnan(F), 0.0, w)
        tot = W.sum(axis=1)
        ok = tot > 0
        if ok.sum() < MIN_N:
            return None
        past = (W[ok] * np.nan_to_num(F[ok])).sum(axis=1) / tot[ok]
        res = obs[ok] - past
        return forecast, float(res.mean()), max(float(res.std(ddof=1)), SIGMA_FLOOR), int(ok.sum())


def _cdf(x: float, mu: float, sigma: float) -> float:
    if x == math.inf:
        return 1.0
    if x == -math.inf:
        return 0.0
    return 0.5 * (1 + math.erf((x - mu) / (sigma * math.sqrt(2))))


def bracket_probs(forecast_c: float, bias: float, sigma: float, brackets, floor_c: float | None = None) -> list[float]:
    """Normal(forecast + bias, sigma) mass per bracket. floor_c (v2, observed max so far): the final max cannot be
    lower, so the distribution is truncated below at floor_c and renormalised."""
    mu = forecast_c + bias
    lo = lambda b: b.lo_c if hasattr(b, "lo_c") else b["lo_c"]
    hi = lambda b: b.hi_c if hasattr(b, "hi_c") else b["hi_c"]
    f = -math.inf if floor_c is None else floor_c
    p = [max(0.0, _cdf(hi(b), mu, sigma) - _cdf(max(lo(b), f), mu, sigma)) if hi(b) > f else 0.0 for b in brackets]
    s = sum(p)
    if s <= 1e-12:                                   # floor far above the forecast: all mass where the floor sits
        return [1.0 if lo(b) <= f < hi(b) else 0.0 for b in brackets]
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
