# Research: Polymarket soccer match markets vs Betfair Exchange

Generated 2026-12-29T15:03:50+00:00. Real data only: football-data.co.uk (results, Betfair Exchange and bookmaker-average odds) matched to Polymarket home/draw/away markets and their trades.

## Data

Games: 4485. Collection by league: `{"elc": {"fd_games": 828, "pm_events": 727, "matched": 647, "stored": 647, "result_mismatch": 0, "with_bf_snap": 610}, "el1": {"fd_games": 796, "pm_events": 346, "matched": 333, "stored": 333, "result_mismatch": 0, "with_bf_snap": 300}, "el2": {"fd_games": 802, "pm_events": 345, "matched": 338, "stored": 338, "result_mismatch": 0, "with_bf_snap": 309}, "scop": {"fd_games": 345, "pm_events": 276, "matched": 270, "stored": 270, "result_mismatch": 0, "with_bf_snap": 258}, "bl2": {"fd_games": 450, "pm_events": 329, "matched": 329, "stored": 329, "result_mismatch": 0, "with_bf_snap": 311}, "itsb": {"fd_games": 570, "pm_events": 461, "matched": 451, "stored": 451, "result_mismatch": 0, "with_bf_snap": 414}, "es2": {"fd_games": 671, "pm_events": 514, "matched": 476, "stored": 476, "result_mismatch": 0, "with_bf_snap": 439}, "fr2": {"fd_games": 440, "pm_events": 318, "matched": 315, "stored": 315, "result_mismatch": 0, "with_bf_snap": 292}, "ere": {"fd_games": 457, "pm_events": 427, "matched": 371, "stored": 371, "result_mismatch": 0, "with_bf_snap": 355}, "bel1": {"fd_games": 455, "pm_events": 144, "matched": 144, "stored": 144, "result_mismatch": 0, "with_bf_snap": 142}, "por": {"fd_games": 444, "pm_events": 393, "matched": 336, "stored": 336, "result_mismatch": 0, "with_bf_snap": 316}, "tur": {"fd_games": 450, "pm_events": 420, "matched": 371, "stored": 371, "result_mismatch": 0, "with_bf_snap": 354}, "gre1": {"fd_games": 341, "pm_events": 106, "matched": 104, "stored": 104, "result_mismatch": 0, "with_bf_snap": 100}, "epl": {"stored": 550, "result_mismatch": 0, "with_bf_snap": 530}, "lal": {"stored": 526, "result_mismatch": 0, "with_bf_snap": 496}, "bun": {"stored": 429, "result_mismatch": 0, "with_bf_snap": 411}, "sea": {"stored": 538, "result_mismatch": 0, "with_bf_snap": 518}, "fl1": {"stored": 429, "result_mismatch": 0, "with_bf_snap": 410}}`.

## Is Polymarket less accurate than the sharp market? (lower is better, same games for every source)

| sample | games | Polymarket Brier | Betfair close | Betfair snapshot | bookmaker avg close | Polymarket log loss | Betfair close log loss |
|---|---|---|---|---|---|---|---|
| all | 2845 | 0.5977 | 0.5976 | 0.6012 | 0.5985 | 0.9982 | 0.9977 |
| validation | 627 | 0.5989 | 0.6003 | 0.6048 | 0.6008 | 1.0005 | 1.0025 |
| test | 730 | 0.5976 | 0.5959 | 0.6016 | 0.5967 | 0.9989 | 0.9958 |
| all_fresh_2h | 1671 | 0.5901 | 0.5901 | 0.5925 | 0.5912 | 0.9864 | 0.9863 |
| all_kickoff_minus_6h | 761 | 0.5801 | 0.5780 | 0.5821 | 0.5795 | 0.9721 | 0.9687 |

Polymarket = last traded YES prices 1 h before kickoff (6 h for the `kickoff_minus_6h` row; `fresh_2h` keeps only games whose three prices traded in the last 2 h), normalised to sum 1.

## Backtest: buy on Polymarket where it is cheaper than the Betfair snapshot

Windows: `{"train": ["2025-09-13", "2026-04-12"], "validation": ["2026-04-13", "2026-09-25"], "test": ["2026-09-26", "2026-12-28"]}`. Margin chosen on train: **0.08**. $10 per position, limit price fixed at the decision time (18:00 UK on the snapshot day), taker fills within 3 h, Polymarket fees included. CLV = Betfair closing no-vig probability minus our price.

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| margin 0.02 | 57 | 487.29 | 0.03 | -97.04 | -0.199 | 0.368 | 0.0073 | 0.491 | 95 |
| margin 0.03 | 17 | 157.83 | 0.00 | -24.88 | -0.158 | 0.412 | 0.0076 | 0.588 | 37 |
| margin 0.05 | 5 | 50.00 | 0.00 | -21.21 | -0.424 | 0.400 | -0.0342 | 0.200 | 12 |
| margin 0.08 | 2 | 20.00 | 0.00 | -20.00 | -1.000 | 0.000 | -0.0704 | 0.000 | 11 |

Out of sample:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| validation | 1 | 10.00 | 0.29 | -10.29 | -1.029 | 0.000 | 0.0611 | 1.000 | 5 |
| test | 2 | 20.00 | 0.75 | 66.82 | 3.341 | 1.000 | 0.0488 | 1.000 | 6 |

Test by league:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| el2 | 1 | 10.00 | 0.34 | 21.68 | 2.168 | 1.000 | – | – | – |
| gre1 | 1 | 10.00 | 0.41 | 45.15 | 4.515 | 1.000 | – | – | – |

Test by side:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| NO | 2 | 20.00 | 0.75 | 66.82 | 3.341 | 1.000 | – | – | – |

Walk-forward (margin chosen on all prior months):

| month | margin | trades | P&L $ | ROI | avg CLV |
|---|---|---|---|---|---|
| 2025-10 | 0.03 | 2 | -3.07 | -0.218 | 0.0637 |
| 2025-11 | 0.02 | 8 | -72.00 | -1.000 | 0.0179 |
| 2025-12 | 0.05 | 3 | -17.34 | -0.578 | -0.0362 |
| 2026-01 | 0.05 | 1 | -10.00 | -1.000 | -0.0387 |
| 2026-02 | 0.08 | 0 | 0.00 | – | – |
| 2026-03 | 0.08 | 0 | 0.00 | – | – |
| 2026-04 | 0.08 | 0 | 0.00 | – | – |
| 2026-05 | 0.08 | 0 | 0.00 | – | – |
| 2026-07 | 0.08 | 0 | 0.00 | – | – |
| 2026-08 | 0.08 | 0 | 0.00 | – | – |
| 2026-09 | 0.08 | 1 | -10.29 | -1.029 | 0.0611 |
| 2026-10 | 0.08 | 2 | 66.82 | 3.341 | 0.0488 |
| 2026-11 | 0.08 | 0 | 0.00 | – | – |
| 2026-12 | 0.08 | 0 | 0.00 | – | – |

## Verdict

Test: 2 trades, P&L 66.82 $ on 20.00 $ (ROI 3.341), average CLV 0.0488; validation P&L -10.29 $; walk-forward positive in 1 of 6 months with trades. No demonstrated edge out of sample.
## How close Polymarket tracks Betfair at the decision time (smaller leagues)

On 4,062 outcome prices at 18:00 UK on the snapshot day, Betfair no-vig minus Polymarket's last price averages
−0.0076 with standard deviation 0.0271 (top-5 leagues: 0.0081). Gaps of 3¢ or more: 7.6%; 5¢ or more: 2.0%. Wider
in thinly traded leagues (Greece, Belgium, Scotland). But buying those gaps lost money in training (−20% ROI on 57
trades at a 2¢ margin) and most signals did not fill within 3 h: the gap is mostly a stale last trade, not a price
one could buy at.
