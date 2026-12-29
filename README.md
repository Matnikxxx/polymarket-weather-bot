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
