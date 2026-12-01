# Methodology 0.2.0

## RangeIQ / WeekPulse
ATR14 seeds with the arithmetic mean of 14 true ranges with a previous close, then Wilder recurrence `(13*previous + TR)/14`. First-session TR is unavailable; first ATR is at zero-based index 14, matching TA-Lib default compatibility. ATR% is ATR/close*100. ADR20 is mean high-low over 20 sessions; ADR% normalizes that mean by current close. Range average percent is the arithmetic mean of range/low and range/high, each times 100. Upside/downside use session open as denominator. Gap uses previous completed regular close. An input must be continuous within its coverage; missing warmup is null.

Six calendar months define the recent report, relative to explicit as-of. Indicator warmup uses earlier available data. Weekly groups end Friday; completeness is checked against the full exchange week. Prior levels are available only from complete prior weeks. Weekday summaries are exploratory, never automatically promoted as advantages.

## TimeEdge / SignalLab
Five-minute bars end at observation time. Opening ranges become available only after 5/15/30 minutes. Intraday volume ratios compare cumulative volume at the same minute with the prior 20 completed sessions. VWAP uses typical price and bar volume, an approximation to trade-level VWAP. ADR consumption divides observed range by prior-session ADR20 and is not a forecast of remaining movement.

Post-observation excursions exclude the observation bar. They can be negative when every future price lies on the other side of the observation close. Forward close returns use exact same-session 5/15/30/60-minute offsets; near-close unavailable outcomes remain null. Never carry overnight outcomes into intraday horizons.

Hourly bars anchor at 09:30 New York (first completion 10:30). Only full 60-minute buckets are used; final 30-minute regular-day and early-close remnants are discarded. RSI14 uses those completed hourly closes and Wilder gain/loss; previous completed RSI may carry across session boundaries. Flat RSI is 0, matching TA-Lib (a convention, not a bearish inference). EMA5 seeds with the first five closes' arithmetic mean; daily opening distance uses the prior completed EMA, signed and absolute. Threshold pairs 55/45, 60/40, 65/35, 70/30, 75/25 are features, not approved strategies. v0.1 used different seeds/flat-RSI conventions; v0.2 changes the methodology hash and invalidates old caches.

## MarketSync / EvidenceGuard
Correlations are aligned **returns**, not price levels. Rolling correlation uses 20 observations (daily sessions or intraday bars). Beta is covariance/ETF variance. Missing pairs drop explicitly; no forward fills. Leveraged SOXL remains separate and cannot be promoted by the findings gate.

Chronological predictive comparison: expanding OLS own-return baseline versus own-return plus contemporaneously observed ETF return. First 50% trains; next three sixths test, with one complete session embargo before each test. Each fold uses no future training observations. The models predict 5/15/30/60-minute target returns; actual transaction execution is not modeled.

Squared-error differences average within sessions, then a deterministic circular moving-block bootstrap (five sessions, seed 17, 4999 repetitions) estimates uncertainty. Bonferroni-adjusted interval levels use the number of ETF/horizon experiments in that run. Finite bootstrap tail resolution, dependence assumptions and uncounted prior human exploration limit inferential claims. Repeated exploratory searches must not be relabeled independent confirmations.

Promotion requires all three positive folds, positive adjusted lower bound, at least 30 OOS sessions, >=2% relative MSE improvement, non-synthetic data, no unresolved target-constituent effect and no leveraged benchmark. One ETF-confirmation group prevents redundant findings; maximum five. Current ingestion lacks point-in-time holdings, so ETF constituent effects remain unresolved and those results are deliberately not promoted.

## WitchWatch
T-2 to T+2 are exchange session offsets from explicitly supplied official calendar dates. Controls use same weekday within +/-90 calendar days, same past-only 20-session SPY trend when available (explicit stock-trend fallback), and exclude all event windows. Report differences for range, prior-ATR-normalized range, upside, downside, gap and relative volume, plus final 30-minute range when intraday history is supplied. Event-block uncertainty remains exploratory. Sparse histories never become predictive claims.

## ResearchVault / TokenGuard
Versioned JSON, null for unavailable numbers, Parquet detail tables, DuckDB experiment index. Hash includes normalized input frames, provenance, config, as-of and methodology. Unchanged runs return the stored result. No AI SDK is included. Compact summaries exclude candle tables. A maximum character budget is an approximation, not a model-specific token guarantee.
