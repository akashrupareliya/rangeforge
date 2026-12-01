# Provider validation — 0.4.0

December 1, 2026. Real Yahoo downloads, not synthetic fixtures: GOOGL, AAPL, NVDA, TSLA, SPY, QQQ and SOXX completed daily research from an initially empty cache. Mapped benchmark downloads included QQQ, SPY, XLK, XLC, SOXX, SMH and SOXL. Six-month runs retrieved 200 additional calendar days for warm-up. Daily coverage included 263 sessions; hourly and five-minute coverage was shorter and explicitly reported.

Yahoo returned incomplete intraday sessions and daily/intraday OHLC mismatches. Strict validation excluded affected intraday research while completing daily calculations. Independently available hourly observations are descriptive, never substituted for five-minute observations. Predictive findings remain subject to sample and out-of-sample gates; successful downloading is not proof of predictive value.

The automatic fallback is a second Yahoo chart transport, not a separately licensed independent provider. Both can fail during Yahoo outages or restrictions. Failures retain validated cache, label stale/unavailable data and never generate replacement prices. Yahoo historical OHLC split treatment is provider asserted; no dividend-adjusted close is substituted. New splits or large overlap revisions trigger a cache rebuild.

Coverage: conservative requests within Yahoo's approximately 60-day five-minute and 730-day hourly limits, with complete regular sessions only. Published yfinance implementation: https://github.com/ranaroussi/yfinance/blob/main/yfinance/scrapers/history.py . Yahoo availability, licensing and rate limits can change; historical data is for personal research and is not redistributed in this release.

Automated regression coverage includes incremental trailing downloads, fresh cache reuse, refresh overlap, split rebuilds, alternate-provider fallback, stale-cache survival, invalid OHLC rejection, missing intraday, class-share symbols, portable paths, and cache corruption recovery. Live checks and relocated Windows packaging checks are recorded below when completed.

## Completed Windows checks

- Final regression: **62 passed in 131.88 seconds**, including existing engine and desktop security checks.
- Extracted the Windows ZIP into a different folder containing spaces; created a fresh Python 3.12.14 virtual environment using Install-RangeForge.bat. Dependency checks and installer self-test passed. This used the installed supported Python runtime on this Windows machine, not a pristine Windows VM or all three supported Python versions.
- From a completely empty default data/market directory, exercised the extracted app through real local HTTP requests for all seven required tickers. All daily results passed and were explicitly non-synthetic. Automatic benchmark data was validated.
- Repeated GOOGL produced cache hits with zero download windows. Refresh requested only the recent overlapping sessions. Detailed ZIP download included data-access.json. Direct live alternate Yahoo-chart download passed.
- Visually tested GOOGL Research and Refresh Data in the extracted app. Progress displayed the exact requested date window; results displayed Yahoo provenance, coverage, refresh time, cache status and validated research. Screenshot: screenshots/research-040.jpg.
- No raw provider candles, credentials or virtual environments are included in the source/release. VALIDATION-0.4.0.json retains aggregate acceptance evidence only.
- Re-running the extracted Windows installer passed again with its existing provider cache preserved. No PowerShell activation was used.
