# Offline daily and weekday plans

Use `rangeforge.planner.range_plan(bars, symbol, session, as_of=..., provenance=...)` with a pandas frame containing date/open/high/low/close/volume. Provide a timezone-aware decision timestamp and a trading-session date. Keep raw exports private. No network or AI call is made by this function.

It excludes the target and later sessions before computing prior-close excursions, ATR14 and ADR20. It rejects stale or incomplete session coverage. The default 252-session lookback uses matching weekdays, falling back to all sessions with a warning below 20 observations. Warm-up requires earlier sessions too. Bounds use 80th-percentile historical excursions plus 0.15 ATR padding; they are acquisition limits, not an 80% forecast interval.

Return the symbol, session, anchor date, bounds, sample count, actual basis, ATR/ADR, input hash, provenance and warnings. Do not create an options table from a range alone. When actual contract observations exist, `select_contracts` enforces the envelope, observed-at cutoff, 3–7 calendar DTE and a 24-contract cap. Verify adjustment compatibility first; the selector does not establish it. Missing point-in-time delta is unsupported, not a reason to estimate delta from distance to spot.

MarketVault offers an offline CSV wrapper: `marketvault plan-file SYMBOL --file daily.csv --provenance provenance.json --session YYYY-MM-DD --as-of TIMESTAMP`. Its dependency is optional for direct Python planning.
