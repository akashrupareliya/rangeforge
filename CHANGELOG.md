# Changes

## 0.5.0 - 2026-12-03
- Added a shared causal daily/weekday range acquisition planner and bounded observed-contract selection.
- Excludes future candles, stale sessions, distant strikes and unverified point-in-time delta.
- MarketVault integration uses this engine without duplicating indicator mathematics.
- Combined RangeForge / MarketVault regression: 74 passed. This version does not claim real historical options backtest acceptance.
