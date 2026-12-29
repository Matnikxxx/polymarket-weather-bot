# Research: Polymarket daily-temperature markets

Generated 2026-12-29T10:10:18+00:00 from `results/collection_summary.json`, `results/backtest.json` and `results/calibration.json`. Real data only.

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
| margin 0.03 | 4729 | 30930.37 | 167.01 | 708.30 | 0.023 | 0.359 | 3519 |
| margin 0.05 | 4091 | 27420.32 | 150.83 | -1386.78 | -0.051 | 0.358 | 2732 |
| margin 0.08 | 3311 | 22791.79 | 127.00 | -1890.59 | -0.083 | 0.358 | 1895 |
| margin 0.12 | 2410 | 17257.95 | 95.55 | -2137.67 | -0.124 | 0.365 | 1176 |

Chosen margin, out of sample:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 2516 | 16948.55 | 91.42 | -1127.17 | -0.067 | 0.361 | 2302 |
| test | 2082 | 12959.49 | 59.06 | 518.21 | 0.040 | 0.342 | 2588 |

Test window by city:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| london | 319 | 1803.81 | 9.07 | -325.47 | -0.180 | 0.260 | – |
| nyc | 279 | 1809.54 | 7.37 | -243.44 | -0.135 | 0.373 | – |
| paris | 340 | 2237.08 | 10.28 | 381.83 | 0.171 | 0.350 | – |
| seoul | 295 | 2046.69 | 7.44 | 276.38 | 0.135 | 0.447 | – |
| shanghai | 318 | 1759.98 | 9.44 | -34.12 | -0.019 | 0.239 | – |
| tokyo | 297 | 1777.49 | 7.98 | 166.55 | 0.094 | 0.360 | – |
| wellington | 234 | 1524.89 | 7.48 | 296.48 | 0.194 | 0.393 | – |

Test window by decision day (k = days before the target date):

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| 0 | 995 | 5635.78 | 30.20 | -61.17 | -0.011 | 0.222 | – |
| 1 | 826 | 5474.85 | 22.46 | 458.30 | 0.084 | 0.448 | – |
| 2 | 261 | 1848.86 | 6.40 | 121.07 | 0.065 | 0.467 | – |

Walk-forward (margin chosen on all prior months):

| month | margin | trades | P&L $ | ROI |
|---|---|---|---|---|
| 2026-01 | 0.03 | 0 | 0 | – |
| 2026-02 | 0.03 | 0 | 0 | – |
| 2026-03 | 0.03 | 415 | -276.45 | -0.105 |
| 2026-04 | 0.08 | 756 | -828.14 | -0.161 |
| 2026-05 | 0.05 | 968 | -603.26 | -0.093 |
| 2026-06 | 0.05 | 1032 | -141.81 | -0.020 |
| 2026-07 | 0.05 | 1022 | -264.29 | -0.038 |
| 2026-08 | 0.03 | 1077 | -727.64 | -0.099 |
| 2026-09 | 0.03 | 910 | -587.25 | -0.098 |
| 2026-10 | 0.03 | 872 | 444.28 | 0.083 |
| 2026-11 | 0.03 | 759 | -162.27 | -0.033 |
| 2026-12 | 0.03 | 720 | 585.93 | 0.132 |

## Verdict

Test window: 2082 trades, P&L 518.21 $ on 12959.49 $ staked (ROI 0.040); validation P&L -1127.17 $; walk-forward positive in 2 of 10 months with trades. By these rules there is no demonstrated edge out of sample.
