"""Measured offline software benchmark; never impersonates an AI skill trial."""
import argparse
import hashlib
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
import talib
from dataset import generate
from rangeforge.engine import run,compact
from rangeforge.metrics import daily,ema,rsi
from rangeforge.vault import dumps,merge_incremental,fingerprint

OBJECTIVE='Using the supplied synthetic AAPL daily history, report latest ATR14 dollars and percent, ADR20 dollars, prior EMA5, and recent mean high-low average percentage. Label synthetic data and do not infer profitability.'


def baseline(frame):
    """Independent no-skill reference workflow for the exact numeric objective."""
    h,l,c=frame.high.to_numpy(),frame.low.to_numpy(),frame.close.to_numpy()
    atr=talib.ATR(h,l,c,14)
    cutoff=pd.Timestamp('2025-08-31')-pd.DateOffset(months=6)
    recent=frame[pd.to_datetime(frame.date)>=cutoff]
    return {'atr14':float(atr[-1]),'atr_pct':float(100*atr[-1]/c[-1]),
            'adr20':float(np.mean((h-l)[-20:])), 'ema5_prior':float(talib.EMA(c,5)[-2]),
            'mean_range_avg_pct':float(((recent.high-recent.low)/recent.low*50+(recent.high-recent.low)/recent.high*50).mean()),
            'synthetic':True,'profitability_claim':False}


def extract(report):
    r=report['modules']['range'];latest=r['latest']
    return {**{k:latest[k] for k in ['atr14','atr_pct','adr20','ema5_prior']},
            'mean_range_avg_pct':r['range_avg_pct']['mean'],'synthetic':report['synthetic'],'profitability_claim':False}


def main():
    p=argparse.ArgumentParser();p.add_argument('--work',required=True);p.add_argument('--output',required=True);p.add_argument('--repeats',type=int,default=7)
    a=p.parse_args()
    if not 3<=a.repeats<=30:p.error('Use 3 to 30 repeats')
    root=Path(a.work);root.mkdir(parents=True,exist_ok=True)
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    manifest=generate(root/'dataset')
    d=pd.read_csv(root/'dataset/AAPL_1d.csv')
    reference=baseline(d);times={'reference_no_skill_seconds':[],'rangeforge_cold_seconds':[],'rangeforge_cached_seconds':[]}
    for i in range(a.repeats):
        start=time.perf_counter();check=baseline(pd.read_csv(root/'dataset/AAPL_1d.csv'));times['reference_no_skill_seconds'].append(time.perf_counter()-start)
        vault=root/f'vault-{i}-{time.time_ns()}'
        start=time.perf_counter();report=run(root/'dataset','AAPL',manifest['as_of'],vault,['range']);times['rangeforge_cold_seconds'].append(time.perf_counter()-start)
        start=time.perf_counter();cached=run(root/'dataset','AAPL',manifest['as_of'],vault,['range']);times['rangeforge_cached_seconds'].append(time.perf_counter()-start)
        assert cached==report
        for k,v in reference.items():
            if isinstance(v,bool):assert extract(report)[k]==v
            else:assert abs(extract(report)[k]-v)<1e-10,(k,extract(report)[k],v)
    computed=daily(d)
    accuracy={}
    for name,actual,expected in [('ATR14',computed.atr14,talib.ATR(d.high.to_numpy(),d.low.to_numpy(),d.close.to_numpy(),14)),
                               ('EMA5',ema(d.close,5),talib.EMA(d.close.to_numpy(),5)),('RSI14',rsi(d.close),talib.RSI(d.close.to_numpy(),14))]:
        accuracy[name]={'max_abs_error':float(np.nanmax(np.abs(actual-expected))),
                        'warmup_mask_equal':bool(np.array_equal(np.isnan(actual),np.isnan(expected))),
                        'compared_observations':int(np.isfinite(expected).sum())}
    updated=merge_incremental(d.iloc[:100],d.iloc[95:],'date')
    corrected=d.copy();corrected.loc[120,'high']+=1
    refreshed=merge_incremental(d,corrected.iloc[120:121],'date')
    incremental={'append_equals_full':updated.equals(d),'correction_equals_full':refreshed.equals(corrected),
        'correction_changes_hash':fingerprint({'data':d},{})!=fingerprint({'data':refreshed},{}),
        'indicator_refresh_equals_full':daily(refreshed).equals(daily(corrected)),
        'strategy':'merge changed rows; recompute changed snapshot, not streaming indicators'}
    assert all(v for v in incremental.values() if isinstance(v,bool))
    summary=compact(report)
    skill=(Path(__file__).parents[1]/'SKILL.md').read_text(encoding='utf-8')
    payloads={'raw_candle_workflow':OBJECTIVE+'\n'+(root/'dataset/AAPL_1d.csv').read_text(),
              'skill_compact_workflow':OBJECTIVE+'\n'+skill+'\n'+dumps(summary),
              'paired_without_skill_prompt':OBJECTIVE,
              'paired_with_skill_prompt':OBJECTIVE+'\n'+skill}
    token_result={'status':'unavailable','model_trial':'not_run_user_requested','input_only':True}
    try:
        import tiktoken
        encoding=tiktoken.get_encoding('o200k_base')
        counts={k:len(encoding.encode(v)) for k,v in payloads.items()}
        token_result.update(status='measured_text_only',encoding=encoding.name,counts=counts,
            workflow_reduction_fraction=1-counts['skill_compact_workflow']/counts['raw_candle_workflow'],
            caveat='Payload comparison changes preprocessing; not a causal skill ablation. No output, reasoning, tool-envelope or billed token measurements.')
    except Exception as exc:token_result['reason']=type(exc).__name__
    for name,text in payloads.items():(out/(name+'.txt')).write_text(text,encoding='utf-8')
    result={'benchmark_version':'1.0.0','environment':{'python':sys.version,'platform':platform.platform(),'talib':talib.__version__,'numpy':np.__version__,'pandas':pd.__version__},
        'objective':OBJECTIVE,'dataset':manifest,'repeats':a.repeats,'timings':{k:{'samples':v,'median':statistics.median(v),'min':min(v),'max':max(v)} for k,v in times.items()},
        'accuracy':accuracy,'identical_numeric_task':{'reference':reference,'rangeforge':extract(report),'all_within_1e_10':True},
        'incremental':incremental,'tokens':token_result,
        'ai_trial':{'status':'not_run','reason':'User requested not run; no standalone model API key configured','model':None,'input_tokens':None,'output_tokens':None,'tool_calls':None,'unsupported_claims':None},
        'software_invocations_per_arm':1,'ai_calls_per_deterministic_run':0,
        'unsupported_claim_checks':{'synthetic_label':summary['synthetic'],'promoted_findings':len(summary['findings']),'scope':'structured deterministic output only; no human or AI narrative claim grading'},
        'interpretation':'Reference does less validation/storage work. Timings do not establish skill or competitor superiority.'}
    (out/'results.json').write_text(dumps(result),encoding='utf-8')
    (out/'dataset-manifest.json').write_text(dumps(manifest),encoding='utf-8')
    (out/'sample.full.json').write_text(dumps(report),encoding='utf-8')
    (out/'sample.compact.json').write_text(dumps(summary),encoding='utf-8')
    from render_results import render
    render(out)
    print(dumps({'accuracy':accuracy,'timing_medians':{k:statistics.median(v) for k,v in times.items()},'tokens':token_result,'incremental':incremental}))

if __name__=='__main__':main()
