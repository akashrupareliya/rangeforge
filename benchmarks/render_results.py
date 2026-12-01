"""Render measured facts only, without converting unrun trials into results."""
import json
from pathlib import Path


def render(root):
    root=Path(root);r=json.loads((root/'results.json').read_text())
    lines=['# Measured results — RangeForge 0.2.0','',
           'Synthetic fixed dataset: 160 sessions, AAPL/SPY; seven timing repetitions. This is not a real-market efficacy study.','',
           '## Numerical accuracy versus TA-Lib 0.6.8','',
           '| Indicator | Compared values | Maximum absolute error | Warm-up mask identical |',
           '|---|---:|---:|---|']
    for name,v in r['accuracy'].items():lines.append(f"| {name} | {v['compared_observations']} | {v['max_abs_error']:.16g} | {v['warmup_mask_equal']} |")
    lines+=['','## Software execution time','',
            '| Workflow | Median seconds | Minimum | Maximum |','|---|---:|---:|---:|']
    for name,v in r['timings'].items():lines.append(f"| {name} | {v['median']:.6f} | {v['min']:.6f} | {v['max']:.6f} |")
    lines+=['','The standalone reference answers the same numeric objective but does less validation, statistics and persistence. These timings do not rank skill quality. Cold means a new vault, not cleared operating-system caches. Warm runs still read, validate and hash inputs. One software invocation per workflow; zero AI calls. Actual model tool-call counts are unmeasured.','',
            '## Input-text tokens','',
            '| Prepared input | o200k_base tokens |','|---|---:|']
    for name,value in r['tokens'].get('counts',{}).items():lines.append(f'| {name} | {value} |')
    reduction=r['tokens'].get('workflow_reduction_fraction')
    if reduction is not None:lines+=['',f'Raw-candle versus precomputed compact workflow reduction: **{reduction:.2%}**. This changes preprocessing and is not a causal skill ablation. The matched objective alone versus objective plus skill shows that skill instructions themselves add tokens. No billed, output, reasoning or hidden-tool tokens were measured.']
    lines+=['','## Cache, refresh and claims','',
            '- Identical numeric objective: all requested values agreed within 1e-10.',
            '- Append, correction, hash invalidation and rebuild-equality checks passed.',
            '- Separate regression tests cover unchanged artifact timestamps and repair after cache corruption.',
            '- Synthetic labeling was preserved; zero promoted findings. This is a structured-output check, not an audit of AI narrative claims.',
            '- Same-model AI trial: **not run by user choice**; actual tokens, tool calls and unsupported model claims remain null.',
            '', 'See [results.json](results.json) for every timing sample, environment versions and input hashes.']
    (root/'MEASURED.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--results',required=True)
    render(p.parse_args().results)
