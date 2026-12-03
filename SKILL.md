---
name: rangeforge
description: Research historical US equity ranges, weekly behavior, quarterly expirations and ETF relationships using deterministic local Python. Use for configurable US stock or ETF research and narrow weekday strike acquisition plans, not live signals, option pricing or trade execution.
---

# RANGEFORGE — Quant Market Intelligence

Requires 64-bit Python 3.11–3.13 and the project's dependencies, with automatic Yahoo Finance research downloads (or explicit local CSV/Parquet with provenance).

Run numerical work through the installed `rangeforge` CLI. Do not calculate or invent research results in prose. Routine execution requires zero model/API calls.

When external access is deferred, use existing validated daily bars with `rangeforge.planner.range_plan`; do not invoke automatic downloads. Read [offline planning](references/offline-planning.md) for the input and output contract.

For automatic downloads run `python scripts/research_auto.py --symbol GOOGL --output report.json`. The desktop app uses the same provider cache. Configure `RANGEFORGE_DATA_DIR` for persistent storage; no AI credentials are needed. See [provider validation](PROVIDER-VALIDATION.md) for actual coverage limitations.

1. Check input coverage and provenance using [the data contract](references/data.md). Missing data stays missing. Never treat synthetic examples as market evidence.
2. Run only requested modules, with an explicit timezone-aware `--as-of`. Example:
   `rangeforge --data data --symbol AAPL --as-of 2026-12-01T21:00:00Z --vault vault --output report.json --compact`
3. Read the compact report first. Consult [methodology](references/methodology.md) for formulas, causality or uncertainty questions, and [limitations](references/limitations.md) before describing validation status.
4. Report at most five findings that pass the deterministic gate. An empty list is a valid result. Separate descriptive, exploratory and out-of-sample evidence. Include coverage, missing inputs and material limitations.
5. Optional interpretation: use one compact aggregate payload, aiming for 500–1000 output tokens per ticker; shorter is preferable when there are no useful findings. Never send raw candles to a model by default. Reuse the experiment hash instead of repeating work.

Use `rangeforge.planner.range_plan` for range-first data acquisition and `select_contracts` for historically evidenced contracts. Defaults are 3–7 DTE and a narrow prior-session range. Apply 0.50–0.65 absolute delta only when point-in-time Greeks exist. MarketVault handles bounded downloads; never silently widen strikes or fetch a full chain. Do not claim profitability, issue live signals, execute trades or deploy strategies. Monthly and month-end studies are excluded.

Installation, runnable examples and test commands: [README](README.md). Do not describe this release as production-certified: review the recorded validation and remaining limitations.

For benchmarking or claims about skill quality, use [EVALS.md](EVALS.md). Distinguish numerical oracle checks, input-text token counts and real same-model trials; a not-run trial provides no measured model advantage.
