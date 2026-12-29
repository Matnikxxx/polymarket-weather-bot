# Daily-temperature markets: data, model and backtest — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Collect resolved Polymarket daily-temperature markets with their trades, station observations and archived forecasts, then backtest whether forecast-based bracket probabilities beat market prices after fees.

**Architecture:** A small Python package `pwb/`: one module per data source (Gamma markets, Data API trades, IEM METAR, Open-Meteo previous runs), all through one caching HTTP client; a model module turning a forecast into bracket probabilities with causally-learned error statistics; a backtest module that decides at fixed local times and fills only against real trades printed after the decision. A CLI drives collect → backtest → report. Paper trading is a later plan, only if the test window shows an edge.

**Tech Stack:** Python ≥ 3.11 (stdlib `zoneinfo`, `math.erf`), `requests`, `numpy`, `pytest`. No other dependencies.

**Spec:** `docs/superpowers/specs/2026-12-29-weather-markets-design.md`

## Global Constraints

- Read-only public endpoints only. No order placement, wallet keys, signing, or any secret in the repo (the repo is public). `tests/test_safety.py` enforces it.
- Hosts: `gamma-api.polymarket.com`, `data-api.polymarket.com`, `mesonet.agron.iastate.edu`, `previous-runs-api.open-meteo.com` (others in the environment are optional).
- Gamma `/events` with `limit > 50` requires header `Accept-Encoding: gzip`. Daily-temperature tag id: `103040`.
- Trades: `GET https://data-api.polymarket.com/v2/trades?condition=<conditionId>&limit=1000`, page with `offset` while `pagination.has_more`. The `event_slug` filter is silently ignored: never use it.
- Observations: `GET https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=<ICAO>&data=metar&year1..day2&tz=Etc/UTC&format=onlycomma&report_type=3` (routine reports only, i.e. no SPECI). Station metadata: `https://mesonet.agron.iastate.edu/api/1/station/<ICAO>.json` → `data[0].latitude/longitude/tzname`.
- Forecasts: `GET https://previous-runs-api.open-meteo.com/v1/forecast?latitude&longitude&hourly=temperature_2m_previous_dayN&start_date&end_date&timezone=<tzname>`.
- Taker fee per fill: `fee_usd = shares × 0.01 × p × (1 − p)` (Polymarket weather `feeSchedule.rate = 0.01`, `exponent = 1`, taker only). Read `rate` from the market's `feeSchedule` when present, else 0.01.
- Resolution rule (markets with a METAR description): max over routine METARs whose UTC time, converted to the station's local time, falls on the target date; value from the RMK `T` group (`T` + sign digit + 3 digits tenths °C) else the body `TT/DD` group (`M` = negative, whole °C). °C markets: round half up to an integer. °F markets: `F = C × 9/5 + 32`, then round half up. Older markets (Wunderground-sourced) used a different rule: they are kept, flagged `rule="wunderground"`.
- P&L ground truth is Polymarket's own resolution (`outcomePrices == ["1","0"]` on the winning bracket), never the recomputed value.
- Causality: a decision at time `t` uses only forecasts whose run finished before `t`, trades with `timestamp < t`, and error statistics from target dates `≤ decision local date − 1`. Fills use trades with `t ≤ timestamp < t + 3600`.
- No fabricated data: a missing forecast, station or trade window means skip and count the reason; nothing is filled in.
- Raw HTTP responses are cached under `data/raw/` (git-ignored); derived datasets under `data/` (git-ignored); results under `results/` (committed).

## Review Focus

1. Brackets in both formats (`"6°C or below"`, `"7°C"`, `"16°C or higher"`, `"59°F or below"`, `"60°F to 61°F"`, `"78°F or higher"`) and negative values (`"-3°C"`) — parse to exact half-open intervals in °C. Test in Task 2.
2. Daylight-saving days and stations west of UTC: an observation at 03:30Z belongs to the previous local date in New York. Test in Task 3.
3. Lead-time leakage: the forecast used for a decision at D−k 12:00 local must be `previous_day(k+1)`, never `previous_day(k)`. Test in Task 4.
4. A bracket with no trades in the fill hour: no trade, counted as `no_fill`, never filled at the reference price. Test in Task 5.
5. Interrupted collection: re-running `collect` reuses cached responses and does not refetch or duplicate. Test in Task 1.

---

### Task 1: Package, caching HTTP client, safety test

**Files:**
- Create: `pyproject.toml`, `.gitignore` (`data/`, `__pycache__/`, `.pytest_cache/`), `pwb/__init__.py`, `pwb/http.py`, `tests/test_http.py`, `tests/test_safety.py`, `CLAUDE.md` (the Global Constraints' safety, causality and no-fabrication lines, plus "run `python -m pytest -q` before committing")

**Interfaces:**
- Produces: `class Client(cache_dir: str = "data/raw", session=None, min_interval_s: float = 0.15)` with `get_json(url: str, params: dict | None = None, cache: bool = True) -> dict | list`. Cache key = sha256 of `url + sorted(params)`; file `<cache_dir>/<key>.json`. Always sends `Accept-Encoding: gzip`. Retries 429/5xx/connection errors 4 times with backoff 1,2,4,8 s, then raises `HttpError(url, status)`. 4xx other than 429 raise immediately. Responses with an `"error"` key and HTTP 200 are returned (callers decide).

- [ ] **Step 1: Write failing tests** in `tests/test_http.py` with a fake session counting calls:
  - `test_second_call_uses_cache`: two `get_json` calls with the same url/params → fake session called once; result equal.
  - `test_retries_then_succeeds`: fake returns 503, 503, 200 → result returned, 3 calls (patch sleep).
  - `test_gzip_header_sent`: fake records headers; `headers["Accept-Encoding"] == "gzip"`.
  - `test_404_raises_without_retry`: raises `HttpError`, 1 call.
- [ ] **Step 2:** `python -m pytest -q tests/test_http.py` → FAIL (import error).
- [ ] **Step 3: Implement `pwb/http.py`.** Write the cache file atomically (write temp, `os.replace`).
- [ ] **Step 4: Write `tests/test_safety.py::test_no_trading_code`**: scan `pwb/**/*.py` for the regexes `private_key`, `api_key`, `secret`, `sign_?order`, `post_?order`, `/order`, `eth_account`, `py_clob_client` (case-insensitive) → no matches.
- [ ] **Step 5:** `python -m pytest -q` → all PASS.
- [ ] **Step 6: Commit** `git add -A && git commit -m "Package skeleton, caching HTTP client, safety test"`.

### Task 2: Markets: fetch and parse events

**Files:**
- Create: `pwb/markets.py`, `tests/test_markets.py`, `tests/fixtures/event_paris_c.json`, `tests/fixtures/event_austin_f.json`, `tests/fixtures/event_nyc_wu.json` (trimmed real Gamma responses: fetch `/events?slug=highest-temperature-in-paris-on-december-28-2026`, `...-austin-on-december-30-2026`, `...-nyc-on-december-30`, keep fields used)

**Interfaces:**
- Consumes: `Client.get_json`.
- Produces:
  - `@dataclass Bracket: label: str; lo_c: float; hi_c: float; condition_id: str; yes_token: str; no_token: str; won: bool | None; fee_rate: float` — `[lo_c, hi_c)` in °C of the *unrounded* true value (`-inf`/`inf` for open ends).
  - `@dataclass Event: slug: str; city: str; date: datetime.date; station: str | None; unit: "C" | "F"; rule: "metar" | "wunderground"; created_ts: int; end_ts: int; brackets: list[Bracket]`
  - `parse_bracket(label: str) -> tuple[float, float, str]` (lo_c, hi_c, unit)
  - `parse_event(raw: dict) -> Event | None` (None + logged reason if not a daily-temperature event)
  - `fetch_closed_events(client, tag_id: int = 103040, page: int = 100) -> Iterator[dict]` paging `offset` with `closed=true&order=endDate&ascending=true` until an empty page.
- Bracket intervals: °C integer `v` → `[v − 0.5, v + 0.5)`; °C `"v or below"` → `(-inf, v + 0.5)`; `"v or higher"` → `[v − 0.5, inf)`. °F `"a to b"` → `[(a − 0.5 − 32)·5/9, (b + 0.5 − 32)·5/9)`, same open-end rules. City = slug text between `highest-temperature-in-` and `-on-`. Date from slug (year missing in early slugs → year of `endDate`). Station = first `\(([A-Z]{4})\)` in description, else `/([A-Z]{4})(?=[/?]|$)` in `resolutionSource`, else None. `rule="metar"` if the description contains `METAR`, else `"wunderground"`. `won` = `outcomePrices[0] == "1"` when the market is closed, else None. `created_ts` = earliest market `startDate`.

- [ ] **Step 1: Failing tests:**
  - `test_parse_bracket_celsius`: `parse_bracket("7°C") == (6.5, 7.5, "C")`; `"6°C or below" → (-inf, 6.5, "C")`; `"16°C or higher" → (15.5, inf, "C")`; `"-3°C" → (-3.5, -2.5, "C")`.
  - `test_parse_bracket_fahrenheit`: `"60°F to 61°F"` → `(approx((59.5-32)*5/9), approx((61.5-32)*5/9), "F")`; `"59°F or below"` → `(-inf, approx((59.5-32)*5/9), "F")`.
  - `test_parse_event_paris`: 11 brackets, station `"LFPB"`, unit `"C"`, rule `"metar"`, exactly one `won`, which is `"12°C"`; brackets are contiguous (`b[i].hi_c == b[i+1].lo_c`).
  - `test_parse_event_austin`: station `"KAUS"`, unit `"F"`.
  - `test_parse_event_old_wunderground`: rule `"wunderground"`, station `"KLGA"` (from the resolution source URL), date `2025-12-30`.
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3: Implement `pwb/markets.py`.**
- [ ] **Step 4:** run → PASS.
- [ ] **Step 5: Commit.**

### Task 3: Observations: METAR parsing, daily max, resolution check

**Files:**
- Create: `pwb/metar.py`, `tests/test_metar.py`

**Interfaces:**
- Produces:
  - `metar_temp_c(raw: str) -> float | None` (T group in tenths, else body group, else None)
  - `daily_max_c(rows: list[tuple[datetime, str]], date: date, tz: str) -> float | None` (rows = UTC valid time, raw METAR)
  - `resolve_bracket(max_c: float, brackets: list[Bracket], unit: str) -> int` (index; applies the round-half-up rule in the market's unit, then picks the containing bracket)
  - `fetch_routine_metars(client, station: str, date: date, tz: str) -> list[tuple[datetime, str]]` (request UTC days date−1 … date+1, `report_type=3`, parse CSV)
  - `station_meta(client, station: str) -> dict` with keys `lat, lon, tz`.

- [ ] **Step 1: Failing tests:**
  - `test_t_group_preferred`: `metar_temp_c("KLGA 281551Z 31012KT 10SM FEW250 06/M08 A3012 RMK AO2 SLP199 T00561078") == 5.6`.
  - `test_body_group_and_negative`: `"LFPB 280100Z AUTO 24010KT 5000 OVC008 M11/M17 Q1021" → -11.0`; no temperature → None.
  - `test_local_date_boundary_new_york`: rows at `2026-07-04T03:30Z` (23:30 local on 07-03, temp 30) and `2026-07-04T15:00Z` (temp 25) → `daily_max_c(rows, date(2026,7,4), "America/New_York") == 25.0`.
  - `test_round_half_up`: °C brackets, `resolve_bracket(16.5, ...)` picks `"17°C"`; `-8.5` picks `"-8°C"`; °F: `-22.5°C` (−8.5 °F) picks the bracket containing −8 °F; `17.8°C` (64.04 °F) picks `"64°F to 65°F"`.
- [ ] **Step 2:** run → FAIL.
- [ ] **Step 3: Implement `pwb/metar.py`.** Round half up = `math.floor(x + 0.5)`.
- [ ] **Step 4:** run → PASS.
- [ ] **Step 5: Commit.**

### Task 4: Archived forecasts with causal lead mapping

**Files:**
- Create: `pwb/forecasts.py`, `tests/test_forecasts.py`

**Interfaces:**
- Produces:
  - `lead_for_decision(k: int) -> int` returns `k + 1` (decision at local 12:00 on date D−k uses `previous_day(k+1)`: each hourly value of D comes from a run issued ≥ 24·(k+1) h before that hour, so the latest one, for 23:00 on D, was issued by 23:00 on D−k−1; even with a 6 h publication lag it is out before D−k 12:00).
  - `forecast_max_c(client, lat: float, lon: float, tz: str, date: date, lead: int) -> float | None` — max of hourly `temperature_2m_previous_day{lead}` over the 24 local hours of `date`; None if any hour is null.
  - `DECISION_DAYS = (2, 1, 0)` and `decision_ts(date: date, k: int, tz: str) -> int` (epoch s of D−k 12:00 local).
- [ ] **Step 1: Failing tests:**
  - `test_lead_never_equals_k`: `[lead_for_decision(k) for k in DECISION_DAYS] == [3, 2, 1]`.
  - `test_forecast_max_uses_requested_lead`: fake client returns hourly arrays for `previous_day2` (max 12.8) and `previous_day1` (max 13.5); `forecast_max_c(..., lead=2) == 12.8`; the request params contain `temperature_2m_previous_day2` and `timezone=Europe/Paris`.
  - `test_null_hour_returns_none`.
  - `test_decision_ts_dst`: `decision_ts(date(2026,3,9), 1, "America/New_York") == int(datetime(2026,3,8,12,tzinfo=ZoneInfo("America/New_York")).timestamp())` (8 March 2026 is the US DST switch day).
- [ ] **Step 2–5:** fail → implement → pass → commit.

### Task 5: Trades and the fill model

**Files:**
- Create: `pwb/trades.py`, `tests/test_trades.py`

**Interfaces:**
- Produces:
  - `fetch_trades(client, condition_id: str) -> list[dict]` — all pages, each trade reduced to `{"ts", "token", "side", "price", "size"}`, sorted by ts.
  - `ref_price(trades, token: str, t: int) -> float | None` — price of the last trade of `token` with `ts < t`.
  - `fill_buy(trades, token: str, t: int, max_usd: float, window_s: int = 3600) -> tuple[float, float] | None` — walks trades of `token` with `side == "BUY"` and `t ≤ ts < t + window_s` in time order, taking each trade's price for up to its size until `max_usd` is spent; returns `(shares, avg_price)` or None if no such trade.
  - `fee_usd(shares: float, price: float, rate: float = 0.01) -> float` = `shares × rate × price × (1 − price)`.
- [ ] **Step 1: Failing tests:**
  - `test_ref_price_is_strictly_before_t`: trades at t−10 (0.30) and t (0.40) → 0.30.
  - `test_fill_walks_real_buys_only`: BUY 10 @0.30 at t+5, SELL 50 @0.20 at t+6, BUY 100 @0.35 at t+7, `max_usd=10` → shares `10 + (10 − 3)/0.35`, avg price `10 / shares`.
  - `test_no_trades_in_window_is_none`: only a BUY at t+3600 → None.
  - `test_fee_formula`: `fee_usd(100, 0.5) == 0.25`; `fee_usd(100, 0.3) == approx(0.21)`.
  - `test_fetch_trades_pages_by_offset`: fake client, 2 pages (`has_more` true then false) → all trades, requests used `condition=` and offsets 0, 1000.
- [ ] **Step 2–5:** fail → implement → pass → commit.

### Task 6: Collect command and dataset

**Files:**
- Create: `pwb/collect.py`, `pwb/__main__.py`, `tests/test_collect.py`

**Interfaces:**
- Consumes: Tasks 2–5.
- Produces: `python -m pwb collect [--cities nyc,london,...] [--top-cities 8] [--since YYYY-MM-DD]` writing `data/events.jsonl`, one line per event: the `Event` fields plus `meta {lat, lon, tz}`, `obs_max_c`, `resolved_idx_recomputed`, `forecasts {"1": x, "2": x, "3": x}` (lead → max °C or null), and per bracket `trades` (from `fetch_trades`). Writes `results/collection_summary.json`: events per city, skip counts by reason (`no_station`, `no_meta`, `no_obs`, `no_forecast_lead_N`, `no_trades`), and the resolution check: count and rate of `resolved_idx_recomputed != winner` split by `rule`. `--top-cities` picks the cities with most total volume among closed events. Reruns resume from the cache (Task 1).
- `collect_event(client, raw: dict) -> dict | None` is the per-event function the CLI maps over.
- [ ] **Step 1: Failing test** `test_collect_event_end_to_end` with a fake client serving the Paris fixture, a 3-row METAR CSV, a station JSON, forecast JSON for leads 1–3 and one trades page: output has 11 brackets with trades, `obs_max_c` from the METARs, `forecasts` keys `"1","2","3"`, and `resolved_idx_recomputed` equal to the index of `"12°C"`.
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Real run:** `python -m pwb collect --top-cities 8` (expect a long first run; it resumes). Check `results/collection_summary.json` exists and the METAR-rule mismatch rate is printed. Commit code and `results/collection_summary.json`.

### Task 7: Probability model and calibration

**Files:**
- Create: `pwb/model.py`, `tests/test_model.py`

**Interfaces:**
- Produces:
  - `class ErrorStats` built from `events: list[dict]`; `stats(city: str, lead: int, before: date) -> tuple[float, float, int] | None` → `(bias, sigma, n)` of `obs_max_c − forecast` over events of that city and lead with `date < before`; None if `n < 30`. Sigma floor 0.5 °C.
  - `bracket_probs(forecast_c: float, bias: float, sigma: float, brackets: list[Bracket]) -> list[float]` — Normal(`forecast_c + bias`, `sigma`) mass on each `[lo_c, hi_c)` via `math.erf`; sums to 1.
  - `brier(probs: list[float], won_idx: int) -> float`.
  - `calibration(pairs: list[tuple[float, bool]], bins: int = 10) -> list[dict]` (`bin_lo, bin_hi, n, mean_p, freq`).
- [ ] **Step 1: Failing tests:**
  - `test_probs_sum_to_one_and_peak_at_forecast`: Paris brackets, forecast 12.0, bias 0, sigma 1 → sum `approx(1)`, argmax is `"12°C"`, P(`"12°C"`) `approx(0.3829, abs=1e-3)`.
  - `test_error_stats_is_causal`: events for dates Jan 1–40 with error = day number; `stats(city, 1, before=date(.., Feb 1))` uses only the 31 January days (n = 31) and bias = 16.
  - `test_error_stats_needs_30`: 29 prior events → None.
  - `test_brier`: `brier([0.5, 0.5], 0) == 0.5`.
- [ ] **Step 2–5:** fail → implement → pass → commit.

### Task 8: Backtest, splits, walk-forward, report

**Files:**
- Create: `pwb/backtest.py`, `pwb/report.py`, `tests/test_backtest.py`

**Interfaces:**
- Consumes: Tasks 4, 5, 7 and `data/events.jsonl`.
- Produces:
  - `run(events: list[dict], margin: float, stake_usd: float = 10.0, start: date | None = None, end: date | None = None) -> dict` → `{"trades": [...], "metrics": {...}}`.
    For each event with target date in `[start, end)`, each `k in DECISION_DAYS` with `decision_ts > created_ts`, and lead `lead_for_decision(k)` with a forecast and `ErrorStats.stats(city, lead, before=decision local date)`: compute `bracket_probs`. For each bracket and side (YES token with p, NO token with 1 − p): reference price from `ref_price`; if `p_side − ref ≥ margin`, `fill_buy(..., max_usd=stake_usd)`; skip if `p_side − avg_price − fee_per_share < margin`. At most one position per event per side-bracket. Payout: shares × 1 if that side won (Polymarket resolution), else 0. Record `no_fill` counts.
    Metrics: `n_trades, staked, fees, pnl, roi, win_rate, avg_edge_at_entry, no_fill`, by city and by `k`.
  - `splits(events) -> dict` by target date: first 50% train, next 25% validation, last 25% test.
  - `python -m pwb backtest`: choose `margin` from `(0.03, 0.05, 0.08, 0.12)` by train P&L; report it on validation; run the test window once with that margin. Walk-forward: monthly folds, margin chosen on all prior months. Writes `results/backtest.json`.
  - `python -m pwb report`: writes `RESEARCH.md` with the collection summary, market calibration (last trade price before `decision_ts` for k = 1 vs outcome), model calibration and Brier vs market Brier by lead, backtest tables per window, walk-forward folds, and a one-paragraph verdict. Every number comes from `results/*.json`.
- [ ] **Step 1: Failing tests** (synthetic events built in the test, marked `synthetic=True`, never written to `data/`):
  - `test_no_lookahead`: changing every trade with `ts ≥ decision_ts + 3600` and every event with date after the target leaves that event's trades identical.
  - `test_pnl_accounting`: one event, model certain of a bracket priced 0.40 with a BUY of 100 shares @0.40 in the fill hour, stake 10 → shares 25, fee `25 × 0.01 × 0.4 × 0.6`, pnl `25 − 10 − fee` when won.
  - `test_no_fill_counted`: no BUY in the fill hour → 0 trades, `no_fill == 1`.
  - `test_margin_blocks_small_edges`: model p 0.43 vs ref 0.40, margin 0.05 → 0 trades.
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5: Real run:** `python -m pwb backtest && python -m pwb report`. Commit code, `results/`, `RESEARCH.md`. The verdict states plainly whether the test window and walk-forward are positive after fees, with trade counts.

---

## After this plan

If the test window and most walk-forward folds are positive with a meaningful trade count, the next plan adds live paper trading on the same rule (live forecasts, live order books, no orders). If not, `RESEARCH.md` records why, and the next market (sports vs sharp odds) gets its own design.
