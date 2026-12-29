# Research: Polymarket daily-temperature markets

Generated 2026-12-29T10:06:46+00:00 from `results/collection_summary.json`, `results/backtest.json` and `results/calibration.json`. Real data only.

## Data

Cities: seoul, hong-kong, london, shanghai, nyc, paris, wellington, tokyo. Usable events: 2135. Counts: `{"ok": 2135, "no_trades": 8, "no_station": 284}`.

Resolution check (recomputed bracket from archived METARs vs Polymarket's result): `{"wunderground": {"match": 1219, "mismatch": 26, "mismatch_rate": 0.0209}, "metar": {"match": 465, "mismatch": 4, "mismatch_rate": 0.0085}, "noaa": {"match": 420, "mismatch": 1, "mismatch_rate": 0.0024}}`.

## Is the model better than the market? (Brier score, lower is better)

| lead (days) | events | market (all) | model (all) | market (test) | model (test) |
|---|---|---|---|---|---|
| 1 | 729 | 0.5221 | 0.7914 | 0.4136 | 0.8262 |
| 2 | 521 | 0.6958 | 0.8245 | 0.6105 | 0.8122 |
| 3 | 196 | 0.7048 | 0.7954 | 0.4747 | 0.8492 |

Lead 3 = decision at noon two days before, lead 2 = the day before, lead 1 = noon on the day.

## Market calibration (last YES price before noon the day before vs outcome)

| price bin | n | mean price | won |
|---|---|---|---|
| 0.0–0.1 | 3935 | 0.017 | 0.011 |
| 0.1–0.2 | 618 | 0.145 | 0.139 |
| 0.2–0.3 | 497 | 0.247 | 0.229 |
| 0.3–0.4 | 450 | 0.345 | 0.353 |
| 0.4–0.5 | 181 | 0.432 | 0.475 |
| 0.5–0.6 | 22 | 0.531 | 0.591 |
| 0.6–0.7 | 13 | 0.637 | 0.538 |
| 0.7–0.8 | 6 | 0.732 | 0.833 |
| 0.8–0.9 | 3 | 0.831 | 0.333 |
| 0.9–1.0 | 6 | 0.955 | 1.000 |

## Backtest

Windows: `{"train": ["2025-12-30", "2026-07-24"], "validation": ["2026-07-25", "2026-10-10"], "test": ["2026-10-11", "2026-12-28"]}`. Margin chosen on train: **0.03**. Stake $10 per position, taker fills only, fees included.

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 4613 | 30529.29 | 165.39 | 779.02 | 0.026 | 0.359 | 3285 |
| margin 0.05 | 3992 | 26935.47 | 148.77 | -1338.63 | -0.050 | 0.357 | 2524 |
| margin 0.08 | 3239 | 22543.76 | 125.95 | -2021.24 | -0.090 | 0.357 | 1727 |
| margin 0.12 | 2313 | 16818.24 | 93.17 | -2160.34 | -0.128 | 0.367 | 1028 |

Chosen margin, out of sample:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 2461 | 16685.50 | 89.93 | -1245.93 | -0.075 | 0.359 | 2207 |
| test | 2035 | 12775.16 | 58.43 | 292.58 | 0.023 | 0.340 | 2490 |

Test window by city:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| london | 313 | 1773.52 | 8.97 | -338.34 | -0.191 | 0.256 | – |
| nyc | 275 | 1792.27 | 7.36 | -260.28 | -0.145 | 0.367 | – |
| paris | 336 | 2229.96 | 10.28 | 351.16 | 0.157 | 0.348 | – |
| seoul | 292 | 2031.17 | 7.41 | 271.92 | 0.134 | 0.442 | – |
| shanghai | 309 | 1726.50 | 9.22 | -158.53 | -0.092 | 0.239 | – |
| tokyo | 285 | 1748.44 | 7.92 | 199.67 | 0.114 | 0.365 | – |
| wellington | 225 | 1473.32 | 7.26 | 226.97 | 0.154 | 0.382 | – |

Test window by decision day (k = days before the target date):

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| 0 | 958 | 5497.89 | 29.61 | -262.82 | -0.048 | 0.216 | – |
| 1 | 818 | 5447.35 | 22.46 | 439.72 | 0.081 | 0.445 | – |
| 2 | 259 | 1829.92 | 6.36 | 115.69 | 0.063 | 0.463 | – |

Walk-forward (margin chosen on all prior months):

| month | margin | trades | P&L $ | ROI |
|---|---|---|---|---|
| 2026-01 | 0.03 | 0 | 0 | – |
| 2026-02 | 0.03 | 0 | 0 | – |
| 2026-03 | 0.03 | 399 | -292.48 | -0.113 |
| 2026-04 | 0.05 | 926 | -340.37 | -0.055 |
| 2026-05 | 0.05 | 949 | -690.59 | -0.108 |
| 2026-06 | 0.05 | 1015 | -122.70 | -0.018 |
| 2026-07 | 0.05 | 993 | -214.45 | -0.032 |
| 2026-08 | 0.03 | 1054 | -672.94 | -0.093 |
| 2026-09 | 0.03 | 889 | -759.71 | -0.128 |
| 2026-10 | 0.03 | 849 | 269.60 | 0.052 |
| 2026-11 | 0.03 | 739 | -124.92 | -0.026 |
| 2026-12 | 0.03 | 709 | 493.25 | 0.112 |

## Verdict

Test window: 2035 trades, P&L 292.58 $ on 12775.16 $ staked (ROI 0.023); validation P&L -1245.93 $; walk-forward positive in 2 of 10 months with trades. By these rules there is no demonstrated edge out of sample.
