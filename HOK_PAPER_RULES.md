# Paper forward test: Honor of Kings Elo (rule version 1, registered 2026-12-30)

Hypothesis (exploratory finding in ESPORTS.md): in Polymarket's Honor of Kings match-winner markets, an Elo rating
built from earlier Polymarket results predicts better than the pre-match price, and buying the side Elo favours
when it exceeds the price by 3 points makes money after fees.

Rule, fixed before any forward data exists (same parameters as the backtest):
- Ratings: Elo (K = 250/(n+5)^0.4, start 1500) over every resolved HOK moneyline market, oldest first; teams keyed by
  the names Polymarket uses. Both teams need at least 10 earlier matches.
- Timing: the hourly run that sees the match 30–90 minutes before its scheduled start. One decision per match.
- Signal: Elo probability minus the last traded price of that side ≥ 0.03.
- Entry: paper-buy up to $10 at the live asks, cheapest first, only at prices ≤ the limit at which the edge still
  clears 0.03 after the taker fee. No fill at that limit is recorded as `no_fill`.
- Exit: held to resolution; P&L from Polymarket's resolution, minus the taker fee.
- No orders are ever placed. The ledger (`paper/hok_ledger.jsonl`) is append-only.

Evaluation, fixed in advance: after at least 3 months and at least 50 settled positions, the rule counts as an
edge only if ROI > 0 and the lower end of the 90% interval (resampling events) is above 0. Otherwise it failed.
Changing the rule means a new version evaluated from its own start date only.

Runs hourly via `.github/workflows/hok-paper.yml` (`python -m pwb hok-paper`), which commits `paper/` and
`HOK_PAPER.md`. It can also be run by hand.
