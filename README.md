# polymarket-weather-bot

Research and backtesting for Polymarket's daily "Highest temperature in <city>" markets. Read-only public data,
no orders, no keys (paper research only).

## Run

```bash
pip install requests numpy pytest
python -m pytest -q
python -m pwb collect --top-cities 8   # markets, trades, METAR observations, archived forecasts -> data/ (resumable)
python -m pwb backtest                 # -> results/backtest.json
python -m pwb report                   # -> RESEARCH.md, results/calibration.json
```

## Current finding (2026-12-29)

On 2,135 resolved events in 7 cities (Dec 2025 – Dec 2026), a single archived weather-model forecast with
per-city error statistics is **less accurate than the market's own prices** at every lead time (Brier 0.79–0.82
vs 0.52–0.70), and the market is well calibrated. The backtest lost on validation (−6.7%), made +4.0% on the test window, and was positive in
only 2 of 10 walk-forward months, so there is no demonstrated edge. Details: [RESEARCH.md](RESEARCH.md).

Design: `docs/superpowers/specs/2026-12-29-weather-markets-design.md`; plan:
`docs/superpowers/plans/2026-12-29-weather-markets.md`.

## v2 (2026-12-29): 8-model blend + observed max so far

`python -m pwb enrich` adds 8 archived weather models and the max temperature reported before each decision time;
`python -m pwb backtest --model v2`. v2 is more accurate than v1 at every lead (Brier 0.69–0.77 vs 0.79–0.85) but
still clearly worse than the market (0.41–0.70), and its backtest lost on validation (−6.4%) and test (−5.5%),
positive in 2 of 10 walk-forward months. No edge. One structural limit: the archive stores forecasts in 24-hour
steps, so a noon same-day decision can only use a run from about a day earlier, while traders see that morning's runs.

## Soccer vs Betfair Exchange (2026-12-29)

`python -m pwb soccer-collect && python -m pwb soccer-analyse` → `SPORTS.md`. 2,472 games (EPL, La Liga,
Bundesliga, Serie A, Ligue 1, Aug 2025 – Dec 2026) matched to Polymarket, 0 result mismatches. An hour before
kickoff Polymarket is as accurate as Betfair's closing odds (Brier 0.5767 vs 0.5770), and at decision time its prices
sit within about 1¢ of Betfair's (only 0.5% of gaps reach 3¢). The causal backtest found only 27 trades in total. No edge.

## Smaller soccer leagues (2026-12-29)

13 more leagues (Championship, League One/Two, Scotland, 2. Bundesliga, Serie B, LaLiga2, Ligue 2, Eredivisie,
Belgium, Portugal, Turkey, Greece): 4,485 games matched, 0 result mismatches; `python -m pwb soccer-analyse --tier
minor` → `SPORTS_MINOR.md`. Polymarket is again as accurate as Betfair close (Brier 0.5977 vs 0.5976). Price gaps are
wider than in the top leagues, but trading them lost money and rarely filled. No edge.

## Long-shot study (2026-12-29)

18,290 resolved Yes/No markets (politics, geopolitics, world, economy, tech; volume ≥ $50k);
`python -m pwb longshot-collect && python -m pwb longshot-analyse` → `LONGSHOT.md`. Betting against cheap YES
outcomes does not pay: they win slightly *more* often than priced. Buying YES at 5–20¢ lost in the training period
but made money in 2026 (validation and test). Found after looking at the data and unstable over time, so it is a
hypothesis to forward-test, not an edge.

## Paper forward test (started 2026-12-29)

The cheap-YES pattern is being tested on new markets with fixed rules (`PAPER_RULES.md`). Run `python -m pwb paper`
every few days: it records the $10 paper bets the rule would make at the live best ask, settles finished ones from
Polymarket's resolution, appends to `paper/ledger.jsonl` and rewrites `PAPER.md`. No orders are placed. Verdict
after 3 months and 150 settled bets.

## BTC Up/Down vs Binance (2026-12-29)

`python -m pwb crypto-collect && python -m pwb crypto-analyse` → `CRYPTO.md`. 10,670 hourly and 15-minute markets
(Oct–Dec 2026) with every trade, against Binance 1-second prices (which reproduce Polymarket's result in 98.7% of
markets). Polymarket's price is as accurate as a fair value computed from Binance second by second (Brier 0.158 vs
0.160), and buying when it looked stale lost on 15-minute markets out of sample (test −4.7%) and was flat on hourly
markets (test −0.2%). No edge for a trader without a speed advantage.

## Market making on BTC Up/Down (2026-12-29)

`python -m pwb mm-backtest` → `MARKET_MAKING.md`. Quoting both sides around the Binance fair value on the same
10,670 markets, counting only fills where a real taker traded strictly through our price, lost heavily out of sample
(15-minute: −$29,871 on $382,727 traded in test; hourly: −$6,959 on $101,773), positive on 2–5 of 23 test days.
Cause: adverse selection; takers who hit our quotes were right far more often than our fair value. No edge.

## How fast Polymarket catches up (2026-12-29)

`python -m pwb latency` → `LATENCY.md`. Over 41,355 sharp moves in the Binance-based fair value, Polymarket's
traded price caught up in a median of 1 s (15-minute) and 2 s (hourly). Reacting within ~2 s would have been
profitable; from 3 s on it was not. The window is at the resolution limit of the data and is a race against
existing bots.

## Tennis (2026-12-29)

`python -m pwb tennis-collect && python -m pwb tennis-analyse` → `TENNIS.md`. 56,193 resolved ATP, WTA and ITF
match-winner markets with every trade. An Elo rating built from earlier Polymarket results was far less accurate than
the price an hour before the match on every tour (Brier ATP 0.248 vs 0.217, WTA 0.239 vs 0.214, ITF 0.225 vs 0.194),
betting on Elo disagreements lost or was inconsistent out of sample, and favourites' prices were calibrated within a
few points with no stable direction. No edge, including the thin ITF tournaments.

## Esports (2026-12-29)

`python -m pwb esports-collect && python -m pwb esports-analyse` → `ESPORTS.md`. 29,398 resolved match markets
across 11 titles, same Elo method as tennis. Polymarket was more accurate than Elo on CS2, LoL, Dota 2, Valorant,
Rainbow Six, Overwatch, Call of Duty and Mobile Legends, and betting on disagreements lost. The exception is Honor of
Kings (Elo Brier 0.227 vs 0.236; +20% ROI over 177 small trades, CI barely above zero), which did not pass the
validation window and sits in markets with a few hundred dollars of volume: a weak candidate, not an edge.

## Honor of Kings paper test (started 2026-12-30)

`python -m pwb hok-paper`, run hourly by GitHub Actions. Records the bets the pre-registered rule in
`HOK_PAPER_RULES.md` would make at live prices, and settles them from Polymarket's results. Status: `HOK_PAPER.md`.
Paper only: no keys, no orders.

## NBA (2026-12-30)

`python -m pwb nba-collect && python -m pwb nba-analyse` → `NBA.md`. 1,942 resolved NBA games (Oct 2025 – Dec 2026,
median volume $1.66M) with every trade. Standard NBA Elo (K = 20, +100 for the home team, which is the second-named
side) was far less accurate than the price an hour before tip-off (Brier 0.225 vs 0.202), and betting on its
disagreements lost in every window (train −0.6%, validation −16.8%, test −10.6%). No edge.

## College basketball (2026-12-30)

`python -m pwb cbb-collect && python -m pwb cbb-analyse` → `CBB.md`. 9,335 resolved games (median volume $8.3k),
Elo with K = 30 and +100 for the home (second-named) team, fixed before looking at results. Polymarket was far more
accurate (Brier 0.176 vs 0.204) and betting on Elo's disagreements lost in every window (train −3.5% to −8.3% across
margins, validation −17.7%, test −30.2%). No edge.

## NHL (2026-12-30)

`python -m pwb nhl-collect && python -m pwb nhl-analyse` → `NHL.md`. 2,109 resolved games (median volume $372k),
Elo with K = 8 and +50 for the home team, fixed before looking at results. Polymarket was more accurate (Brier 0.239
vs 0.245). Betting only on large disagreements (≥ 12 points) passed the train/validation/test split, but on just 51
out-of-sample trades, with every confidence interval including zero and smaller margins losing: weak, not an edge.

NHL correction: after keying team names by nickname (Polymarket switched to full names on 2026-12-20), the
train/validation/test split no longer passes (1 test trade). No edge.
