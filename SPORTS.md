# Research: Polymarket soccer match markets vs Betfair Exchange

Generated 2026-12-29T12:03:54+00:00. Real data only: football-data.co.uk (results, Betfair Exchange and bookmaker-average odds) matched to Polymarket home/draw/away markets and their trades.

## Data

Games: 2472. Collection by league: `{"epl": {"fd_games": 550, "pm_events": 550, "matched": 550, "stored": 550, "result_mismatch": 0, "with_bf_snap": 530}, "lal": {"fd_games": 552, "pm_events": 553, "matched": 526, "stored": 526, "result_mismatch": 0, "with_bf_snap": 496}, "bun": {"fd_games": 432, "pm_events": 433, "matched": 429, "stored": 429, "result_mismatch": 0, "with_bf_snap": 411}, "sea": {"fd_games": 540, "pm_events": 539, "matched": 538, "stored": 538, "result_mismatch": 0, "with_bf_snap": 518}, "fl1": {"fd_games": 432, "pm_events": 433, "matched": 429, "stored": 429, "result_mismatch": 0, "with_bf_snap": 410}}`.

## Is Polymarket less accurate than the sharp market? (lower is better, same games for every source)

| sample | games | Polymarket Brier | Betfair close | Betfair snapshot | bookmaker avg close | Polymarket log loss | Betfair close log loss |
|---|---|---|---|---|---|---|---|
| all | 2331 | 0.5767 | 0.5770 | 0.5779 | 0.5775 | 0.9706 | 0.9709 |
| validation | 472 | 0.5923 | 0.5925 | 0.5926 | 0.5927 | 0.9936 | 0.9938 |
| test | 641 | 0.5738 | 0.5725 | 0.5755 | 0.5730 | 0.9672 | 0.9654 |
| all_fresh_2h | 2177 | 0.5761 | 0.5763 | 0.5776 | 0.5769 | 0.9694 | 0.9695 |
| all_kickoff_minus_6h | 1911 | 0.5792 | 0.5784 | 0.5794 | 0.5787 | 0.9739 | 0.9725 |

Polymarket = last traded YES prices 1 h before kickoff (6 h for the `kickoff_minus_6h` row; `fresh_2h` keeps only games whose three prices traded in the last 2 h), normalised to sum 1.

## Backtest: buy on Polymarket where it is cheaper than the Betfair snapshot

Windows: `{"train": ["2025-08-15", "2026-03-05"], "validation": ["2026-03-06", "2026-08-30"], "test": ["2026-08-31", "2026-12-27"]}`. Margin chosen on train: **0.02**. $10 per position, limit price fixed at the decision time (18:00 UK on the snapshot day), taker fills within 3 h, Polymarket fees included. CLV = Betfair closing no-vig probability minus our price.

Train by margin:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| margin 0.02 | 18 | 172.40 | 0.00 | 36.43 | 0.211 | 0.556 | 0.0065 | 0.556 | 10 |
| margin 0.03 | 3 | 30.00 | 0.00 | -17.18 | -0.573 | 0.333 | 0.0067 | 0.333 | 3 |
| margin 0.05 | 1 | 10.00 | 0.00 | 2.99 | 0.299 | 1.000 | -0.0012 | 0.000 | 0 |
| margin 0.08 | 0 | 0.00 | 0.00 | 0.00 | – | – | – | – | 0 |

Out of sample:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| validation | 6 | 60.00 | 0.95 | -0.33 | -0.005 | 0.500 | -0.0115 | 0.333 | 6 |
| test | 3 | 30.00 | 1.02 | 27.85 | 0.928 | 0.667 | -0.0159 | 0.333 | 12 |

Test by league:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| bun | 1 | 10.00 | 0.37 | 28.09 | 2.809 | 1.000 | – | – | – |
| epl | 1 | 10.00 | 0.26 | 10.15 | 1.015 | 1.000 | – | – | – |
| lal | 1 | 10.00 | 0.40 | -10.39 | -1.039 | 0.000 | – | – | – |

Test by side:

| | trades | staked $ | fees $ | P&L $ | ROI | win rate | avg CLV | CLV > 0 | no fill |
|---|---|---|---|---|---|---|---|---|---|
| YES | 3 | 30.00 | 1.02 | 27.85 | 0.928 | 0.667 | – | – | – |

Walk-forward (margin chosen on all prior months):

| month | margin | trades | P&L $ | ROI | avg CLV |
|---|---|---|---|---|---|
| 2025-09 | 0.03 | 0 | 0.00 | – | – |
| 2025-10 | 0.02 | 2 | -20.00 | -1.000 | 0.0208 |
| 2025-11 | 0.05 | 0 | 0.00 | – | – |
| 2025-12 | 0.02 | 2 | 20.40 | 1.020 | 0.0340 |
| 2026-01 | 0.02 | 5 | -0.06 | -0.001 | -0.0062 |
| 2026-02 | 0.02 | 5 | 8.38 | 0.168 | -0.0158 |
| 2026-03 | 0.02 | 0 | 0.00 | – | – |
| 2026-04 | 0.02 | 2 | -20.32 | -1.016 | -0.0089 |
| 2026-05 | 0.02 | 4 | 19.99 | 0.500 | -0.0128 |
| 2026-08 | 0.02 | 0 | 0.00 | – | – |
| 2026-09 | 0.02 | 0 | 0.00 | – | – |
| 2026-10 | 0.02 | 2 | 38.24 | 1.912 | -0.0348 |
| 2026-11 | 0.02 | 0 | 0.00 | – | – |
| 2026-12 | 0.02 | 1 | -10.39 | -1.039 | 0.0219 |

## Verdict

Test: 3 trades, P&L 27.85 $ on 30.00 $ (ROI 0.928), average CLV -0.0159; validation P&L -0.33 $; walk-forward positive in 4 of 8 months with trades. No demonstrated edge out of sample.
## How close Polymarket tracks Betfair at the decision time

On 5,267 outcome prices at 18:00 UK on the snapshot day, Betfair no-vig minus Polymarket's last price averages
−0.0056 (Polymarket slightly higher: its three YES prices carry their own spread) with standard deviation 0.0081.
Gaps of 2¢ or more: 4.0%; 3¢ or more: 0.5%; 5¢ or more: none. Polymarket soccer prices track the sharp exchange
too closely to trade against it after fees.
