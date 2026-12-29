# Soccer match markets vs Betfair Exchange

## Why
Weather (v1, v2) showed no edge. Sports offers an outside sharp price: if Polymarket's home/draw/away prices are
less accurate than Betfair Exchange, buying where Polymarket is cheaper may pay after fees.

## Approved design
- Data: football-data.co.uk CSVs (EPL, La Liga, Bundesliga, Serie A, Ligue 1; seasons 2025-26 and 2026-27) give
  results, Betfair Exchange odds at a pre-match snapshot ("Friday/Tuesday afternoon") and at close, and bookmaker
  averages. Pinnacle columns stop in Jan 2026, so Betfair is the sharp reference.
- Matching: same league, kickoff within 3 h, both team names similar (normalised); ambiguous or weak matches are
  dropped and counted. Result agreement with Polymarket's resolution is reported.
- Test 1 (accuracy, no trading): multi-class Brier and log loss of Polymarket (last YES prices 1 h before kickoff,
  normalised) vs Betfair close, Betfair snapshot and bookmaker average, on the same games.
- Test 2 (causal trading): decision at 18:00 UK on the snapshot day (Friday for Fri-Mon games, Tuesday for Tue-Thu),
  conservative because the exact snapshot time is not published. Model = Betfair snapshot no-vig probability. Buy
  YES or NO where Polymarket's last price before the decision is cheaper by at least the margin; limit price fixed at
  the decision; taker fills in the next 3 h (trading is thin, ~50 trades a day before kickoff). Polymarket fees from
  each market's feeSchedule (sports: 0.05 * p * (1 - p) per share since fees were enabled). P&L from Polymarket's
  resolution. Margin grid chosen on train; 50/25/25 date split; monthly walk-forward.
- Test 3: closing line value (Betfair closing no-vig probability minus our price) on every trade.

## Limits
US sports are out (no free historical sharp odds). A live version would need live Betfair odds, which require an
account key; this repo stays read-only research.
