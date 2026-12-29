"""Fair probability of 'Up' from the Binance price path, and a taker fill model on Polymarket trades."""
from __future__ import annotations

import math

TWAP_S = 60


def fair_up(price: float, start: float, sigma_s: float, secs_left: float) -> float:
    """P(end TWAP >= start TWAP) for a driftless log-random walk. The end is a 60 s average, which removes about
    two thirds of the variance of its last 60 seconds."""
    eff = max(secs_left - TWAP_S + TWAP_S / 3, 1.0) if secs_left > TWAP_S else max(secs_left / 3, 1.0)
    z = math.log(price / start) / (max(sigma_s, 1e-9) * math.sqrt(eff))
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def fill(trades, side: str, t: int, latency: int, window: int, max_price: float, usd: float):
    """Paper taker buy placed at t + latency with a limit fixed at t. Up: taker buys of Up at <= limit. Down: taker
    sells of Up at x mean Down was offered at 1 - x (complementary order books). trades: [ts, +1 buy/-1 sell, price, size]."""
    shares = spent = 0.0
    for ts, s, p, size in trades:
        if ts < t + latency:
            continue
        if ts >= t + latency + window or spent >= usd - 1e-9:
            break
        if side == "UP" and s == 1:
            price = p
        elif side == "DOWN" and s == -1:
            price = 1 - p
        else:
            continue
        if price > max_price or price <= 0:
            continue
        q = min(size, (usd - spent) / price)
        shares += q
        spent += q * price
    return (shares, spent / shares) if shares > 0 else None
