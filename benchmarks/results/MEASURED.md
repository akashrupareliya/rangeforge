# Measured results — RangeForge 0.2.0

Synthetic fixed dataset: 160 sessions, AAPL/SPY; seven timing repetitions. This is not a real-market efficacy study.

## Numerical accuracy versus TA-Lib 0.6.8

| Indicator | Compared values | Maximum absolute error | Warm-up mask identical |
|---|---:|---:|---|
| ATR14 | 146 | 0 | True |
| EMA5 | 156 | 0 | True |
| RSI14 | 146 | 1.4210854715202e-14 | True |

## Software execution time

| Workflow | Median seconds | Minimum | Maximum |
|---|---:|---:|---:|
| rangeforge_cached_seconds | 0.133465 | 0.109555 | 0.152862 |
| rangeforge_cold_seconds | 0.249726 | 0.200573 | 0.605556 |
| reference_no_skill_seconds | 0.004147 | 0.003303 | 0.004853 |

The standalone reference answers the same numeric objective but does less validation, statistics and persistence. These timings do not rank skill quality. Cold means a new vault, not cleared operating-system caches. Warm runs still read, validate and hash inputs. One software invocation per workflow; zero AI calls. Actual model tool-call counts are unmeasured.

## Input-text tokens

| Prepared input | o200k_base tokens |
|---|---:|
| paired_with_skill_prompt | 505 |
| paired_without_skill_prompt | 42 |
| raw_candle_workflow | 5494 |
| skill_compact_workflow | 999 |

Raw-candle versus precomputed compact workflow reduction: **81.82%**. This changes preprocessing and is not a causal skill ablation. The matched objective alone versus objective plus skill shows that skill instructions themselves add tokens. No billed, output, reasoning or hidden-tool tokens were measured.

## Cache, refresh and claims

- Identical numeric objective: all requested values agreed within 1e-10.
- Append, correction, hash invalidation and rebuild-equality checks passed.
- Separate regression tests cover unchanged artifact timestamps and repair after cache corruption.
- Synthetic labeling was preserved; zero promoted findings. This is a structured-output check, not an audit of AI narrative claims.
- Same-model AI trial: **not run by user choice**; actual tokens, tool calls and unsupported model claims remain null.

See [results.json](results.json) for every timing sample, environment versions and input hashes.
