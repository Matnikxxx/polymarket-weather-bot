# Research: Polymarket NHL vs Elo

Generated 2026-12-30T10:49:58+00:00. 2109 resolved match-winner markets. Elo (K = 250/(n+5)^0.4, separate pools per tour or game, players or teams identified by the names Polymarket uses) from results known before each decision; decision 1 h before the scheduled start; both players need ≥ 10 earlier matches. Fills: taker trades until 5 min before the scheduled start, limit fixed at decision. Real data only.

## NHL (2109 markets, 1876 with a prediction)

Windows: `{"train": ["2025-10-25", "2026-04-09"], "validation": ["2026-04-09", "2026-10-09"], "test": ["2026-10-09", "2026-12-19"]}`.

Brier (lower is better), all: Elo 0.2453 vs Polymarket 0.2386 (n 1876); test: Elo 0.2400 vs Polymarket 0.2306 (n 504).

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| margin 0.03 | 748 | 7465.99 | 0.00 | -143.13 | -0.019 | 0.440 | 31 |
| margin 0.05 | 558 | 5561.24 | 0.00 | -70.49 | -0.013 | 0.437 | 31 |
| margin 0.08 | 316 | 3155.67 | 0.00 | 85.10 | 0.027 | 0.446 | 18 |
| margin 0.12 | 122 | 1211.62 | 0.00 | 88.73 | 0.073 | 0.434 | 14 |
| margin 0.16 | 44 | 438.28 | 0.00 | 71.42 | 0.163 | 0.455 | 4 |

Chosen margin 0.12:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | no fill |
|---|---|---|---|---|---|---|---|
| validation | 33 | 319.20 | 5.47 | 83.69 | 0.262 | 0.485 | 14 |
| test | 18 | 180.00 | 5.13 | 13.09 | 0.073 | 0.444 | 15 |

## Verdict

**NHL**: Brier Elo 0.2453 vs Polymarket 0.2386; validation P&L 83.69 $ (33 trades), test 13.09 $ (18 trades, ROI 0.073). Positive out of sample.
## How solid is the pass? (exploratory)

The pre-registered split passed (margin 0.12 chosen on train: train +7.3% on 122 trades, validation +26.2% on 33,
test +7.3% on 18). It is weak evidence: Elo is still less accurate than Polymarket overall (Brier 0.2453 vs 0.2386),
out-of-sample trades number only 51, and the result depends on the margin. Over the whole period: margin 0.08
−3.5% (474 trades, 95% CI −14.2% to +7.3%), 0.12 +10.8% (173, CI −7.7% to +29.2%, 10 of 11 months positive), 0.16
+22.4% (59, CI −10.2% to +56.1%). Every interval includes zero. Not a demonstrated edge; a possible paper-test
candidate at most.

## Correction (2026-12-30): team names

Polymarket changed NHL names from nicknames ("Capitals") to full names ("Washington Capitals") on 2026-12-20, so
every team restarted as unrated in the last ten days of the sample. With names keyed by nickname (32 teams) and the
same fixed settings, the result changes: Brier Elo 0.2449 vs Polymarket 0.2387; training now picks margin 0.16 (train
+22.0% on 46 trades), and out of sample there are only 13 validation trades (+23.6%) and 1 test trade (lost).
**The pre-registered split no longer passes.** Whole period: margin 0.08 −3.1% (487 trades, 95% CI −13.6% to +7.3%),
0.12 +9.8% (178, CI −8.0% to +28.5%), 0.16 +20.3% (60, CI −13.5% to +53.6%). Every interval includes zero. Verdict:
no demonstrated edge. The numbers above this section are kept as the original (flawed) run. `results/nhl.json` holds
the corrected run.
