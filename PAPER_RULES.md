# Paper forward test: cheap YES (rule version 1, registered 2026-12-29)

Hypothesis (from the exploratory finding in LONGSHOT.md): in politics, geopolitics, world, economy and tech markets,
YES outcomes priced 5–20¢ win more often than their price implies.

Rule, fixed before any forward data exists:
- Markets: open Yes/No markets in those five Polymarket categories, accepting orders, volume ≥ $50,000.
- Timing: when the scheduled end date is 25–35 days away (horizon "30"), 5–9 days ("7") or 12 h–2 days ("1").
  At most one position per market per horizon (the first run that sees it in the window).
- Entry: the best YES ask on the live order book is in [0.05, 0.20). Paper-buy $10 by walking the asks from the
  cheapest (smaller if the book is thinner), plus the market's taker fee.
- Exit: held to resolution; P&L from Polymarket's resolution.
- No orders are ever placed. The ledger (`paper/ledger.jsonl`) is append-only.

Evaluation, fixed in advance: after at least 3 months and at least 150 settled positions, the rule counts as an edge
only if ROI > 0 and the lower end of the 90% interval (resampling whole events) is above 0. Otherwise it failed.
Changing the rule means a new rule version evaluated from its own start date only.

Run by hand every few days: `python -m pwb paper` (records and settles), then commit `paper/` and `PAPER.md`.
