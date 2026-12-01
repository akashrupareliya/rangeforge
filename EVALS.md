# RangeForge evaluation protocol

Version 1.0, 2026-12-01. Scope: historical market research only. The same-model AI trial is **not run, by user request**. No synthetic transcript or invented usage substitutes for it.

## Three experiments that must remain separate

1. **Numerical oracle and software workflow:** identical numeric objective and fixture. An independent pandas/TA-Lib reference function computes the requested values without calling RangeForge or loading its skill; the shared benchmark harness imports both implementations. RangeForge performs its validated research pipeline. Measure output error and wall time; extra validation, statistics and persistence make the workloads unequal beyond the shared objective. This is not an AI skill ablation and not a speed ranking against seven competitors.
2. **Input-text footprint:** count exact `o200k_base` tokens for saved text payloads. Compare raw-candle workflow with skill-plus-compact-result workflow. This measures an architecture/preprocessing choice. Also count the matched objective with/without SKILL.md, where the skill adds context. Counts exclude provider message framing, output, reasoning and hidden/tool tokens; they are not billing totals.
3. **Future paired AI evaluation:** identical model snapshot, objective, fixture, tools, permissions, budgets and clean conversation state; only skill availability changes. Preserve actual provider usage and transcripts. Current status: not run.

## Reproducible fixture

`benchmarks/dataset.py` creates 160 XNYS sessions for synthetic AAPL and SPY, including five-minute regular-session bars. A fixed integer linear-congruential generator produces cent-denominated prices and integer volumes; daily OHLCV is aggregated from intraday data. A manifest records seed, date cutoff and SHA-256 for every input file. Pin the exchange-calendar version because session membership can change with calendar corrections. These symbols are labels for artificial data, never real price history.

The generator covers DST and early closes. Separate accuracy cases cover flat/rising/falling/random prices, gaps and short histories. Missing bars, duplicates and malformed candles are rejection fixtures, not repaired/imputed data.

## Numeric acceptance

- TA-Lib 0.6.8 is a test-only independent oracle. Runtime RangeForge does not import it.
- ATR14, SMA-seeded EMA5 and Wilder RSI14 must have identical warm-up masks and agree to absolute tolerance 1e-10 / relative tolerance 1e-12.
- TA-Lib default compatibility, zero unstable period. Flat RSI is 0 in this convention; other implementations can choose a different convention.
- Test latest summary fields against the same fixture/reference calculation. Reject stale v0.1 expectations; methodology v0.2 invalidates old cache keys.

## Causality, controls and persistence

- Mutate future candles and require all earlier features to remain identical.
- Change today's prices and require prior ATR, ADR, EMA and prior-day levels to remain unchanged.
- Opening-range levels remain unavailable until their windows close; hourly RSI uses completed hours.
- Intraday forward labels must terminate within the session.
- Include a fixed-seed independent placebo feature; it must not satisfy the robust-predictor gate. This is a regression control, not a calibrated false-positive-rate study.
- Append overlapping input chunks and apply historical corrections; merged data and recomputed indicators must equal a full rebuild.
- Unchanged runs must reuse the same experiment and leave artifacts untouched. Changed data must alter the key. Corrupt a Parquet artifact and require a repair rather than a false cache hit.
- Remove AI keys and block Python socket connection methods during offline research; assert the run succeeds. This is stronger than checking an empty environment but is not an OS-wide network audit.

## Timing and tool calls

Use `perf_counter`, seven repetitions, and report every sample plus median/min/max. Do not drop slow samples. Cold means a new research vault; warm means the immediately repeated identical request. OS filesystem/import caches are not flushed. Record Python, OS and dependency versions. Timings are host-specific. One software invocation per arm is not an observed model tool call; actual AI calls are zero for deterministic runs. Warm runs still parse, validate and hash inputs.

## Future same-model trial

Pre-register at least five paired repeats per task: range/indicator report; incomplete-data refusal; quarterly-calendar absence; ETF correlation versus prediction; cache reuse/correction. Counterbalance run order. Both arms receive the same dataset and access to the same research tools, so engine availability is not confounded with instructions. With-skill gets SKILL.md; without-skill does not. Neither arm sees the other answer or reference answer.

Capture model snapshot, decoding parameters, input/output/reasoning/cache usage where available, tool calls and tool time, end-to-end time, full output and hashes. Freeze criteria before execution. Failures/timeouts stay in the denominator. Numerical grading uses the oracle; independently audit each factual sentence against provenance and report fields. Count unsupported predictions, fabricated data, false production/profit claims and omitted synthetic labels. A regex or phrase count is not a valid claim audit. Blind the human reviewer to the arm where feasible.

`benchmarks/evaluate_paired.py` validates imported real trial records, rejects unmatched model/data/tool identities, duplicate arms and estimated token counts, then reports paired deltas. It does not call a model or fabricate a baseline. `benchmarks/ai-trial.json` records the actual not-run state. Until real matched trials exist, no model-performance or token-saving superiority claim is justified.

## Reproduce

```powershell
python -m pip install -c requirements-tested.txt ".[benchmark]"
python -m pytest -q
python benchmarks/dataset.py --output work/benchmark-data
python benchmarks/run_benchmark.py --work work/benchmark-run --output benchmarks/results --repeats 7
python benchmarks/evaluate_paired.py --records benchmarks/ai-trial-records.json --output benchmarks/ai-trial.json
```

The tokenizer may need a one-time vocabulary download. Set `TIKTOKEN_CACHE_DIR` to a persistent local folder for later offline runs. Neither the benchmark nor normal research needs an AI API key. Do not treat a missing TA-Lib dependency and skipped oracle tests as a full benchmark pass.
