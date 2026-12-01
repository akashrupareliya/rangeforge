# Validation record — 2026-12-01

## Latest release: 0.2.0

- **46 tests passed in 28.22 seconds**, with no skipped TA-Lib oracle tests, against the installed package in a fresh Windows virtual environment: CPython 3.12.14, isolated mode, system site-packages disabled. Complete versions: `benchmarks/results/environment-freeze.txt`; installation checks: `benchmarks/results/install.json`.
- Skill-format validator passed. Installed `rangeforge.exe` help and full synthetic AAPL/NVDA reports executed successfully without AI API keys. Full/compact sample schemas validated.
- TA-Lib 0.6.8 fixed-fixture agreement: ATR14 max absolute error 0; EMA5 0; RSI14 1.4210854715202004e-14, with identical warm-up masks. Random, flat, rising, falling, gapped and short fixtures also passed tolerance tests.
- Future mutation, completed-hour gating, prior-session inputs, same-session labels, placebo, cache integrity/repair and incremental append/correction tests passed. The incremental command-line script was exercised against persisted Parquet files.
- Seven repetitions: cold median 0.2497256 seconds; cached median 0.1334653 seconds; narrower independent reference median 0.0041472 seconds. These workflows differ in validation/storage work; no relative-quality claim follows.
- Input-text tokenizer counts: 5,494 raw-workflow tokens; 999 skill-plus-compact tokens, using o200k_base. Matched objective alone: 42; objective plus skill: 505. These are prepared-text counts, not billed or output usage.
- Same-model AI trial **not run by explicit user request**. Model token use, model tool calls and unsupported model narrative claims are null, not zero.
- Seven competitor source snapshots reviewed; no competitor source copied or bundled. Only TA-Lib was executed as an external numerical oracle. No whole-platform performance ranking was performed.
- GitHub recheck: `akashrupareliya/rangeforge` returned 404 (absent or inaccessible), local authentication remained invalid, and local Git author details remained unset. No remote publication or commit is claimed.

See `BENCHMARK.md`, `EVALS.md` and `benchmarks/results/MEASURED.md` for evidence, reproducible scripts and limitations. Real-market replication and the remaining production acceptance work are still outstanding.

## Historical release: 0.1.0

Release: 0.1.0 research foundation. This record does not certify trading profitability or full production readiness.

- Automated suite: **28 passed** in 19.86 seconds on Windows, Python 3.12, NumPy 2.3.5, pandas 3.0.1, DuckDB 1.2.2, exchange_calendars 4.13.4, pytest 8.3.5 and jsonschema 4.23.0.
- Official bundled skill-creator `quick_validate.py`: **Skill is valid!**
- Synthetic AAPL and NVDA end-to-end CLI runs: completed with explicit synthetic labels and zero promoted findings.
- Full AAPL report validated against `schemas/report.schema.json`.
- Optional fixed RSI/VWAP research: 80 condition/horizon experiments completed.
- Local CSV ingestion: 228 synthetic daily sessions validated and written as Parquet without warnings.
- Cache round-trip equality and dataset-change hash invalidation covered by automated tests.
- A portable Python wheel was built successfully. Weekly extreme timestamps, first close-crossing selection and observed post-entry movement are also tested.
- The built wheel installed successfully in an isolated target directory; its command-line help executed successfully.
- Tests cover Wilder seed/recurrence, RSI boundaries, denominator formulas, either-direction counting, holidays/early closes/DST, missing/duplicate/invalid data, completed opening ranges, future-mutation invariance, no overnight horizon leakage, partial correlation, session-safe lagging, expiration source validation, OOS known-effect recovery and evidence rejection gates.

All market-like data used for these validations was generated with fixed random seeds. No real-data validity, licensed history, earnings calendar, point-in-time ETF holdings or options profitability was verified.

Publication: connected GitHub identity verified as `akashrupareliya`. Local `gh auth status` reported an invalid token. The available GitHub connector supports repository reads/edits but exposes no repository-creation action. No remote repository was created or pushed; no GitHub URL or remote commit is claimed. The portable ZIP is the delivery fallback. A local repository was initialized and files staged, but Git refused the commit because no author name/email was configured. No identity was invented and no commit is claimed.

Review [remaining acceptance gaps](references/limitations.md) before any production designation. The build implements a substantial tested core, but the complete master specification remains partially unmet.
