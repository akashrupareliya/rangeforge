"""Automatic historical research using the same desktop provider cache."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import research_request
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--symbol',required=True)
    p.add_argument('--months',type=int,choices=[3,6,12,24,60],default=6)
    p.add_argument('--data-dir')
    p.add_argument('--modules',nargs='+',default=['range','weekly','etf'])
    p.add_argument('--refresh',action='store_true')
    p.add_argument('--output',required=True)
    a=p.parse_args()
    result,_=research_request(dict(mode='auto',symbol=a.symbol,months=a.months,folder=a.data_dir,modules=a.modules,refresh=a.refresh,benchmarks=''),ROOT,progress=lambda x:print(x,flush=True))
    Path(a.output).write_text(json.dumps(result,indent=2,default=str),encoding='utf-8')
