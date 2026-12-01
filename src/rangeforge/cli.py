import argparse
import json
from pathlib import Path
from .engine import run,compact
from .vault import dumps


def main():
    p=argparse.ArgumentParser(description='RANGEFORGE — deterministic historical research')
    p.add_argument('--data',required=True)
    p.add_argument('--symbol',required=True)
    p.add_argument('--as-of',required=True,help='Explicit timezone-aware cutoff, e.g. 2026-12-01T21:00:00Z')
    p.add_argument('--vault',default='vault')
    p.add_argument('--modules',default='range,weekly,etf,intraday,witching')
    p.add_argument('--config')
    p.add_argument('--expirations')
    p.add_argument('--output',required=True)
    p.add_argument('--compact',action='store_true')
    args=p.parse_args()
    try:
        cfg=json.loads(Path(args.config).read_text()) if args.config else None
        result=run(args.data,args.symbol,args.as_of,args.vault,args.modules.split(','),cfg,args.expirations)
        target=Path(args.output)
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(dumps(compact(result) if args.compact else result),encoding='utf-8')
        print(f'Saved {target}; experiment {result["experiment_hash"]}; synthetic={result["synthetic"]}')
    except (ValueError,FileNotFoundError,KeyError) as exc:
        p.exit(2,f'RANGEFORGE: {exc}\n')

if __name__=='__main__': main()
