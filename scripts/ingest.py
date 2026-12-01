"""Incrementally merge a provider export into local input storage."""
import argparse
import json
from pathlib import Path
import os
import pandas as pd
from rangeforge.data import validate
from rangeforge.vault import merge_incremental
from rangeforge.storage import read_parquet,write_parquet


def main():
    p=argparse.ArgumentParser(description='Merge a local authorized export; incoming corrections win')
    p.add_argument('--incoming',required=True)
    p.add_argument('--metadata',required=True)
    p.add_argument('--destination',required=True)
    p.add_argument('--as-of',required=True)
    a=p.parse_args()
    incoming=Path(a.incoming)
    new=read_parquet(incoming) if incoming.suffix=='.parquet' else pd.read_csv(incoming)
    meta=json.loads(Path(a.metadata).read_text())
    if not meta['symbol'].isalnum() or meta['interval'] not in ['1d','5m']:p.error('Invalid symbol or interval')
    root=Path(a.destination);root.mkdir(parents=True,exist_ok=True)
    stem=root/f'{meta["symbol"]}_{meta["interval"]}'
    key='date' if meta['interval']=='1d' else 'timestamp'
    target=stem.with_suffix('.parquet')
    if target.exists():
        oldmeta=json.loads(stem.with_suffix('.json').read_text())
        for field in ['source','adjustment','synthetic','timestamp_convention']:
            if oldmeta.get(field)!=meta.get(field):p.error(f'Cannot merge changed {field}; replace with a full consistent snapshot')
        new=merge_incremental(read_parquet(target),new,key)
    new,_,warnings=validate(new,meta,meta['interval'],a.as_of)
    temp=stem.with_suffix('.tmp.parquet');write_parquet(new,temp);os.replace(temp,target)
    stem.with_suffix('.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    print(f'Validated {len(new)} rows; {len(warnings)} warnings: {warnings}')

if __name__=='__main__':main()
