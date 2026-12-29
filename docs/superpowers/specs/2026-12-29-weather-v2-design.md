# Weather markets v2: multi-model forecast and observed max-so-far

## Why
v1 (one public forecast model) was less accurate than the market at every lead (Brier 0.79–0.85 vs 0.41–0.70)
and had no edge. The market's advantage is better information: several models and, on the day, the temperatures
already observed. v2 adds both and is judged by the same causal backtest.

## Approved design
- Forecast: 8 Open-Meteo models (`ecmwf_ifs025, gfs_seamless, icon_seamless, ukmo_seamless, jma_seamless,
  meteofrance_seamless, gem_seamless, kma_seamless`), same lead rule `previous_day(k+1)`. Blend weights per
  (city, lead, model) ∝ 1 / mean squared error over target dates before the decision date (min 30 days, else the
  model is unused). Residual bias and spread of the blend come from the same earlier dates.
- Day-of (k = 0): max of METAR temperatures on the local date with timestamp before the decision time
  (`obs_so_far`). The final max cannot be lower, so the Normal is truncated below at it and renormalised.
- Everything else unchanged: decision times, limit-order fills, fees, Polymarket resolution, splits, walk-forward.
- Success bar: v2 Brier beats the market on validation and test; only then does backtest P&L count, and it must be
  positive in most walk-forward months.

## Not in v2
A later same-day decision time (needs a new trade download); added only if v2 gets close.

## Plan (TDD, one commit per step)
1. `forecasts.forecast_max_series(..., model=None)` passes `models=`; `MODELS` tuple. Test: param sent.
2. `pwb/enrich.py` + `python -m pwb enrich`: adds `fc_models {model: {lead: max °C}}` and `obs_so_far {k: °C|None}`
   to each usable event in `data/events.jsonl` (atomic rewrite). Test: `obs_so_far` excludes reports at/after t
   and from other local dates.
3. `model.Blend(events).stats(city, lead, before, fc_models_of_event) -> (forecast, bias, sigma, n) | None` and
   `bracket_probs(..., floor_c=None)`. Tests: weights favour the historically better model; causal; truncation
   gives zero mass below the floor and sums to 1; floor far above the mean puts all mass on its bracket.
4. `backtest.run(..., model="v2")`, `report` compares market / v1 / v2. Tests: v2 path trades on synthetic data;
   floor removes a bracket that is already impossible.
5. Real run: enrich, backtest v1 and v2, report, commit results.
