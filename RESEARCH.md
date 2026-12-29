# Research: Polymarket daily-temperature markets

Generated 2026-12-29T11:06:12+00:00 from `results/collection_summary.json`, `results/backtest*.json` and `results/calibration.json`. Real data only.

Models: **v1** = one forecast (Open-Meteo default) with per-city error stats; **v2** = inverse-MSE blend of 8 weather models plus, on the day, the observed max so far as a hard floor.

## Data

Cities: seoul, hong-kong, london, shanghai, nyc, paris, wellington, tokyo. Usable events: 2135. Counts: `{"ok": 2135, "no_trades": 8, "no_station": 284}`.

Resolution check (recomputed bracket from archived observations vs Polymarket's result): `{"wunderground": {"match": 1219, "mismatch": 26, "mismatch_rate": 0.0209}, "metar": {"match": 465, "mismatch": 4, "mismatch_rate": 0.0085}, "noaa": {"match": 420, "mismatch": 1, "mismatch_rate": 0.0024}}`.

## Are the models better than the market? (Brier score, lower is better; same events for all)

| lead (days) | window | events | market | v1 | v2 |
|---|---|---|---|---|---|
| 1 | all | 729 | 0.5221 | 0.7914 | 0.7137 |
| 2 | all | 521 | 0.6958 | 0.8245 | 0.7632 |
| 3 | all | 196 | 0.7048 | 0.7954 | 0.7691 |
| 1 | validation | 108 | 0.5040 | 0.7452 | 0.6995 |
| 2 | validation | 47 | 0.6734 | 0.7969 | 0.7570 |
| 3 | validation | 5 | 0.6054 | 0.8090 | 0.7580 |
| 1 | test | 62 | 0.4136 | 0.8262 | 0.7167 |
| 2 | test | 23 | 0.6105 | 0.8122 | 0.7691 |
| 3 | test | 4 | 0.4747 | 0.8492 | 0.7512 |

Lead 3 = decision at noon two days before, lead 2 = the day before, lead 1 = noon on the day.

## Calibration (noon the day before: price or probability vs how often the bracket won)

| bin | market n | market mean | market won | v1 n | v1 mean | v1 won | v2 n | v2 mean | v2 won |
|---|---|---|---|---|---|---|---|---|---|
| 0.0–0.1 | 3992 | 0.017 | 0.012 | 3476 | 0.028 | 0.026 | 3682 | 0.019 | 0.016 |
| 0.1–0.2 | 628 | 0.149 | 0.153 | 1530 | 0.148 | 0.154 | 935 | 0.151 | 0.143 |
| 0.2–0.3 | 517 | 0.251 | 0.242 | 605 | 0.241 | 0.264 | 856 | 0.250 | 0.272 |
| 0.3–0.4 | 428 | 0.345 | 0.376 | 85 | 0.343 | 0.282 | 227 | 0.332 | 0.344 |
| 0.4–0.5 | 124 | 0.434 | 0.508 | 14 | 0.444 | 0.143 | 16 | 0.442 | 0.375 |
| 0.5–0.6 | 16 | 0.538 | 0.625 | 8 | 0.562 | 0.250 | 3 | 0.522 | 0.333 |
| 0.6–0.7 | 15 | 0.643 | 0.600 | 3 | 0.650 | 0.333 | 2 | 0.660 | 0.000 |
| 0.7–0.8 | 3 | 0.763 | 0.667 | 1 | 0.704 | 0.000 | 5 | 0.757 | 1.000 |
| 0.8–0.9 | 3 | 0.858 | 0.667 | 4 | 0.858 | 0.750 | 2 | 0.866 | 0.500 |
| 0.9–1.0 | 5 | 0.949 | 1.000 | 5 | 0.969 | 0.600 | 3 | 0.990 | 1.000 |

## Backtests

### v1

Windows: `{"train": ["2025-12-30", "2026-07-24"], "validation": ["2026-07-25", "2026-10-10"], "test": ["2026-10-11", "2026-12-28"]}`. Margin chosen on train: **0.03**. Stake $10 per position, limit-order taker fills only, fees included.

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

### v2

Windows: `{"train": ["2025-12-30", "2026-07-24"], "validation": ["2026-07-25", "2026-10-10"], "test": ["2026-10-11", "2026-12-28"]}`. Margin chosen on train: **0.12**. Stake $10 per position, limit-order taker fills only, fees included.

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 4054 | 28935.74 | 165.88 | -1936.67 | -0.067 | 0.360 | 2071 |
| margin 0.05 | 3398 | 24911.78 | 148.31 | -1099.35 | -0.044 | 0.346 | 1457 |
| margin 0.08 | 2646 | 20038.67 | 124.06 | -1312.71 | -0.066 | 0.331 | 936 |
| margin 0.12 | 1861 | 14800.25 | 94.93 | -905.40 | -0.061 | 0.319 | 494 |

Chosen margin, out of sample:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 1224 | 9127.54 | 57.35 | -586.53 | -0.064 | 0.322 | 495 |
| test | 1306 | 8465.33 | 45.53 | -463.90 | -0.055 | 0.282 | 988 |

Test window by city:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| london | 212 | 1294.89 | 6.95 | 74.12 | 0.057 | 0.241 | – |
| nyc | 171 | 1164.63 | 5.76 | -428.12 | -0.368 | 0.281 | – |
| paris | 191 | 1264.47 | 6.40 | -208.85 | -0.165 | 0.298 | – |
| seoul | 216 | 1460.11 | 7.73 | 159.63 | 0.109 | 0.282 | – |
| shanghai | 214 | 1306.51 | 7.64 | -186.87 | -0.143 | 0.229 | – |
| tokyo | 162 | 1043.03 | 5.49 | 151.13 | 0.145 | 0.340 | – |
| wellington | 140 | 931.68 | 5.56 | -24.95 | -0.027 | 0.336 | – |

Test window by decision day (k = days before the target date):

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| 0 | 701 | 4418.11 | 27.68 | -234.40 | -0.053 | 0.184 | – |
| 1 | 464 | 3110.71 | 14.18 | -40.22 | -0.013 | 0.412 | – |
| 2 | 141 | 936.50 | 3.66 | -189.29 | -0.202 | 0.340 | – |

Walk-forward (margin chosen on all prior months):

| month | margin | trades | P&L $ | ROI |
|---|---|---|---|---|
| 2026-01 | 0.03 | 0 | 0 | – |
| 2026-02 | 0.03 | 0 | 0 | – |
| 2026-03 | 0.03 | 344 | -501.86 | -0.207 |
| 2026-04 | 0.12 | 427 | -618.75 | -0.181 |
| 2026-05 | 0.12 | 458 | -463.80 | -0.127 |
| 2026-06 | 0.12 | 437 | -323.01 | -0.092 |
| 2026-07 | 0.12 | 495 | 437.05 | 0.112 |
| 2026-08 | 0.12 | 473 | -649.63 | -0.174 |
| 2026-09 | 0.12 | 496 | -223.85 | -0.064 |
| 2026-10 | 0.12 | 498 | -18.28 | -0.006 |
| 2026-11 | 0.12 | 483 | -589.22 | -0.175 |
| 2026-12 | 0.12 | 482 | 62.76 | 0.021 |

## Verdict

**v1**: beats the market's Brier at every lead on validation and test: no. Test 2082 trades, P&L 518.21 $ on 12959.49 $ (ROI 0.040); validation P&L -1127.17 $; walk-forward positive in 2 of 10 months with trades. No demonstrated edge out of sample.

**v2**: beats the market's Brier at every lead on validation and test: no. Test 1306 trades, P&L -463.90 $ on 8465.33 $ (ROI -0.055); validation P&L -586.53 $; walk-forward positive in 2 of 10 months with trades. No demonstrated edge out of sample.

