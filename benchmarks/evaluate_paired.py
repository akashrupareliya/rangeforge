"""Audit real paired trial records, without generating or simulating AI results.

Input is a JSON list of records captured by a future provider harness. Actual
provider-returned usage is mandatory. Manual claim audits remain separate.
"""
import argparse
import json
import statistics
from pathlib import Path


def evaluate(records):
    if not records:return {'status':'not_run','pairs':0,'token_savings':None}
    pairs={}
    for r in records:
        required={'pair_id','arm','model_snapshot','objective_hash','dataset_hash','tools_hash',
                  'input_tokens','output_tokens','tool_calls','elapsed_seconds','numerical_max_abs_error',
                  'unsupported_claims','usage_source','grader_id','passed','output_sha256'}
        if not required<=r.keys():raise ValueError('Incomplete paired trial record')
        if r['arm'] not in ['with_skill','without_skill']:raise ValueError('Unknown arm')
        if r['usage_source']!='provider':raise ValueError('Estimated tokens cannot be reported as model usage')
        for k in ['input_tokens','output_tokens','tool_calls','unsupported_claims']:
            if type(r[k]) is not int or r[k]<0:raise ValueError(f'Invalid count: {k}')
        if r['elapsed_seconds']<0 or r['numerical_max_abs_error']<0:raise ValueError('Invalid metric')
        pair=pairs.setdefault(r['pair_id'],{})
        if r['arm'] in pair:raise ValueError('Duplicate trial arm')
        pair[r['arm']]=r
    changes=[]
    for pair in pairs.values():
        if set(pair)!={'with_skill','without_skill'}:raise ValueError('Unpaired trial')
        a,b=pair['with_skill'],pair['without_skill']
        for k in ['model_snapshot','objective_hash','dataset_hash','tools_hash']:
            if a[k]!=b[k]:raise ValueError(f'Unmatched experiment: {k}')
        changes.append({k:a[k]-b[k] for k in ['input_tokens','output_tokens','tool_calls','elapsed_seconds','numerical_max_abs_error','unsupported_claims']})
    return {'status':'measured','pairs':len(pairs),'median_with_minus_without':{k:statistics.median(x[k] for x in changes) for k in changes[0]},'limitation':'No automatic superiority conclusion; review accuracy, failed trials, claim audits and uncertainty jointly'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--records',required=True);p.add_argument('--output',required=True)
    a=p.parse_args();result=evaluate(json.loads(Path(a.records).read_text()))
    Path(a.output).write_text(json.dumps(result,indent=2))
