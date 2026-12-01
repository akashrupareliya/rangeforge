# Release limitations and acceptance status

Version 0.4 adds automatic cached Yahoo history to the local Windows interface to the independently indicator-tested 0.2 research foundation; it does not yet satisfy every production acceptance criterion in the original master specification. No actual profitability or live signal quality is established.

Implemented: local provider contract; strict regular-session validation; deterministic range, ATR/ADR, weekday/weekly, intraday observation features; daily/intraday ETF descriptive statistics; expanding OOS ETF forecasts vs own-return baseline; block uncertainty; sourced-calendar event analysis; conservative evidence filter; Parquet/DuckDB history; versioned JSON; compact model-free output; synthetic fixtures and tests.

Remaining before a production designation:

- Real-data acceptance tests with licensed five-year daily and 60–120-session intraday history, independently checked splits and source revisions.
- Independent-source failover and independently verified corporate-action adjustments. Yahoo transport fallback shares the same upstream service; see PROVIDER-VALIDATION.md.
- Point-in-time constituent weights and ex-target ETF returns; deeper redundancy tests beyond pairwise correlations and conservative grouping. SPY partial correlations, lag sweeps and conditional forward outcomes are implemented but exploratory.
- Formal OOS tests of combined EMA-distance/ETF-confirmation conditions and independent weekday advantages. Optional predeclared RSI/VWAP holdout studies are implemented; exhaustive optimization is intentionally absent.
- Verified earnings calendars and broader regime definitions. Expiration controls use past SPY trend when available, explicitly falling back to stock trend; late-session range is compared where intraday coverage permits.
- More deeply nested JSON schemas, concurrent-writer recovery and bootstrap/validation calibration. Distinct compact/full schemas and artifact-integrity validation are implemented.
- Independent validation of weekly and prior-level findings across provider histories. Weekly intraday extremes, first close-crossing outcomes and two-period weekday stability are implemented as exploratory statistics.

No live execution, options chains, orders, cloud services, auto-deployment or mandatory AI is included. The 0.4 desktop dashboard downloads historical data automatically and retains explicit local import support. Six-month data cannot establish a robust quarterly effect. Unknown holdings block ETF predictive findings by design. Synthetic demonstrations must always remain labeled.

The paired same-model AI evaluation is not run by explicit user choice. Tokenizer counts are input-text measurements, not billed/model-output usage or proof that a skill improves model performance. Competitor source review is not a comparative runtime benchmark; see BENCHMARK.md.
