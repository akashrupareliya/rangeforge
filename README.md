# RangeForge — local Windows research

**Version 0.3.0 · Research. Refine. Validate.**

A lightweight local browser application using the existing RangeForge Python engine and Agent Skill. Routine research makes **zero AI calls**. No API key, admin rights, PowerShell activation, Git or subscription is required. Internet is needed to install dependencies; research itself reads local files.

## Double-click setup

1. Install **64-bit Python 3.11–3.13** from [python.org](https://www.python.org/downloads/windows/). Python 3.12 is the tested version. Enable the Python launcher or **Add Python to PATH**.
2. Extract the ZIP into a writable folder, for example `Documents\RangeForge`. Do not run inside the ZIP, Program Files, or a network share.
3. Double-click **Install-RangeForge.bat**. Wait for “Installation verified.” It creates `.venv`, installs bounded dependencies, checks dependency compatibility, runs synthetic research and verifies caching. Repeating it repairs/reuses the same environment and preserves data.
4. Double-click **Launch-RangeForge.bat**. Your browser opens at `127.0.0.1` on an available local port. Keep the launcher window open. Press **Ctrl+C** there to stop.
5. To try the app, explicitly select **Synthetic demo**, choose AAPL or NVDA, then **Run / refresh research**. Demo data is generated locally and conspicuously labeled.
6. For real research select **Local market data**, enter your authorized data folder and cutoff, choose modules, then run. No market history is bundled or automatically downloaded. Follow [the data setup guide](references/data.md), also available inside the app.

If no supported Python is found, the installer explains how to install it. A custom Python path can be supplied through `RANGEFORGE_PYTHON`. This was used to test with this computer's bundled CPython. No machine-specific path is embedded in the release.

## What you can research

- **RangeIQ:** Wilder ATR14, ADR20, explicitly defined range percentages and directional threshold frequencies.
- **WeekPulse:** weekday distributions and weekly ranges, with incomplete weeks marked.
- **MarketSync:** configurable ETF mapping, return correlations, exploratory lead–lag and separate forward/out-of-sample experiments. Forward experiments require both ETF and intraday modules and corresponding datasets.
- **TimeEdge:** complete 5-minute regular-session timing and post-entry movement. Uses up to 120 sessions inside your lookback.
- **WitchWatch:** quarterly expiration research on all supplied history, with an independently verified event CSV. No dates are silently fabricated; missing calendar means unavailable results. Five years of history is preferred.
- **Optional indicator studies:** the inherited bounded RSI/VWAP experiments. EMA context remains in the engine; this release does not claim an exhaustive indicator laboratory.
- **ResearchVault / EvidenceGuard:** provenance, integrity-checked caching, practical-effect and robustness gates, detailed JSON and CSV-table ZIP exports.

Lookback options are 1, 3, 6, 12, 24 or 60 months. Daily indicators retain older supplied data for warm-up. “Months” here selects a historical window; there is **no monthly or month-end analysis module**. Missing warm-up values remain blank. Range and weekday results describe history and are not promoted as predictive findings.

The sidebar shows suggested ETF mappings and accepts comma-separated overrides. These are static research associations, not current constituent/weight verification. Refresh rereads and validates your local files. Identical data/settings/methodology reuse cached calculations; it is not a remote download button. Changed settings apply only after running again.

## Your data and privacy

Daily files: `AAPL_1d.csv` or `.parquet`, plus `AAPL_1d.json` provenance. Optional intraday: `AAPL_5m.csv` and corresponding metadata. Add similarly named ETF files. Use consistently split-adjusted OHLC and volume, explicit retrieval timestamps, and completed sessions. See [data.md](references/data.md) for the exact contract. Symbols currently support alphanumeric US tickers, not class-share punctuation.

The server binds only to `127.0.0.1`; telemetry is disabled. There is no AI client, live order routing, option-profit estimator or remote upload. Other users/processes on the same computer may reach localhost; it is not a multi-user authenticated service. Local `data/` and `vault/` are excluded from Git and packaging. Downloaded reports may contain licensed data and must remain private as appropriate.

## Updates, repair and uninstall

- **Repair:** stop the app, rerun Install. A broken/unsupported virtual environment can be renamed to `.venv-old` before reinstalling; data remains separate.
- **Update:** back up your data and vault. Extract a new release into a new folder, install it, then copy your own `data/` and `vault/` folders if desired. Never copy `.venv` between folders. Cache hashes include engine code and dependencies, so changed versions recompute safely.
- **Uninstall:** stop the app, back up any research you want, then delete the extracted RangeForge folder and any shortcut you created. Nothing is registered as a service or scheduled task. Python itself is left installed.
- **Optional shortcut:** right-click Launch-RangeForge.bat → Show more options → Send to → Desktop (create shortcut). The folder must stay in place.

## CLI and Agent Skill

The original engine, skill, scripts, schemas and benchmark suite are preserved. `SKILL.md` is the portable entry point. Copy the repository as a skill folder in an Agent Skills-compatible host and install the Python package into the environment it uses. No host or model subscription is needed for the desktop app.

```bat
.venv\Scripts\rangeforge.exe --data data\local --symbol AAPL --as-of 2026-12-01T21:00:00Z --modules range,weekly --output report.json
.venv\Scripts\python.exe -m pytest -q
```

For CLI lookback overrides, set `lookback_months` in a config JSON and pass `--config`. The desktop interface and CLI call the same `rangeforge.engine.run` implementation.

## Validation and comparison

See [DESKTOP-VALIDATION.md](DESKTOP-VALIDATION.md) for this release's measured acceptance results. [VALIDATION.md](VALIDATION.md) preserves historical 0.1/0.2 evidence, not a claim that those measurements were rerun unchanged. [BENCHMARK.md](BENCHMARK.md) and [EVALS.md](EVALS.md) preserve the competitor review and evaluation protocol. No “better than competing skills” claim is supported; same-model trials remain unrun and only TA-Lib numerical oracle checks are automated here.

The desktop uses Python's built-in HTTP server and local HTML/CSS/JavaScript, with no web-framework dependencies or telemetry. Tests exercise actual HTTP requests, origin protection, the shared engine, cache and downloads. Read [remaining research limitations](references/limitations.md) before interpreting any output.

## Repository layout

`app.py` — loopback server · `web/` — browser UI · `src/rangeforge/` — shared engine · `scripts/` — installation, launch, ingestion, validation, packaging · `tests/` — numerical and HTTP regressions · `references/` — methods/data/limitations · `schemas/` — reports · `benchmarks/` — historical reproducible evaluation evidence · `SKILL.md` — portable agent instructions.

Private GitHub publication is intended. No credentials or licensed market data should be committed. Publication is verified only when the current delivery record includes a remote URL and commit. No public license grant is implied.
