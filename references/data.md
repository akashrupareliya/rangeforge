# Automatic historical data (0.4)

The desktop defaults to Yahoo Finance through yfinance, then an alternate Yahoo chart transport. Missing directories and validated history caches are created automatically. Set RANGEFORGE_DATA_DIR or the folder field to change storage; relative paths resolve beside the app. Research reuses cache; Refresh Data rechecks recent completed sessions and missing coverage. Five-minute history is limited to about 60 calendar days and hourly history to about 730, subject to provider availability. Only complete regular sessions pass validation. Daily research continues when optional intraday data is unavailable. See ../PROVIDER-VALIDATION.md.

## Advanced local import contract

# Input contract

Use `SYMBOL_1d.csv` / `SYMBOL_5m.csv` (or `.parquet`) alongside same-stem `.json` metadata. Parquet takes precedence if both exist. Daily columns: `date,open,high,low,close,volume`. Dates are YYYY-MM-DD exchange session labels. Intraday uses `timestamp` in place of date, with explicit timezone and **bar-end** labels. Five-minute bars must span the full regular session, including early closes, and no extended hours. Missing sessions, duplicates, off-grid timestamps and incomplete sessions fail validation. Never interpolate prices.

Metadata example (replace every value with truthful provenance):

```json
{"source":"your authorized provider/export","retrieved_at":"2026-12-01T20:00:00Z","adjustment":"split_adjusted_ohlcv","synthetic":false,"symbol":"AAPL","interval":"1d"}
```

For 5m add `"timestamp_convention":"bar_end"`. All OHLC must use the same split adjustment basis; volume must be adjusted reciprocally. Never mix raw open/high/low with dividend-adjusted close. The metadata is a provider assertion, not independently verified corporate-action evidence. Large discontinuities are flagged for inspection, not automatically repaired.

`Provider.load(symbol, interval)` is the replacement interface. The shipped provider reads local exports and makes no network requests. Data ownership and permissions remain with the provider. Never commit raw licensed candles, account records, credentials or vaults.

Expiration CSV columns: `date,source_url,verified_at`. Only manually verified quarterly equity expiration dates from Cboe/OCC are accepted. Do not substitute computed third Fridays, end-of-quarter expirations or AM-index last-trading dates. No calendar is bundled as verified history. Reference: https://www.optionseducation.org/referencelibrary/expiration-calendar and https://cdn.cboe.com/resources/options/Cboe2026OPTIONSCalendar.pdf . Verify holiday shifts against the original calendar graphic.

Exchange session implementation: XNYS in exchange_calendars, https://github.com/gerrymanoim/exchange_calendars . It is an open-source calendar implementation, not an exchange guarantee; future extraordinary closures require maintained calendar data. UTC storage, New York session assignment. Bars at the session close are valid bar ends.

Incremental ingestion helper `merge_incremental` merges corrections with new rows, then the caller must validate and save the full snapshot. Analysis reuses identical dataset/config/methodology hashes; changed data is recomputed for indicator continuity and correctness. There is no automatic remote incremental downloader in this release.
