# Desktop validation — RangeForge 0.3.0

Build date: 2026-12-01. New desktop evidence is separate from the preserved 0.2 benchmark record.

## Verified

- Recovered the earlier RangeForge 0.2 engine, skill, tests and benchmark records. Worked on a separate copy; original outputs were preserved.
- **55 tests passed in 82.48 seconds**, zero skips, in a fresh Windows CPython 3.12.14 virtual environment. Includes TA-Lib 0.6.8 oracle checks, validation/future-data/cache regressions, lookback and warm-up invariants, HTTP requests, origin/token protection, real engine integration and ZIP exports. Exact dependency versions: requirements-desktop-verified.txt.
- Earlier engine-only check against the updated source: **46 passed in 25.32 seconds** in the prior isolated test environment.
- **Install-RangeForge.bat executed successfully twice**, first on a newly created environment and then reusing it. Both completed dependency checks and offline synthetic research/cache validation. No admin elevation or PowerShell activation was used by the installer.
- **Launch-RangeForge.bat executed successfully**, serving on 127.0.0.1 with a dynamically selected port. The real browser loaded the application.
- Browser checks: missing local data produced a clear error and no substituted results; explicit synthetic AAPL research ran all five modules with optional indicator studies; 127 selected daily sessions appeared with ATR/ADR values, synthetic warning, provenance and no promoted findings.
- Browser repeat: **verified cache hit**, identical displayed metrics; observed full run 33.234 seconds and cached refresh 10.947 seconds. Cache hits still validate and hash source files. These are one observed pair, not a performance benchmark.
- Browser ZIP download opened successfully: **7 files**, including detailed JSON and CSV tables; ZIP integrity passed and report synthetic flag was true.
- Actual application screenshots saved in screenshots/research.jpg and screenshots/ranges.jpg.
- Portable skill-format validation: **Skill is valid!** Python compilation passed before live testing; the full suite imported the final application.
- GitHub connected identity verified: **akashrupareliya**, ID 3735211. Local commit identity uses the verified login and its ID-based GitHub noreply address.

## Installation diagnostics and scope

The first attempt was blocked by this execution environment's network isolation. Streamlit package downloads then repeatedly timed out from the official package host. The final release removes Streamlit entirely: the UI uses Python's standard HTTP server and local HTML/CSS/JavaScript, with no web-framework dependency or telemetry. Engine versions remain pinned to the earlier verified stack.

A first HTTP test attempt was blocked by the execution environment's loopback restrictions (WinError 10013); the complete final suite passed with local network access allowed. This is not an application test failure being counted as a pass.

This is a **fresh virtual environment on an existing Windows host**, not a clean Windows VM. Host package caches were reused. This computer's ordinary Python command is a Windows Store alias, so initial setup used RANGEFORGE_PYTHON pointing to bundled CPython. That path is not embedded in the release. User-installed Python launcher/PATH discovery and Python 3.11/3.13 were not exercised here.

## Research and publication limits

All test prices are explicitly synthetic. No licensed real-market history, independent split validation, predictive edge or profitability was verified. The app integrates local CSV/Parquet imports, not an automatic market-data downloader. Quarterly expiration research requires a supplied verified calendar. Unknown holdings prevent unsupported ETF findings from promotion.

BENCHMARK.md preserves the previous competitor review and EVALS.md its protocol. Competitor platforms and a same-model AI skill trial were not run for this desktop release. No superiority claim is supported.

**GitHub source upload pending CLI authorization.** The repository was created through the authenticated browser as private at https://github.com/akashrupareliya/rangeforge. The connected GitHub tool returns 404 for this newly created private repository. Official GitHub CLI device authentication reached a consent page requesting additional workflow-file permission; that requires the user to authorize it. The repository is currently empty: no remote source commit is claimed. The verified portable release and local Git commit are ready.
