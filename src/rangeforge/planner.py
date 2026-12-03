"""Prior-session range envelopes for bounded data acquisition, not price targets."""
import hashlib
import json
import numpy as np
import pandas as pd
from .data import calendar
from .metrics import daily
from .market_data import valid_symbol


def range_plan(bars, symbol, session, *, as_of, quantile=.8, buffer_atr=.15,
               weekday=True, lookback=252, min_samples=20, min_dte=3, max_dte=7,
               max_contracts=24, provenance=None):
    if not valid_symbol(symbol): raise ValueError('Invalid US symbol')
    cutoff=pd.Timestamp(as_of)
    if cutoff.tz is None: raise ValueError('as_of must include a timezone')
    target=pd.Timestamp(session).normalize()
    if target.tz is not None: raise ValueError('session must be a date without timezone')
    sched=calendar(target-pd.Timedelta(days=14),target+pd.Timedelta(days=1))
    if target not in sched.index: raise ValueError('Target is not a trading session')
    if cutoff>sched.loc[target,'close']: raise ValueError('Decision cutoff must not be after target session close')
    if not (.5<=quantile<=.99 and 0<=buffer_atr<=1 and 20<=lookback<=1260 and 10<=min_samples<=100):
        raise ValueError('Invalid range parameters')
    if not (0<=min_dte<=max_dte<=366 and 1<=max_contracts<=100): raise ValueError('Invalid contract limits')
    d=bars.copy();d['date']=pd.to_datetime(d.date).dt.strftime('%Y-%m-%d')
    # Filter before validating/calculating: later candles must not change an earlier plan.
    d=d[d.date<str(target.date())].sort_values('date').tail(lookback+60)
    if d.empty: raise ValueError('No prior history')
    historical=calendar(d.date.min(),d.date.max())
    allowed={str(k)[:10] for k,v in historical.iterrows() if v['close']<=cutoff}
    d=d[d.date.isin(allowed)].reset_index(drop=True)
    prices=['open','high','low','close','volume']
    if d.date.duplicated().any() or not np.isfinite(d[prices].to_numpy(dtype=float)).all(): raise ValueError('Invalid daily history')
    if (d[['open','high','low','close']]<=0).any().any() or (d.volume<0).any(): raise ValueError('Invalid prices or volume')
    if (d.high<d[['open','close','low']].max(axis=1)).any() or (d.low>d[['open','close','high']].min(axis=1)).any(): raise ValueError('Invalid OHLC')
    expected=calendar(d.date.min(),target-pd.Timedelta(days=1)).loc[d.date.min():str((target-pd.Timedelta(days=1)).date())]
    if set(d.date)!={str(k)[:10] for k in expected.index}: raise ValueError('Daily history has missing sessions or is stale for this target')
    f=daily(d);prev=f.close.shift()
    f['up_from_prior']=(f.high/prev-1).clip(lower=0)
    f['down_from_prior']=(1-f.low/prev).clip(lower=0)
    history=f.dropna(subset=['up_from_prior','down_from_prior']).tail(lookback)
    sample=history[pd.to_datetime(history.date).dt.weekday==target.weekday()] if weekday else history
    warnings=[];basis='same_weekday' if weekday else 'all_sessions'
    if len(sample)<min_samples and weekday:
        sample=history;basis='all_sessions_fallback';warnings.append('Insufficient same-weekday sample; using all prior sessions')
    if len(sample)<min_samples or pd.isna(f.atr14.iloc[-1]): raise ValueError('Insufficient daily history / ATR warm-up')
    anchor=float(f.close.iloc[-1]);atr=float(f.atr14.iloc[-1]);adr=float(f.adr20.iloc[-1])
    up=float(sample.up_from_prior.quantile(quantile));down=float(sample.down_from_prior.quantile(quantile))
    plan=dict(schema_version='1.0',symbol=symbol,session=str(target.date()),as_of=cutoff.isoformat(),
              anchor=anchor,anchor_date=d.date.iloc[-1],anchor_basis='prior completed close',atr14=atr,adr20=adr,
              lower=max(.001,anchor*(1-down)-buffer_atr*atr),upper=anchor*(1+up)+buffer_atr*atr,
              quantile=quantile,buffer_atr=buffer_atr,basis=basis,samples=len(sample),
              history_start=d.date.iloc[0],history_end=d.date.iloc[-1],min_dte=min_dte,max_dte=max_dte,
              max_contracts=max_contracts,delta_filter={'min_abs_delta':.50,'max_abs_delta':.65,'policy':'only when point-in-time Greeks exist'},
              provenance=provenance or {},warnings=warnings,
              interpretation='Historical acquisition envelope, not a calibrated forecast, price target or trading signal. Excludes far strikes; strategies outside this envelope are not evaluated.')
    plan['input_hash']=hashlib.sha256(d.to_json(orient='records').encode()).hexdigest()
    plan['plan_id']=hashlib.sha256(json.dumps(plan,sort_keys=True,default=str).encode()).hexdigest()
    return plan


def select_contracts(contracts, plan, *, require_delta=False):
    """Select only evidenced contracts. Missing listing/observations never prove existence."""
    d=contracts.copy();needed={'contract_id','strike','expiry','right','observed_at','underlying'}
    if not needed<=set(d): raise ValueError('Contract selection requires point-in-time identifiers and observations')
    at=pd.Timestamp(plan['as_of']);observed=pd.to_datetime(d.observed_at,utc=True,errors='raise')
    expiry=pd.to_datetime(d.expiry,errors='raise');days=(expiry.dt.normalize()-pd.Timestamp(plan['session'])).dt.days
    mask=(d.underlying==plan['symbol'])&(observed<=at)&d.strike.between(plan['lower'],plan['upper'])&days.between(plan['min_dte'],plan['max_dte'])&d.right.isin(['C','P'])
    if 'listed_at' in d: mask &= pd.to_datetime(d.listed_at,utc=True)<=at
    if 'delisted_at' in d: mask &= d.delisted_at.isna()|(pd.to_datetime(d.delisted_at,utc=True)>at)
    if 'adjusted' in d: mask &= ~d.adjusted.fillna(True).astype(bool)
    if require_delta:
        if not {'delta','greeks_at'}<=set(d): raise ValueError('Point-in-time delta unavailable; do not approximate with moneyness')
        mask &= d.delta.abs().between(.50,.65)&(pd.to_datetime(d.greeks_at,utc=True)<=at)
    d=d.loc[mask].copy();d['distance']=(d.strike-plan['anchor']).abs()
    d=d.sort_values(['expiry','distance','contract_id']).drop_duplicates('contract_id')
    truncated=len(d)>plan['max_contracts']
    return d.head(plan['max_contracts']).drop(columns='distance'),dict(truncated=truncated,matched=len(d),completeness='observed_only',delta_filtered=require_delta)
