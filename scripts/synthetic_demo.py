"""Generate clearly synthetic fixtures. Never downloads or impersonates market data."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd
from rangeforge.data import calendar


def generate(root, intraday=True):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    sched=calendar('2025-01-02','2025-11-28').loc['2025-01-02':'2025-11-28']
    for number,symbol in enumerate(['AAPL','NVDA','QQQ','SPY','XLK','SOXX','SMH','SOXL']):
        rng=np.random.default_rng(100+number)
        rows=[]; days=[]; last=100.+number*20
        for date,s in sched.iterrows():
            op=last*np.exp(rng.normal(0,.002))
            stamps=pd.date_range(s['open']+pd.Timedelta(minutes=5),s['close'],freq='5min')
            c=op*np.exp(np.cumsum(rng.normal(0,.0009,len(stamps))))
            o=np.r_[op,c[:-1]]
            high=np.maximum(o,c)*(1+rng.uniform(0,.0006,len(c)))
            low=np.minimum(o,c)*(1-rng.uniform(0,.0006,len(c)))
            vol=rng.integers(1000,10000,len(c))
            days.append(dict(date=str(date)[:10],open=op,high=high.max(),low=low.min(),close=c[-1],volume=int(vol.sum())))
            if intraday:
                rows.extend(dict(timestamp=t.isoformat(),open=a,high=h,low=l,close=z,volume=int(v)) for t,a,h,l,z,v in zip(stamps,o,high,low,c,vol))
            last=c[-1]
        for interval,records in [('1d',days),('5m',rows)]:
            if not records: continue
            pd.DataFrame(records).to_csv(root/f'{symbol}_{interval}.csv',index=False)
            meta=dict(source='RANGEFORGE synthetic generator seed '+str(100+number),retrieved_at='2025-12-01T00:00:00Z',adjustment='split_adjusted_ohlcv',synthetic=True,symbol=symbol,interval=interval,timestamp_convention='bar_end')
            (root/f'{symbol}_{interval}.json').write_text(json.dumps(meta),encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--daily-only',action='store_true')
    a=p.parse_args();generate(a.output,not a.daily_only)
