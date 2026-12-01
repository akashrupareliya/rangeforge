"""Fixed integer PRNG fixture; synthetic, redistributable, never market evidence."""
import hashlib
import json
from pathlib import Path
import pandas as pd
from rangeforge.data import calendar


def generate(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    sessions=calendar('2025-01-02','2025-08-29').loc['2025-01-02':'2025-08-29'].iloc[:160]
    for number,symbol in enumerate(['AAPL','SPY']):
        state=20261201+number
        def draw():
            nonlocal state
            state=(1664525*state+1013904223) % 2**32
            return state
        daily=[];bars=[];last=20000+number*10000
        for date,row in sessions.iterrows():
            op=last+int(draw()%101)-50
            start=len(bars)
            stamps=pd.date_range(row['open']+pd.Timedelta(minutes=5),row['close'],freq='5min')
            for timestamp in stamps:
                close=op+int(draw()%31)-15
                high=max(op,close)+int(draw()%16)
                low=min(op,close)-int(draw()%16)
                bars.append(dict(timestamp=timestamp.isoformat(),open=op/100,high=high/100,low=low/100,close=close/100,volume=1000+draw()%9000))
                op=close
            day=bars[start:]
            daily.append(dict(date=str(date)[:10],open=day[0]['open'],high=max(x['high'] for x in day),low=min(x['low'] for x in day),close=day[-1]['close'],volume=sum(x['volume'] for x in day)))
            last=close
        for interval,records in [('1d',daily),('5m',bars)]:
            pd.DataFrame(records).to_csv(root/f'{symbol}_{interval}.csv',index=False,float_format='%.8f',lineterminator='\n')
            metadata=dict(source='RANGEFORGE benchmark LCG v1',symbol=symbol,interval=interval,
                adjustment='split_adjusted_ohlcv',synthetic=True,retrieved_at='2025-09-01T00:00:00Z',timestamp_convention='bar_end')
            (root/f'{symbol}_{interval}.json').write_text(json.dumps(metadata,sort_keys=True),encoding='utf-8')
    manifest={'dataset_version':'lcg-v1','synthetic':True,'seed':20261201,'sessions':len(sessions),
        'as_of':'2025-09-01T00:00:00Z','files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob('*')) if p.suffix in ['.csv','.json'] and p.name!='manifest.json'}}
    (root/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--output',required=True)
    generate(p.parse_args().output)
