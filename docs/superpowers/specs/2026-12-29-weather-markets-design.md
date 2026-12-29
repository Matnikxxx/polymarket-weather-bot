# Polymarket daily-temperature markets: research and backtest design

## Intent

Build a bot that specialises in one Polymarket market type, researches it in
depth, and backtests whether a real, repeatable edge exists before any trading.
If the first market type shows no edge after costs, record why and move on to
the next one. The goal is a data-backed edge that could eventually trade real
money.

## Goals

- Collect every resolved daily "Highest temperature in <city> on <date>" event:
  brackets, rules, resolution station, traded prices.
- Pair each market with the weather forecasts that were available at each
  point in time, and with the official observed outcome.
- Turn forecasts into a probability for each bracket and compare against the
  market price, after Polymarket fees and spread.
- Backtest a trading rule on real traded prices, causally, with honest results
  (including "no edge").
- If an edge survives, paper trade it live.

## Non-goals (for now)

- Real-money order placement, wallet keys, signing. Going live is a separate
  decision later, after paper results.
- Politics, sports, crypto markets (they are the fallback list, in that order:
  sports vs sharp odds, then short-term crypto).
- Paid data or services.

## Anti-goals

- A backtest that looks profitable because it peeks at the future (using a
  forecast issued after the decision time, or the final price).
- Fabricated or filled-in data presented as real.
- A strategy "found" by tuning on the same data it is scored on.

## Constraints

- Network: `polymarket-weather` environment allows Gamma, CLOB, Data API,
  Polymarket docs, Open-Meteo (forecast, historical-forecast, previous-runs,
  archive), Iowa Environmental Mesonet, api.weather.gov.
- The repo is public: no secrets, ever.
- Data facts found in recon (2026-12-29):
  - ~16,000 closed daily-temperature events (tag `daily-temperature`, id
    103040), from 2025-12-30, 30+ cities, 11 brackets each, $20k–80k volume
    per event. `/events` pages with limit > 50 need `Accept-Encoding: gzip`.
  - Resolution: highest temperature in the hourly "T" remark of routine METAR
    reports at a named airport station (e.g. LFPB for Paris), via
    aviationweather.gov. US cities use °F brackets, others °C.
  - Prices: `data-api.polymarket.com/v2/prices-history`; for old markets only
    3h and 12h buckets are permanent (finer data lasts 60–90 days).
  - Trades: `data-api.polymarket.com/v2/trades?condition=<id>` returns every
    trade with side, size, price, timestamp. This is the backtest price source.

## Approaches considered

1. **Weather markets, forecast vs market price (picked).** Many independent,
   daily-resolving markets; free physics-based forecasts with archived past
   runs; objective resolution. Trade-off: thin books cap bet size.
2. Sports vs sharp sportsbook odds. Historical odds mostly paid; pros already
   arbitrage the gap. Fallback #1.
3. Short-term crypto up/down. Free price data but the most bot competition and
   fees. Fallback #2.

Politics was dropped: too few resolved events to backtest.

## Design

1. **Collect** markets (Gamma), trades (Data API v2), observations (IEM METAR
   archive for the resolution station) and archived forecasts (Open-Meteo
   previous-runs / historical-forecast) into local files with provenance.
2. **Verify resolution**: recompute each event's winning bracket from METAR
   and compare with Polymarket's result; mismatches are recorded, not hidden.
3. **Model**: forecast max temperature plus a per-city, per-lead-time error
   distribution learned from past forecast errors only, converted to bracket
   probabilities.
4. **Backtest**: at each decision time use only forecasts issued and trades
   printed by then; buy a bracket when model probability exceeds the price by
   a margin covering fees and spread; fills at real traded prices with size
   limits; hold to resolution. Train/validation/test split by date, plus
   walk-forward.
5. **Report** calibration of the market itself and of the model, edge by city
   and lead time, P&L after costs. Honest verdict.
6. **Paper trade** only if the edge survives out of sample.

## Left to the builder

Language (Python), file layout, storage format, exact model form, bet sizing
rule, and which cities to start with.
