# Research: how fast does Polymarket catch up with Binance?

Generated 2026-12-29T18:26:24+00:00. A jump is a change of ≥ 0.08 in the Binance-based fair Up probability within 5 s (at most one per 60 s per market). Catch-up: first Polymarket trade within 0.05 of the new fair value. Entry at delay d: first taker trade in the jump's direction at or after t + d (that price was available to a taker), $10, taker fee, held to Polymarket's resolution. Trade timestamps are whole seconds and look like ~2 s block times, so delays are upper bounds.

## 15m markets

Jumps: 32373; Polymarket caught up within 120 s in 30537. Catch-up seconds: median 1, middle half 0–3. Median gap between Polymarket's last price and the new fair value at the jump: 0.076.

Share of jumps caught up by: 1 s 0.51, 2 s 0.69, 3 s 0.77, 5 s 0.82, 10 s 0.86, 30 s 0.90

| react after | entries | avg price below fair | P&L per $ |
|---|---|---|---|
| 0 s | 32247 | 0.027 | 0.153 |
| 1 s | 32217 | 0.014 | 0.094 |
| 2 s | 32191 | 0.001 | 0.039 |
| 3 s | 32140 | -0.007 | 0.005 |
| 5 s | 32095 | -0.011 | -0.004 |
| 10 s | 32026 | -0.010 | -0.004 |
| 30 s | 31722 | -0.011 | -0.009 |

## 1h markets

Jumps: 8982; Polymarket caught up within 120 s in 7620. Catch-up seconds: median 2, middle half 1–6. Median gap between Polymarket's last price and the new fair value at the jump: 0.085.

Share of jumps caught up by: 1 s 0.34, 2 s 0.50, 3 s 0.58, 5 s 0.63, 10 s 0.68, 30 s 0.76

| react after | entries | avg price below fair | P&L per $ |
|---|---|---|---|
| 0 s | 8602 | 0.030 | 0.091 |
| 1 s | 8527 | 0.021 | 0.055 |
| 2 s | 8419 | 0.010 | 0.027 |
| 3 s | 8201 | 0.001 | -0.001 |
| 5 s | 7933 | -0.004 | -0.012 |
| 10 s | 7676 | -0.006 | -0.014 |
| 30 s | 7369 | -0.009 | -0.029 |
## Reading

Polymarket reprices within about 1–2 seconds of a Binance jump (median 1 s for 15-minute markets, 2 s for hourly).
Buying in the jump's direction is profitable only when reacting within about 2 seconds (+15% / +9% per $ at 0 s,
+4% / +3% at 2 s) and is zero or negative from 3 s on. Because trade timestamps are ~2 s block times, a trade stamped
at or just after the jump may have been matched before it, so the 0–2 s figures are optimistic and sit at the limit
of what this data can resolve. Whatever opportunity exists is a sub-2-second race against bots already running it.
