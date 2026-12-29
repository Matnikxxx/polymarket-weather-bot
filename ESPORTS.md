# Research: Polymarket esports vs Elo

Generated 2026-12-29T23:27:03+00:00. 29398 resolved match-winner markets. Elo (K = 250/(n+5)^0.4, separate pools per tour or game, players or teams identified by the names Polymarket uses) from results known before each decision; decision 1 h before the scheduled start; both players need ≥ 10 earlier matches. Fills: taker trades until 5 min before the scheduled start, limit fixed at decision. Real data only.

## CODMW (393 markets, 203 with a prediction)

Windows: `{"train": ["2026-02-14", "2026-05-10"], "validation": ["2026-05-10", "2026-06-26"], "test": ["2026-06-26", "2026-12-13"]}`.

Brier (lower is better), all: Elo 0.2184 vs Polymarket 0.2001 (n 203); test: Elo 0.2311 vs Polymarket 0.2137 (n 46).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 65 | 637.90 | 2.79 | -132.28 | -0.207 | 0.308 | 9 |
| margin 0.05 | 48 | 477.34 | 2.15 | -90.82 | -0.190 | 0.229 | 6 |
| margin 0.08 | 29 | 286.72 | 1.29 | 19.91 | 0.069 | 0.241 | 3 |
| margin 0.12 | 16 | 160.00 | 0.20 | -63.43 | -0.396 | 0.188 | 2 |
| margin 0.16 | 13 | 122.35 | 0.20 | -25.78 | -0.211 | 0.231 | 0 |

Chosen margin 0.08:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 11 | 110.00 | 1.89 | -19.83 | -0.180 | 0.455 | 5 |
| test | 12 | 118.69 | 2.93 | -66.40 | -0.559 | 0.167 | 7 |

## CS2 (13501 markets, 6996 with a prediction)

Windows: `{"train": ["2025-11-01", "2026-06-22"], "validation": ["2026-06-22", "2026-09-25"], "test": ["2026-09-25", "2026-12-29"]}`.

Brier (lower is better), all: Elo 0.2311 vs Polymarket 0.2098 (n 6996); test: Elo 0.2254 vs Polymarket 0.2082 (n 2058).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 2165 | 20113.47 | 192.46 | -429.32 | -0.021 | 0.419 | 436 |
| margin 0.05 | 1861 | 17328.74 | 168.34 | -257.12 | -0.015 | 0.414 | 376 |
| margin 0.08 | 1467 | 13622.86 | 136.30 | -280.81 | -0.021 | 0.399 | 316 |
| margin 0.12 | 1018 | 9499.25 | 96.69 | -344.72 | -0.036 | 0.374 | 266 |
| margin 0.16 | 719 | 6704.36 | 68.74 | 74.04 | 0.011 | 0.367 | 177 |

Chosen margin 0.16:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 336 | 3205.43 | 98.21 | -663.92 | -0.207 | 0.298 | 86 |
| test | 318 | 2971.51 | 98.08 | -46.73 | -0.016 | 0.333 | 107 |

## DOTA2 (3634 markets, 1830 with a prediction)

Windows: `{"train": ["2025-11-10", "2026-06-15"], "validation": ["2026-06-15", "2026-09-27"], "test": ["2026-09-27", "2026-12-29"]}`.

Brier (lower is better), all: Elo 0.2183 vs Polymarket 0.1948 (n 1830); test: Elo 0.2161 vs Polymarket 0.1916 (n 541).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 705 | 6735.80 | 47.34 | -167.31 | -0.025 | 0.445 | 87 |
| margin 0.05 | 600 | 5702.28 | 41.46 | -91.16 | -0.016 | 0.438 | 88 |
| margin 0.08 | 447 | 4198.65 | 31.99 | -250.18 | -0.060 | 0.412 | 76 |
| margin 0.12 | 278 | 2570.04 | 20.27 | -261.23 | -0.102 | 0.363 | 62 |
| margin 0.16 | 173 | 1545.87 | 12.25 | -138.46 | -0.090 | 0.341 | 45 |

Chosen margin 0.05:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 196 | 1871.70 | 50.93 | -328.27 | -0.175 | 0.357 | 33 |
| test | 288 | 2647.72 | 86.42 | -320.78 | -0.121 | 0.299 | 65 |

## HOK (1253 markets, 499 with a prediction)

Windows: `{"train": ["2026-02-07", "2026-07-24"], "validation": ["2026-07-24", "2026-09-19"], "test": ["2026-09-19", "2026-12-26"]}`.

Brier (lower is better), all: Elo 0.2268 vs Polymarket 0.2360 (n 499); test: Elo 0.2225 vs Polymarket 0.2301 (n 90).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 101 | 810.44 | 8.67 | 190.49 | 0.235 | 0.564 | 129 |
| margin 0.05 | 83 | 671.35 | 7.73 | 151.73 | 0.226 | 0.554 | 121 |
| margin 0.08 | 64 | 514.35 | 6.74 | 126.78 | 0.246 | 0.500 | 105 |
| margin 0.12 | 45 | 351.59 | 4.69 | 90.37 | 0.257 | 0.489 | 78 |
| margin 0.16 | 26 | 211.78 | 3.54 | 69.57 | 0.328 | 0.500 | 66 |

Chosen margin 0.03:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 52 | 434.90 | 10.81 | -1.25 | -0.003 | 0.481 | 68 |
| test | 24 | 212.64 | 5.46 | 98.52 | 0.463 | 0.625 | 46 |

## LOL (3556 markets, 1905 with a prediction)

Windows: `{"train": ["2025-12-14", "2026-06-10"], "validation": ["2026-06-10", "2026-08-26"], "test": ["2026-08-26", "2026-12-05"]}`.

Brier (lower is better), all: Elo 0.2207 vs Polymarket 0.1901 (n 1905); test: Elo 0.2300 vs Polymarket 0.1822 (n 416).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 546 | 5381.16 | 67.04 | -313.48 | -0.058 | 0.390 | 53 |
| margin 0.05 | 441 | 4320.20 | 51.63 | -404.28 | -0.094 | 0.365 | 52 |
| margin 0.08 | 331 | 3267.12 | 38.98 | -374.72 | -0.115 | 0.329 | 36 |
| margin 0.12 | 227 | 2241.67 | 25.64 | -317.21 | -0.142 | 0.278 | 19 |
| margin 0.16 | 145 | 1429.67 | 15.76 | -56.34 | -0.039 | 0.262 | 19 |

Chosen margin 0.16:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 157 | 1531.21 | 44.01 | -78.44 | -0.051 | 0.338 | 16 |
| test | 165 | 1612.25 | 60.53 | 43.64 | 0.027 | 0.261 | 18 |

## MLBB (1099 markets, 396 with a prediction)

Windows: `{"train": ["2026-01-22", "2026-08-04"], "validation": ["2026-08-04", "2026-10-04"], "test": ["2026-10-04", "2026-12-18"]}`.

Brier (lower is better), all: Elo 0.2045 vs Polymarket 0.1920 (n 396); test: Elo 0.2125 vs Polymarket 0.1939 (n 79).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 63 | 438.77 | 7.14 | -14.03 | -0.032 | 0.397 | 68 |
| margin 0.05 | 55 | 386.02 | 6.39 | -10.52 | -0.027 | 0.400 | 52 |
| margin 0.08 | 35 | 249.67 | 4.58 | 24.58 | 0.098 | 0.400 | 45 |
| margin 0.12 | 22 | 136.26 | 2.78 | 59.84 | 0.439 | 0.364 | 29 |
| margin 0.16 | 11 | 58.89 | 1.28 | 57.37 | 0.974 | 0.455 | 16 |

Chosen margin 0.12:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 11 | 72.79 | 1.55 | 27.19 | 0.374 | 0.818 | 25 |
| test | 7 | 64.56 | 1.73 | -23.04 | -0.357 | 0.286 | 14 |

## OW (663 markets, 180 with a prediction)

Windows: `{"train": ["2026-04-10", "2026-08-02"], "validation": ["2026-08-02", "2026-10-23"], "test": ["2026-10-23", "2026-12-06"]}`.

Brier (lower is better), all: Elo 0.1737 vs Polymarket 0.1371 (n 180); test: Elo 0.1877 vs Polymarket 0.1540 (n 57).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 26 | 155.45 | 2.60 | -15.75 | -0.101 | 0.308 | 45 |
| margin 0.05 | 20 | 100.81 | 2.00 | -27.63 | -0.274 | 0.200 | 41 |
| margin 0.08 | 20 | 100.81 | 2.00 | -27.63 | -0.274 | 0.200 | 30 |
| margin 0.12 | 15 | 58.44 | 1.39 | -6.15 | -0.105 | 0.200 | 25 |
| margin 0.16 | 13 | 35.79 | 0.99 | -17.18 | -0.480 | 0.077 | 20 |

Chosen margin 0.12:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 8 | 50.76 | 1.92 | -37.05 | -0.730 | 0.125 | 5 |
| test | 13 | 73.67 | 2.69 | -38.41 | -0.521 | 0.154 | 18 |

## R6SIEGE (1211 markets, 507 with a prediction)

Windows: `{"train": ["2026-02-15", "2026-08-08"], "validation": ["2026-08-08", "2026-09-30"], "test": ["2026-09-30", "2026-12-26"]}`.

Brier (lower is better), all: Elo 0.2237 vs Polymarket 0.2024 (n 507); test: Elo 0.2232 vs Polymarket 0.1806 (n 118).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 109 | 910.28 | 16.21 | 15.72 | 0.017 | 0.459 | 63 |
| margin 0.05 | 93 | 769.63 | 14.09 | -8.75 | -0.011 | 0.419 | 60 |
| margin 0.08 | 68 | 560.53 | 10.56 | -52.64 | -0.094 | 0.368 | 45 |
| margin 0.12 | 43 | 351.56 | 7.39 | 16.15 | 0.046 | 0.326 | 31 |
| margin 0.16 | 23 | 191.35 | 4.55 | -1.75 | -0.009 | 0.261 | 21 |

Chosen margin 0.12:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 31 | 250.74 | 6.05 | -55.22 | -0.220 | 0.484 | 24 |
| test | 23 | 215.54 | 6.97 | -104.87 | -0.487 | 0.261 | 14 |

## VAL (3137 markets, 1131 with a prediction)

Windows: `{"train": ["2026-01-26", "2026-07-05"], "validation": ["2026-07-05", "2026-09-17"], "test": ["2026-09-17", "2026-12-27"]}`.

Brier (lower is better), all: Elo 0.2464 vs Polymarket 0.2140 (n 1131); test: Elo 0.2700 vs Polymarket 0.2119 (n 220).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 383 | 3637.43 | 50.10 | -448.16 | -0.123 | 0.441 | 71 |
| margin 0.05 | 323 | 3055.09 | 42.59 | -408.05 | -0.134 | 0.424 | 57 |
| margin 0.08 | 242 | 2282.61 | 32.42 | -448.83 | -0.197 | 0.376 | 54 |
| margin 0.12 | 157 | 1485.35 | 21.62 | -289.71 | -0.195 | 0.357 | 34 |
| margin 0.16 | 97 | 928.58 | 13.19 | -281.19 | -0.303 | 0.299 | 24 |

Chosen margin 0.16:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 64 | 631.00 | 17.61 | -5.44 | -0.009 | 0.438 | 13 |
| test | 77 | 754.06 | 22.17 | -182.05 | -0.241 | 0.338 | 10 |

## Verdict

**CODMW**: Brier Elo 0.2184 vs Polymarket 0.2001; validation P&L -19.83 $ (11 trades), test -66.40 $ (12 trades, ROI -0.559). No demonstrated edge out of sample.
**CS2**: Brier Elo 0.2311 vs Polymarket 0.2098; validation P&L -663.92 $ (336 trades), test -46.73 $ (318 trades, ROI -0.016). No demonstrated edge out of sample.
**DOTA2**: Brier Elo 0.2183 vs Polymarket 0.1948; validation P&L -328.27 $ (196 trades), test -320.78 $ (288 trades, ROI -0.121). No demonstrated edge out of sample.
**HOK**: Brier Elo 0.2268 vs Polymarket 0.2360; validation P&L -1.25 $ (52 trades), test 98.52 $ (24 trades, ROI 0.463). No demonstrated edge out of sample.
**LOL**: Brier Elo 0.2207 vs Polymarket 0.1901; validation P&L -78.44 $ (157 trades), test 43.64 $ (165 trades, ROI 0.027). No demonstrated edge out of sample.
**MLBB**: Brier Elo 0.2045 vs Polymarket 0.1920; validation P&L 27.19 $ (11 trades), test -23.04 $ (7 trades, ROI -0.357). No demonstrated edge out of sample.
**OW**: Brier Elo 0.1737 vs Polymarket 0.1371; validation P&L -37.05 $ (8 trades), test -38.41 $ (13 trades, ROI -0.521). No demonstrated edge out of sample.
**R6SIEGE**: Brier Elo 0.2237 vs Polymarket 0.2024; validation P&L -55.22 $ (31 trades), test -104.87 $ (23 trades, ROI -0.487). No demonstrated edge out of sample.
**VAL**: Brier Elo 0.2464 vs Polymarket 0.2140; validation P&L -5.44 $ (64 trades), test -182.05 $ (77 trades, ROI -0.241). No demonstrated edge out of sample.
## Honor of Kings: the one exception (exploratory)

HOK is the only title, here or in tennis, where Elo beat Polymarket's pre-match price (Brier 0.2268 vs 0.2360,
test 0.2225 vs 0.2301). The pre-registered split gave train +23.5% (101 trades), validation −0.3% (52), test +46%
(24): not a pass. Over all 499 predicted matches at margin 0.03: 177 trades, ROI +19.7% (bootstrap 95% CI
+0.6% to +40.7%), 7 of 9 months positive, +8.1% without the five best trades. The Brier difference's 95% CI
(−0.007 to +0.026) includes zero. Markets are tiny (median volume $547; median 9 trades before the decision), so
$10 per match is roughly the ceiling. With 12 tours and titles tested, one result this size is plausibly chance. It is
a candidate for a forward paper test, not a demonstrated edge.
