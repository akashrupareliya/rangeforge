import numpy as np
import pandas as pd
from .evidence import predictive


def pair(stock, etf, key='date', return_col='return_pct'):
    x = stock[[key,return_col]].merge(etf[[key,return_col]],on=key,suffixes=('_stock','_etf')).dropna()
    a,b=x[return_col+'_stock'],x[return_col+'_etf']
    var=b.var()
    rolling=a.rolling(20).corr(b)
    return dict(n=len(x), correlation=a.corr(b), beta=a.cov(b)/var if var>0 else None,
                directional_agreement=(np.sign(a)==np.sign(b)).mean(),
                relative_strength_mean_pct=(a-b).mean(), divergence_frequency=(np.sign(a)!=np.sign(b)).mean(),
                rolling20_latest=rolling.iloc[-1] if len(rolling) else None,
                rolling20_min=rolling.min(),rolling20_max=rolling.max(),
                interpretation='Descriptive contemporaneous relationship; not evidence of prediction')


def experiments(stock, etfs, mechanical, synthetic):
    d=stock[['timestamp','date','own','fwd5','fwd15','fwd30','fwd60']].copy()
    for symbol,e in etfs.items():
        d=d.merge(e[['timestamp','own']].rename(columns={'own':symbol}),on='timestamp',how='left')
    results=[]
    for symbol in etfs:
        for minutes in [5,15,30,60]:
            result=predictive(d,symbol,f'fwd{minutes}',family_size=max(1,len(etfs)*4))
            result.update(id=f'{symbol}_forward_{minutes}',etf=symbol,horizon_minutes=minutes,
                          mechanical_unresolved=mechanical.get(symbol,True),synthetic=synthetic,
                          leveraged=symbol=='SOXL',redundancy_group='etf_confirmation')
            results.append(result)
    return results


def partial_correlation(stock, sector, market, key='date', return_col='return_pct'):
    """Descriptive residual correlation controlling for broad-market return."""
    a=stock[[key,return_col]].rename(columns={return_col:'stock'})
    a=a.merge(sector[[key,return_col]].rename(columns={return_col:'sector'}),on=key)
    a=a.merge(market[[key,return_col]].rename(columns={return_col:'market'}),on=key).dropna()
    if len(a)<30 or a.market.var()==0: return {'n':len(a),'partial_correlation':None}
    x=np.column_stack([np.ones(len(a)),a.market])
    residuals=[a[c].to_numpy()-x@np.linalg.lstsq(x,a[c],rcond=None)[0] for c in ['stock','sector']]
    return {'n':len(a),'partial_correlation':float(np.corrcoef(*residuals)[0,1]),'status':'exploratory'}


def conditional_outcomes(stock,etf):
    d=stock[['timestamp','own','fwd5','fwd15','fwd30','fwd60']].merge(etf[['timestamp','own']],on='timestamp',suffixes=('_stock','_etf'))
    rows=[]
    for horizon in [5,15,30,60]:
        outcome=d[f'fwd{horizon}']*np.sign(d.own_stock)
        usable=outcome.notna()&d.own_etf.notna()&d.own_stock.ne(0)&d.own_etf.ne(0)
        agree=np.sign(d.own_stock)==np.sign(d.own_etf)
        baseline=outcome[usable]
        for name,mask in [('confirmation',agree),('divergence',~agree)]:
            x=outcome[usable&mask]
            rows.append(dict(condition=name,horizon_minutes=horizon,n=len(x),baseline_n=len(baseline),
                             signed_forward_mean_pct=x.mean(),baseline_mean_pct=baseline.mean(),
                             win_frequency=(x>0).mean() if len(x) else None,
                             baseline_win_frequency=(baseline>0).mean() if len(baseline) else None,status='exploratory'))
    return rows


def lead_lag(stock,etf):
    d=stock[['timestamp','date','own']].merge(etf[['timestamp','own']],on='timestamp',suffixes=('_stock','_etf'))
    return [dict(etf_lead_minutes=lag*5,n=int(pd.concat([d.own_stock,d.groupby('date').own_etf.shift(lag)],axis=1).dropna().shape[0]),
                 correlation=d.own_stock.corr(d.groupby('date').own_etf.shift(lag)),status='exploratory') for lag in [0,1,3,6,12]]


def redundancy(etfs):
    rows=[]
    symbols=sorted(etfs)
    for i,a in enumerate(symbols):
        for b in symbols[i+1:]:
            result=pair(etfs[a],etfs[b],key='timestamp',return_col='own')
            rows.append(dict(etf_a=a,etf_b=b,n=result['n'],correlation=result['correlation'],
                             likely_redundant=bool(abs(result['correlation'])>=.95) if pd.notna(result['correlation']) else None))
    return rows
