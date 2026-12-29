# Project rules

* Research and paper trading only. No order placement, wallet keys, signing, or
  any secret in this repository (it is public). `tests/test_safety.py` enforces it.
* Backtests are causal: a decision at `t` uses only forecasts issued before `t`,
  trades printed before `t`, and error statistics from earlier target dates.
  Fills use only trades printed after `t`.
* Never fabricate data. Missing forecasts, stations or trades mean skip and
  count the reason. Synthetic test data stays in tests and is marked synthetic.
* P&L uses Polymarket's own resolution, never a recomputed value.
* Run `python -m pytest -q` before committing.
