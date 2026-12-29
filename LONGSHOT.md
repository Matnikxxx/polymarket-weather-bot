# Research: long-shot bias in Polymarket politics, world, economy and tech markets

Generated 2026-12-29T15:10:59+00:00. 18290 resolved Yes/No markets (volume ≥ $50k). Prices: Polymarket price-history buckets that closed by the decision time (scheduled end date minus 30, 7 or 1 days). Costs: the side's price + 0.01 assumed spread + the market's taker fee; held to resolution.

## Calibration: YES price vs how often YES won

Decision 30 day(s) before the scheduled end:

| YES price | markets | events | mean price | YES won |
|---|---|---|---|---|
| 0.00–0.02 | 2343 | 846 | 0.006 | 0.005 |
| 0.02–0.05 | 882 | 668 | 0.032 | 0.025 |
| 0.05–0.10 | 649 | 515 | 0.071 | 0.100 |
| 0.10–0.20 | 610 | 508 | 0.145 | 0.167 |
| 0.20–0.40 | 717 | 596 | 0.288 | 0.321 |
| 0.40–0.60 | 419 | 331 | 0.495 | 0.499 |
| 0.60–0.80 | 418 | 393 | 0.697 | 0.675 |
| 0.80–0.90 | 238 | 225 | 0.848 | 0.811 |
| 0.90–0.95 | 149 | 145 | 0.925 | 0.919 |
| 0.95–0.98 | 147 | 147 | 0.966 | 0.980 |
| 0.98–1.00 | 56 | 52 | 0.986 | 1.000 |

Decision 7 day(s) before the scheduled end:

| YES price | markets | events | mean price | YES won |
|---|---|---|---|---|
| 0.00–0.02 | 4745 | 1810 | 0.006 | 0.005 |
| 0.02–0.05 | 1326 | 832 | 0.032 | 0.043 |
| 0.05–0.10 | 1155 | 655 | 0.072 | 0.090 |
| 0.10–0.20 | 1147 | 649 | 0.141 | 0.146 |
| 0.20–0.40 | 884 | 646 | 0.294 | 0.287 |
| 0.40–0.60 | 426 | 320 | 0.493 | 0.472 |
| 0.60–0.80 | 445 | 413 | 0.701 | 0.690 |
| 0.80–0.90 | 254 | 225 | 0.851 | 0.811 |
| 0.90–0.95 | 194 | 194 | 0.928 | 0.928 |
| 0.95–0.98 | 196 | 190 | 0.967 | 0.985 |
| 0.98–1.00 | 183 | 176 | 0.988 | 0.995 |

Decision 1 day(s) before the scheduled end:

| YES price | markets | events | mean price | YES won |
|---|---|---|---|---|
| 0.00–0.02 | 6147 | 2501 | 0.004 | 0.005 |
| 0.02–0.05 | 1005 | 823 | 0.032 | 0.035 |
| 0.05–0.10 | 815 | 641 | 0.071 | 0.092 |
| 0.10–0.20 | 885 | 682 | 0.145 | 0.175 |
| 0.20–0.40 | 1179 | 869 | 0.291 | 0.319 |
| 0.40–0.60 | 583 | 469 | 0.490 | 0.479 |
| 0.60–0.80 | 474 | 419 | 0.698 | 0.658 |
| 0.80–0.90 | 275 | 252 | 0.851 | 0.818 |
| 0.90–0.95 | 198 | 187 | 0.927 | 0.894 |
| 0.95–0.98 | 236 | 217 | 0.966 | 0.958 |
| 0.98–1.00 | 347 | 332 | 0.990 | 0.994 |

## Strategies (train picks one; validation and test are later markets)

| horizon | buy | when YES in | train n | train ROI | val n | val ROI | test n | test ROI | test ROI 90% CI (by event) | days held |
|---|---|---|---|---|---|---|---|---|---|---|
| 30d | NO | 0.00–0.02 | 1313 | -0.000 | 571 | -0.002 | 459 | -0.012 | -0.022 to -0.004 | 28.2 |
| 30d | NO | 0.02–0.05 | 575 | 0.006 | 174 | -0.017 | 133 | -0.022 | -0.055 to 0.002 | 30.3 |
| 30d | NO | 0.05–0.10 | 358 | -0.016 | 152 | -0.043 | 139 | -0.111 | -0.165 to -0.063 | 30.5 |
| 30d | NO | 0.10–0.20 | 313 | 0.003 | 133 | -0.020 | 164 | -0.127 | -0.190 to -0.065 | 31.0 |
| 30d | YES | 0.80–0.90 | 91 | -0.003 | 50 | -0.158 | 97 | -0.052 | -0.132 to 0.022 | 28.7 |
| 30d | YES | 0.90–0.95 | 64 | -0.029 | 27 | 0.032 | 58 | -0.027 | -0.088 to 0.030 | 29.8 |
| 30d | YES | 0.95–0.98 | 84 | 0.022 | 13 | -0.055 | 50 | -0.013 | -0.056 to 0.028 | 28.4 |
| 30d | YES | 0.98–1.00 | 41 | 0.005 | 6 | 0.006 | 9 | 0.005 | – | 25.2 |
| 7d | NO | 0.00–0.02 | 2597 | -0.003 | 1291 | -0.002 | 857 | -0.008 | -0.014 to -0.003 | 8.1 |
| 7d | NO | 0.02–0.05 | 693 | -0.016 | 324 | -0.021 | 309 | -0.034 | -0.053 to -0.013 | 7.8 |
| 7d | NO | 0.05–0.10 | 541 | -0.019 | 298 | -0.035 | 316 | -0.044 | -0.076 to -0.014 | 7.9 |
| 7d | NO | 0.10–0.20 | 449 | 0.016 | 327 | -0.054 | 371 | -0.029 | -0.069 to 0.005 | 8.0 |
| 7d | YES | 0.80–0.90 | 100 | -0.052 | 59 | -0.094 | 95 | -0.049 | -0.126 to 0.028 | 10.4 |
| 7d | YES | 0.90–0.95 | 90 | -0.018 | 28 | 0.028 | 76 | -0.019 | -0.077 to 0.035 | 9.5 |
| 7d | YES | 0.95–0.98 | 107 | 0.022 | 24 | 0.024 | 65 | -0.022 | -0.070 to 0.024 | 7.6 |
| 7d | YES | 0.98–1.00 | 111 | 0.004 | 33 | 0.003 | 39 | -0.022 | -0.073 to 0.004 | 6.7 |
| 1d | NO | 0.00–0.02 | 3205 | -0.004 | 1656 | -0.003 | 1286 | -0.005 | -0.009 to -0.002 | 2.2 |
| 1d | NO | 0.02–0.05 | 505 | -0.008 | 281 | -0.006 | 219 | -0.034 | -0.060 to -0.007 | 2.5 |
| 1d | NO | 0.05–0.10 | 432 | 0.005 | 204 | -0.092 | 179 | -0.060 | -0.101 to -0.018 | 2.7 |
| 1d | NO | 0.10–0.20 | 413 | -0.046 | 219 | -0.036 | 253 | -0.059 | -0.104 to -0.011 | 2.8 |
| 1d | YES | 0.80–0.90 | 141 | -0.067 | 51 | 0.003 | 83 | -0.054 | -0.150 to 0.017 | 5.9 |
| 1d | YES | 0.90–0.95 | 96 | 0.012 | 39 | -0.123 | 63 | -0.086 | -0.162 to -0.006 | 2.6 |
| 1d | YES | 0.95–0.98 | 114 | -0.028 | 42 | -0.001 | 80 | -0.015 | -0.053 to 0.022 | 2.7 |
| 1d | YES | 0.98–1.00 | 188 | -0.002 | 67 | 0.003 | 92 | -0.007 | -0.028 to 0.004 | 1.4 |

## Verdict

Chosen on train: buy YES 30 days before the end when YES is priced 0.95–0.98. Validation: 13 trades, ROI -0.055. Test: 50 trades, ROI -0.013, 90% interval [-0.05563242929080401, 0.027765956350889246], held 28.4 days on average. No demonstrated edge out of sample.
## Exploratory finding (found after looking at all the data, so NOT an out-of-sample result)

The calibration tables show the opposite of the classic long-shot bias: YES priced 5–20¢ won more often than its
price (30 days out: priced 0.071 → won 0.100; priced 0.145 → won 0.167). Betting against long shots therefore loses.
Buying YES at 5–20¢ (1¢ spread assumed), by window (split by scheduled end date at 2026-01-30 and 2026-06-26):

| horizon | train (n, ROI) | validation (n, ROI) | test (n, ROI) |
|---|---|---|---|
| 30d | 671, −0.100 | 285, +0.094 | 303, +0.804 |
| 7d | 990, −0.110 | 625, +0.151 | 687, +0.112 |
| 1d | 845, −0.106 | 423, +0.401 | 432, +0.276 |

Checks: the same pattern holds using only prices observed within 1 h of the decision (so it is not stale prices
missing news). Test profit at 30d survives removing its 5 most profitable events (+$1,745 on $3,030); validation
profit does not (−$354 without its top 5). Training (markets ending before 2026-01-30) lost money in every horizon,
so a rule chosen on training data would not have picked this. Status: a hypothesis to forward-test on new markets,
not a demonstrated edge.
