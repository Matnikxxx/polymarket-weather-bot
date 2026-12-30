# Research: Polymarket college basketball vs Elo

Generated 2026-12-30T10:37:38+00:00. 9335 resolved match-winner markets. Elo (K = 250/(n+5)^0.4, separate pools per tour or game, players or teams identified by the names Polymarket uses) from results known before each decision; decision 1 h before the scheduled start; both players need ≥ 10 earlier matches. Fills: taker trades until 5 min before the scheduled start, limit fixed at decision. Real data only.

## CBB (9335 markets, 6235 with a prediction)

Windows: `{"train": ["2025-12-06", "2026-03-06"], "validation": ["2026-03-06", "2026-11-15"], "test": ["2026-11-15", "2026-12-30"]}`.

Brier (lower is better), all: Elo 0.2037 vs Polymarket 0.1762 (n 6235); test: Elo 0.1937 vs Polymarket 0.1578 (n 1618).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 2499 | 21822.90 | 30.74 | -935.46 | -0.043 | 0.332 | 598 |
| margin 0.05 | 2189 | 19010.00 | 25.91 | -675.37 | -0.036 | 0.320 | 543 |
| margin 0.08 | 1713 | 14764.80 | 18.65 | -756.94 | -0.051 | 0.300 | 458 |
| margin 0.12 | 1185 | 9998.37 | 10.74 | -350.52 | -0.035 | 0.273 | 333 |
| margin 0.16 | 797 | 6593.32 | 6.29 | -548.51 | -0.083 | 0.242 | 260 |

Chosen margin 0.12:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 323 | 2762.17 | 59.01 | -489.40 | -0.177 | 0.297 | 169 |
| test | 468 | 3311.54 | 115.56 | -1000.57 | -0.302 | 0.231 | 403 |

## Verdict

**CBB**: Brier Elo 0.2037 vs Polymarket 0.1762; validation P&L -489.40 $ (323 trades), test -1000.57 $ (468 trades, ROI -0.302). No demonstrated edge out of sample.
