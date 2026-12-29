# Research: Polymarket tennis vs Elo

Generated 2026-12-29T19:16:46+00:00. 56193 resolved match-winner markets. Elo (K = 250/(n+5)^0.4, separate pools per tour, players identified by the names Polymarket uses) from results known before each decision; decision 1 h before the scheduled start; both players need ≥ 10 earlier matches. Fills: taker trades until 5 min before the scheduled start, limit fixed at decision. Real data only.

## ATP (12975 markets, 5490 with a prediction)

Windows: `{"train": ["2025-11-02", "2026-07-20"], "validation": ["2026-07-20", "2026-10-05"], "test": ["2026-10-05", "2026-12-20"]}`.

Brier (lower is better), all: Elo 0.2481 vs Polymarket 0.2174 (n 5490); test: Elo 0.2421 vs Polymarket 0.2182 (n 2046).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 1220 | 11475.06 | 191.84 | 104.70 | 0.009 | 0.413 | 117 |
| margin 0.05 | 1084 | 10258.54 | 171.73 | -316.23 | -0.031 | 0.400 | 121 |
| margin 0.08 | 902 | 8504.33 | 146.18 | -334.18 | -0.039 | 0.384 | 97 |
| margin 0.12 | 705 | 6671.77 | 116.92 | -186.76 | -0.028 | 0.372 | 81 |
| margin 0.16 | 558 | 5248.93 | 94.46 | -32.56 | -0.006 | 0.362 | 50 |

Chosen margin 0.03:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 1347 | 12537.63 | 355.20 | -982.38 | -0.078 | 0.420 | 270 |
| test | 1353 | 12182.77 | 349.38 | -705.83 | -0.058 | 0.419 | 368 |

## WTA (5894 markets, 2023 with a prediction)

Windows: `{"train": ["2026-01-06", "2026-07-29"], "validation": ["2026-07-29", "2026-10-05"], "test": ["2026-10-05", "2026-12-20"]}`.

Brier (lower is better), all: Elo 0.2389 vs Polymarket 0.2140 (n 2023); test: Elo 0.2398 vs Polymarket 0.2256 (n 584).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 572 | 5452.94 | 89.83 | 196.25 | 0.036 | 0.421 | 43 |
| margin 0.05 | 511 | 4869.78 | 80.52 | 327.00 | 0.067 | 0.423 | 35 |
| margin 0.08 | 425 | 4057.44 | 67.99 | 193.59 | 0.048 | 0.421 | 44 |
| margin 0.12 | 315 | 3022.44 | 51.89 | 98.60 | 0.033 | 0.410 | 37 |
| margin 0.16 | 217 | 2097.82 | 36.75 | 66.72 | 0.032 | 0.392 | 33 |

Chosen margin 0.05:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 483 | 4514.80 | 135.84 | -482.31 | -0.107 | 0.379 | 74 |
| test | 343 | 3239.05 | 93.83 | 357.03 | 0.110 | 0.443 | 73 |

## ITF (37324 markets, 6083 with a prediction)

Windows: `{"train": ["2026-06-10", "2026-09-28"], "validation": ["2026-09-28", "2026-11-13"], "test": ["2026-11-13", "2026-12-29"]}`.

Brier (lower is better), all: Elo 0.2248 vs Polymarket 0.1942 (n 6083); test: Elo 0.2148 vs Polymarket 0.1818 (n 2155).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 349 | 2483.29 | 68.41 | -194.22 | -0.078 | 0.413 | 985 |
| margin 0.05 | 310 | 2225.96 | 62.84 | -224.14 | -0.101 | 0.387 | 890 |
| margin 0.08 | 252 | 1800.83 | 52.91 | -104.87 | -0.058 | 0.373 | 739 |
| margin 0.12 | 181 | 1329.34 | 40.68 | -119.87 | -0.090 | 0.326 | 560 |
| margin 0.16 | 129 | 950.75 | 29.81 | 0.49 | 0.001 | 0.349 | 414 |

Chosen margin 0.16:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 145 | 978.66 | 33.36 | 83.16 | 0.085 | 0.352 | 809 |
| test | 234 | 1460.04 | 50.36 | -114.25 | -0.078 | 0.256 | 626 |

## Verdict

**ATP**: Brier Elo 0.2481 vs Polymarket 0.2174; validation P&L -982.38 $ (1347 trades), test -705.83 $ (1353 trades, ROI -0.058). No demonstrated edge out of sample.
**WTA**: Brier Elo 0.2389 vs Polymarket 0.2140; validation P&L -482.31 $ (483 trades), test 357.03 $ (343 trades, ROI 0.110). No demonstrated edge out of sample.
**ITF**: Brier Elo 0.2248 vs Polymarket 0.1942; validation P&L 83.16 $ (145 trades), test -114.25 $ (234 trades, ROI -0.078). No demonstrated edge out of sample.
## Exploratory: are pre-match prices biased?

Favourite's last traded price one hour before the scheduled start vs how often the favourite won (won rate minus
price), first and second half of each tour's matches by date. Every bucket is within about ±4 points, and the signs
do not repeat between halves (e.g. ITF favourites at 0.6–0.7: −0.003 then −0.022; 0.9–0.97: +0.015 then +0.006).
These are last-trade prices, before spread and fees. No stable bias to trade.

| tour | n | 0.5–0.6 | 0.6–0.7 | 0.7–0.8 | 0.8–0.9 | 0.9–0.97 |
|---|---|---|---|---|---|---|
| ATP | 12,600 | −0.001 / −0.003 | +0.026 / −0.006 | +0.013 / +0.012 | +0.008 / +0.002 | −0.019 / +0.012 |
| WTA | 5,676 | −0.016 / +0.010 | +0.010 / −0.027 | +0.004 / −0.001 | +0.022 / +0.017 | −0.041 / +0.039 |
| ITF | 21,951 | −0.003 / +0.016 | −0.003 / −0.022 | −0.003 / +0.011 | +0.003 / +0.007 | +0.015 / +0.006 |
