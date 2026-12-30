# Research: Polymarket NBA vs Elo

Generated 2026-12-30T01:24:06+00:00. 1942 resolved match-winner markets. Elo (K = 250/(n+5)^0.4, separate pools per tour or game, players or teams identified by the names Polymarket uses) from results known before each decision; decision 1 h before the scheduled start; both players need ≥ 10 earlier matches. Fills: taker trades until 5 min before the scheduled start, limit fixed at decision. Real data only.

## NBA (1942 markets, 1774 with a prediction)

Windows: `{"train": ["2025-11-03", "2026-04-02"], "validation": ["2026-04-02", "2026-10-14"], "test": ["2026-10-14", "2026-12-29"]}`.

Brier (lower is better), all: Elo 0.2249 vs Polymarket 0.2016 (n 1774); test: Elo 0.2367 vs Polymarket 0.2101 (n 506).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 850 | 8500.00 | 2.90 | -51.37 | -0.006 | 0.388 | 16 |
| margin 0.05 | 747 | 7470.00 | 2.73 | -124.24 | -0.017 | 0.378 | 16 |
| margin 0.08 | 592 | 5916.60 | 2.15 | -84.27 | -0.014 | 0.361 | 14 |
| margin 0.12 | 407 | 4070.00 | 1.43 | -307.76 | -0.076 | 0.322 | 15 |
| margin 0.16 | 283 | 2830.00 | 1.21 | -262.41 | -0.093 | 0.300 | 9 |

Chosen margin 0.03:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 166 | 1660.00 | 33.65 | -278.31 | -0.168 | 0.373 | 13 |
| test | 379 | 3790.00 | 75.58 | -401.23 | -0.106 | 0.467 | 34 |

## Verdict

**NBA**: Brier Elo 0.2249 vs Polymarket 0.2016; validation P&L -278.31 $ (166 trades), test -401.23 $ (379 trades, ROI -0.106). No demonstrated edge out of sample.
