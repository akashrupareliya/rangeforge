# RangeForge 0.5 — range-guided data research

Enter a US stock or ETF ticker and click **Research**. The app downloads missing history from Yahoo Finance, includes applicable benchmark ETFs, caches validated data and calculates research locally. No AI key or model API is used.

## Install and launch on Windows

1. Install 64-bit Python **3.11–3.13** from https://www.python.org/downloads/windows/ and enable the Python launcher or PATH option.
2. Extract the Windows ZIP into a writable folder. Do not run inside the ZIP.
3. Double-click **Install-RangeForge.bat**, then **Launch-RangeForge.bat**.
4. Leave **Automatic · Yahoo Finance** selected, enter a ticker and click **Research**. No JSON files or data preparation are needed.

The installer is repeatable, creates an isolated environment and validates imports, offline calculations and caching. It needs internet for initial dependency installation. No administrator rights or PowerShell activation are required. The app opens a loopback-only browser address. Keep its console window open; Ctrl+C stops it.

## Automatic data architecture

- Default provider: **Yahoo Finance through yfinance 0.2.66**. An alternate Yahoo chart endpoint is attempted if the first adapter fails or returns invalid data. Both use Yahoo upstream; this is transport fallback, not a guarantee of independent-source availability. Network failures and invalid tickers produce clear errors or explicitly stale cached data, never generated prices.
- The provider list is configurable with `RANGEFORGE_PROVIDERS=yfinance,yahoo-chart` (default), `yfinance`, or `yahoo-chart`.
- Default storage is **data/market relative to the extracted application**. Directories are created automatically. Set `RANGEFORGE_DATA_DIR` or the advanced data-folder field to reuse a persistent folder across versions. Relative paths resolve beside the application, not against the current terminal directory.
- Each ticker/interval has an atomic local cache with provenance, retrieval time, requested coverage and an integrity digest. Research reuses available observations. Missing ranges are fetched; a short recent overlap checks revisions when a new session appears, after 24 hours, or when **Refresh Data** is clicked. Split-adjustment changes invalidate affected history and trigger a rebuild rather than mixing price bases.
- Short unavailable prefixes (for example, pre-IPO history) are not repeatedly requested on every click. Provider failures do not overwrite a usable cache. Stale-cache use is explicitly labeled.
- Daily requests include **200 extra calendar days** of warm-up before the chosen lookback. Quarterly-expiration mode requests at least five years plus warm-up; its event calendar still requires verified dates.
- Benchmarks download automatically. Known mappings include GOOGL → QQQ/SPY/XLC; AAPL → QQQ/SPY/XLK; NVDA → QQQ/SPY/SOXX/SMH/SOXL; TSLA → QQQ/SPY/XLY. Other US stocks/ETFs default to SPY/QQQ, excluding the target itself. Overrides are supported. Mappings are research associations, not point-in-time holdings assertions.

## Coverage and safeguards

Yahoo generally limits five-minute data to the recent **60 calendar days**, and hourly data to approximately **730 days**. The adapter stays inside these limits; actual delivered coverage may be shorter. Only complete regular exchange sessions are analyzed, with a 20-minute post-close availability buffer. DST, holidays and early closes use the exchange calendar.

Incomplete intraday sessions are excluded and reported. To preserve indicator continuity, the engine uses the latest contiguous complete intraday block. Partial closing hourly bars are discarded. Hourly history is separate, can provide descriptive RSI with warm-up, and is never upsampled or presented as five-minute timing data.

Daily and intraday series are reconciled. If they disagree, affected five-minute research is marked unavailable while supported daily research completes. This can happen with free provider auction/correction differences; it does not justify inventing bars or weakening the core validation. All seven requested live-ticker tests completed daily research, but live intraday limitations are documented in the validation report.

The interface displays source, actual coverage, last refresh, cache status, research availability, and download/calculation progress. Detailed ZIP exports include `data-access.json` alongside the report and tables.

Yahoo is a free personal-research source, not an exchange-certified feed or an availability SLA. OHLC uses Yahoo's split-adjusted series with `auto_adjust=False`; dividend-adjusted close and automatic price repair are not used. Corporate-action correctness remains provider asserted. Provider terms and redistribution rights still apply. No raw downloaded market history is shipped or committed.

## Research modules

RangeIQ: ATR14, ADR20, ranges and directional frequencies. WeekPulse: weekday and weekly distributions. MarketSync: return correlation, exploratory lead–lag and separately gated forward experiments. TimeEdge: complete five-minute timing. WitchWatch: sourced quarterly-expiration studies. Optional bounded RSI/VWAP studies remain available.

No monthly/month-end module, trade execution, options-profit estimation, AI request or silent synthetic substitution exists. **Synthetic demo** is an explicit separate choice. Manual CSV/Parquet import remains available under **Local file import (advanced)**; its contract is in [references/data.md](references/data.md).

## Updates and removal

Stop the old app. Extract the new ZIP into a different folder and run its installer. To preserve your cache, set `RANGEFORGE_DATA_DIR` to the existing data folder or copy `data/market` into the new release. Never copy a virtual environment between folders. For repair, rerun Install; rename a broken `.venv` before reinstalling if necessary.

To uninstall, stop the app and delete its extracted folder after backing up desired data. A configured external data folder is left intact. No service or scheduled task is installed. An optional desktop shortcut can point to Launch-RangeForge.bat.

## Verification, skill and source

See [PROVIDER-VALIDATION.md](PROVIDER-VALIDATION.md) for 0.4 acceptance evidence. Historical desktop and benchmark records are preserved separately; they are not claims of fresh testing. The portable [SKILL.md](SKILL.md), shared Python engine, scripts, references and schemas remain organized in this repository.

Tests: `.venv\Scripts\python.exe -m pytest -q`. Optional independent numerical checks use TA-Lib 0.6.8. No claims of profitable predictions or superiority over other research tools are made.

Provider references: [yfinance history API](https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.history.html) and [upstream history implementation/limits](https://github.com/ranaroussi/yfinance/blob/main/yfinance/scrapers/history.py).

## Range-first acquisition (0.5)

The new `rangeforge.planner.range_plan` uses only completed prior sessions to compute a historical download envelope. Defaults: same-weekday excursions, 80th percentile, plus 0.15 ATR padding. Insufficient weekday samples fall back explicitly to all prior sessions. This is not a calibrated forecast.

`select_contracts` retains only evidenced contracts inside the range and DTE window, with a 24-contract default cap. Missing point-in-time delta is never inferred from moneyness. Historical options selection requires verified compatible price adjustments.

[MarketVault](https://github.com/akashrupareliya/marketvault) provides the new dashboard, selective data ingestion, SDK, API and MCP interfaces around this shared planner. The existing RangeForge desktop remains available. No public market-data archives are redistributed.
