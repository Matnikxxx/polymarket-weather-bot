# Research: Polymarket BTC Up/Down vs Binance

Generated 2026-12-29T17:29:57+00:00. 10670 resolved markets. Fair value from Binance BTCUSDT 1-second closes (driftless random walk, volatility from the previous hour). Decisions every 15 s; taker fills from t + latency for 30 s at a limit fixed at t; Polymarket fees included. Real data only.

Resolution check (Binance 60 s averages vs Polymarket's result): `{"start_before": {"n": 10670, "agree": 10529, "rate": 0.9867853795688847}, "start_after": {"n": 10670, "agree": 9544, "rate": 0.8944704779756326}}`; start definition used: `start_before`.
Windows: `{"train": ["2026-09-30", "2026-11-14"], "validation": ["2026-11-14", "2026-12-06"], "test": ["2026-12-06", "2026-12-29"]}`.

## 15m markets (8535)

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.02 | 7545 | 66899.32 | 307.87 | 1013.38 | 0.015 | 0.544 | 4210 |
| margin 0.03 | 7271 | 64897.94 | 292.32 | 1945.66 | 0.030 | 0.555 | 4394 |
| margin 0.05 | 6414 | 57616.98 | 247.18 | 1211.49 | 0.021 | 0.574 | 4578 |
| margin 0.08 | 4805 | 44164.70 | 180.08 | 455.83 | 0.010 | 0.599 | 3623 |
| margin 0.12 | 2874 | 26556.71 | 112.00 | 27.34 | 0.001 | 0.584 | 2148 |

Chosen margin: 0.03. Out of sample (latency 2 s):

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 3456 | 30162.68 | 544.21 | -698.54 | -0.023 | 0.514 | 3699 |
| test | 3581 | 30271.16 | 750.53 | -1429.24 | -0.047 | 0.497 | 4178 |
| test, latency 5 s | 3588 | 30544.18 | 759.87 | -1496.91 | -0.049 | 0.496 | 4055 |
| test, latency 10 s | 3603 | 30692.36 | 765.54 | -1764.25 | -0.057 | 0.495 | 3975 |

Accuracy on the test window, sampled every 5 minutes (4393 points, Brier, lower is better): model 0.1597, Polymarket 0.1594.

## 1h markets (2135)

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.02 | 1832 | 15163.44 | 68.38 | 345.79 | 0.023 | 0.553 | 4095 |
| margin 0.03 | 1760 | 14525.35 | 63.83 | 6.58 | 0.000 | 0.561 | 4400 |
| margin 0.05 | 1566 | 12894.30 | 54.18 | 92.53 | 0.007 | 0.584 | 4339 |
| margin 0.08 | 1225 | 10052.89 | 39.29 | -73.83 | -0.007 | 0.608 | 3937 |
| margin 0.12 | 707 | 5918.63 | 22.31 | 97.48 | 0.016 | 0.631 | 2220 |

Chosen margin: 0.02. Out of sample (latency 2 s):

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 951 | 6970.71 | 33.77 | 160.80 | 0.023 | 0.524 | 3845 |
| test | 1017 | 7414.58 | 36.72 | -14.81 | -0.002 | 0.501 | 3736 |
| test, latency 5 s | 1026 | 7599.68 | 37.64 | 169.45 | 0.022 | 0.502 | 3525 |
| test, latency 10 s | 1035 | 7650.71 | 37.62 | 87.61 | 0.011 | 0.502 | 3382 |

Accuracy on the test window, sampled every 5 minutes (5908 points, Brier, lower is better): model 0.1597, Polymarket 0.1584.

## Verdict

**15m**: validation P&L -698.54 $ (3456 trades), test P&L -1429.24 $ (3581 trades, ROI -0.047), test with 5 s latency -1496.91 $. No demonstrated edge out of sample.
**1h**: validation P&L 160.80 $ (951 trades), test P&L -14.81 $ (1017 trades, ROI -0.002), test with 5 s latency 169.45 $. No demonstrated edge out of sample.
