# Research: paper market making on Polymarket BTC Up/Down

Generated 2026-12-29T18:14:44+00:00. Quotes: bid and ask at Binance fair value ± half-spread (rounded to 1¢), $10 per side, refreshed every 15 s, live 2 s after the decision, none in the last minute; inventory capped at $100 per side and held to resolution. A fill counts only when a real taker traded strictly through our price. Rebate: 20% of the taker fee on our fills (assumed from the markets' feeSchedule). Liquidity rewards are not modelled. No orders are placed.

Windows: `{"train": ["2026-09-30", "2026-11-14"], "validation": ["2026-11-14", "2026-12-06"], "test": ["2026-12-06", "2026-12-29"]}`.

## 15m markets

Train by half-spread:

| | markets | fills | volume $ | P&L before rebate $ | rebate $ | P&L $ | P&L per $ traded | 60 s markout per $ | positive days |
|---|---|---|---|---|---|---|---|---|---|
| ±0.01 | 4216 | 290733 | 1177827.43 | -139494.30 | 1069.71 | -138424.59 | -0.1175 | -0.0777 | 0/45 |
| ±0.02 | 4216 | 254587 | 1037700.33 | -117013.01 | 943.21 | -116069.79 | -0.1119 | -0.0656 | 0/45 |
| ±0.03 | 4216 | 222402 | 912841.57 | -98266.51 | 829.37 | -97437.15 | -0.1067 | -0.0546 | 0/45 |
| ±0.05 | 4216 | 169603 | 699128.74 | -69937.59 | 635.47 | -69302.13 | -0.0991 | -0.0354 | 3/45 |

Chosen half-spread: ±0.05. Out of sample:

| | markets | fills | volume $ | P&L before rebate $ | rebate $ | P&L $ | P&L per $ traded | 60 s markout per $ | positive days |
|---|---|---|---|---|---|---|---|---|---|
| validation | 2112 | 89581 | 351538.66 | -38980.82 | 1287.55 | -37693.27 | -0.1072 | -0.0274 | 0/22 |
| test | 2207 | 106537 | 382727.49 | -31632.95 | 1762.23 | -29870.73 | -0.0780 | -0.0329 | 2/23 |
| test, latency 5 s | 2207 | 116564 | 417916.40 | -37441.81 | 1934.07 | -35507.74 | -0.0850 | -0.0479 | 2/23 |

## 1h markets

Train by half-spread:

| | markets | fills | volume $ | P&L before rebate $ | rebate $ | P&L $ | P&L per $ traded | 60 s markout per $ | positive days |
|---|---|---|---|---|---|---|---|---|---|
| ±0.01 | 1056 | 73835 | 374628.76 | -37349.00 | 333.62 | -37015.38 | -0.0988 | -0.0444 | 2/45 |
| ±0.02 | 1056 | 62023 | 316478.08 | -29462.15 | 281.64 | -29180.51 | -0.0922 | -0.0294 | 4/45 |
| ±0.03 | 1056 | 52402 | 269126.06 | -23655.49 | 239.42 | -23416.06 | -0.0870 | -0.0140 | 5/45 |
| ±0.05 | 1056 | 37890 | 196259.80 | -15970.86 | 175.49 | -15795.37 | -0.0805 | 0.0141 | 11/45 |

Chosen half-spread: ±0.05. Out of sample:

| | markets | fills | volume $ | P&L before rebate $ | rebate $ | P&L $ | P&L per $ traded | 60 s markout per $ | positive days |
|---|---|---|---|---|---|---|---|---|---|
| validation | 528 | 17869 | 84954.79 | -4986.24 | 77.85 | -4908.39 | -0.0578 | 0.0077 | 7/22 |
| test | 551 | 20890 | 101773.31 | -7045.94 | 86.73 | -6959.21 | -0.0684 | -0.0046 | 5/23 |
| test, latency 5 s | 551 | 23460 | 113480.03 | -8819.90 | 97.29 | -8722.61 | -0.0769 | -0.0204 | 6/23 |

## Verdict

**15m**: validation P&L -37693.27 $ on 351538.66 $ traded, test -29870.73 $ on 382727.49 $ (2/23 positive days). No demonstrated edge out of sample.
**1h**: validation P&L -4908.39 $ on 84954.79 $ traded, test -6959.21 $ on 101773.31 $ (5/23 positive days). No demonstrated edge out of sample.
## Why it loses: adverse selection

Hourly markets, test window, ±0.05: on paper our fills earned 11.6¢ per $ against our own fair value at quote time,
but the realised P&L was −7.1¢ per $. When we bought Up at an average 0.433 (our fair value 0.483), Up won only
40.4% of the time; when we sold Up at 0.590 (fair 0.540), Up won 63.0%. The takers who traded through our quotes
knew more than a Binance random-walk fair value refreshed every 15 s. P&L was re-computed independently from the
fills and matches.
