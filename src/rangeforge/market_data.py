"""Provider-backed, incremental historical cache. No AI and no synthetic fallback."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import quote
import json
import os
import re
import time
import uuid
import hashlib
import numpy as np
import pandas as pd
from .data import calendar, validate

SYMBOL=re.compile(r'^[A-Z][A-Z0-9]*(?:[.-][A-Z0-9]+)*$')
LIMITS={'1d':None,'1h':729,'5m':59}


def valid_symbol(value):
    return isinstance(value,str) and len(value)<=20 and bool(SYMBOL.fullmatch(value))


def data_directory(root, configured=None):
    value=configured or os.environ.get('RANGEFORGE_DATA_DIR')
    path=Path(value).expanduser() if value else Path(root)/'data'/'market'
    if not path.is_absolute(): path=Path(root)/path
    path.mkdir(parents=True,exist_ok=True)
    return path.resolve()


class YahooFinance:
    name='Yahoo Finance / yfinance'
    def fetch(self,symbol,interval,start,end):
        import yfinance as yf
        ticker=yf.Ticker(symbol.replace('.','-'))
        frame=ticker.history(start=start,end=end,interval=interval,auto_adjust=False,back_adjust=False,
                             repair=False,actions=True,prepost=False,keepna=True,timeout=15,raise_errors=True)
        meta=ticker.history_metadata
        if meta.get('exchangeTimezoneName') not in ('America/New_York','US/Eastern') or meta.get('currency')!='USD':
            raise ValueError('Only US-listed USD equity/ETF history is supported')
        return frame


class YahooChart:
    """Alternate Yahoo transport, not an independent data-source guarantee."""
    name='Yahoo Finance / chart fallback'
    def fetch(self,symbol,interval,start,end):
        from curl_cffi import requests
        params=dict(period1=int(pd.Timestamp(start,tz='America/New_York').timestamp()),
                    period2=int(pd.Timestamp(end,tz='America/New_York').timestamp()),interval=interval,
                    events='div,splits',includePrePost='false')
        response=requests.get('https://query1.finance.yahoo.com/v8/finance/chart/'+quote(symbol.replace('.','-'),safe=''),params=params,impersonate='chrome',timeout=20)
        response.raise_for_status();payload=response.json()['chart']
        if payload.get('error'): raise ValueError(payload['error'].get('description','Yahoo chart error'))
        result=payload['result'][0];meta=result['meta']
        if meta.get('exchangeTimezoneName') not in ('America/New_York','US/Eastern') or meta.get('currency')!='USD':
            raise ValueError('Only US-listed USD equity/ETF history is supported')
        frame=pd.DataFrame(result['indicators']['quote'][0],index=pd.to_datetime(result.get('timestamp',[]),unit='s',utc=True).tz_convert('America/New_York'))
        frame.columns=[x.title() for x in frame.columns]
        frame['Stock Splits']=0.
        for event in result.get('events',{}).get('splits',{}).values():
            day=pd.Timestamp(event['date'],unit='s',tz='UTC').tz_convert('America/New_York').date()
            frame.loc[frame.index.date==day,'Stock Splits']=event['numerator']/event['denominator']
        return frame


def normalize(raw,interval,now):
    if raw is None or raw.empty: raise ValueError('Provider returned no history; check ticker, coverage or provider availability')
    d=raw.copy();d.columns=[str(c).lower().replace(' ','_') for c in d.columns]
    required=['open','high','low','close','volume']
    if not set(required)<=set(d): raise ValueError('Provider response lacks OHLCV columns')
    stamps=pd.DatetimeIndex(d.index)
    if stamps.tz is None: raise ValueError('Provider timestamps have no timezone')
    dates=stamps.tz_convert('America/New_York').strftime('%Y-%m-%d')
    d=d[required+(['stock_splits'] if 'stock_splits' in d else [])].copy()
    d['date']=dates
    sched=calendar(min(dates),max(dates));sched=sched[sched['close']<=now-pd.Timedelta(minutes=20)]
    sessions={str(k)[:10]:v for k,v in sched.iterrows()}
    notes=[]
    if interval=='1d':
        d=d[d.date.isin(sessions)].copy()
    else:
        minutes=5 if interval=='5m' else 60
        starts=stamps.tz_convert('UTC')
        d['timestamp']=starts+pd.Timedelta(minutes=minutes)
        keep=[]
        for date,g in d.groupby('date',sort=True):
            if date not in sessions: continue
            session=sessions[date]
            # Discard Yahoo's partial closing hourly bar; never upsample it to five minutes.
            g=g[(g.timestamp>session['open'])&(g.timestamp<=session['close'])]
            expected=pd.date_range(session['open']+pd.Timedelta(minutes=minutes),session['close'],freq=f'{minutes}min').as_unit('ns')
            if not pd.DatetimeIndex(g.timestamp).as_unit('ns').equals(expected) or g[required].isna().any().any():
                notes.append(f'Excluded incomplete {interval} session {date}')
                continue
            keep.append(g)
        if not keep: raise ValueError('No complete regular-session intraday data available')
        d=pd.concat(keep)
        # The research engine requires consecutive sessions. Use the most recent complete block.
        have=set(d.date);ordered=[str(x)[:10] for x in sched.index if str(x)[:10]<=d.date.max()]
        block=[]
        for date in reversed(ordered):
            if date not in have: break
            block.append(date)
        omitted=len(have)-len(block)
        if omitted: notes.append(f'Using latest contiguous block; excluded {omitted} older sessions across data gaps')
        d=d[d.date.isin(block)].copy()
    if d.empty: raise ValueError('No completed sessions in provider response')
    for col in required: d[col]=pd.to_numeric(d[col],errors='raise')
    if not np.isfinite(d[required].to_numpy()).all(): raise ValueError('Provider returned non-finite OHLCV')
    if d.date.duplicated().any() and interval=='1d': raise ValueError('Provider returned duplicate daily sessions')
    return d.reset_index(drop=True),notes


class Snapshot:
    def __init__(self): self.datasets={};self.status=[]
    def load(self,symbol,interval):
        if (symbol,interval) not in self.datasets: raise FileNotFoundError(f'Unavailable provider history: {symbol} {interval}')
        frame,meta=self.datasets[symbol,interval]
        return frame.copy(),dict(meta)


class MarketCache:
    def __init__(self,root,providers=None,now=None,progress=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        order=os.environ.get('RANGEFORGE_PROVIDERS','yfinance,yahoo-chart').split(',')
        available={'yfinance':YahooFinance,'yahoo-chart':YahooChart}
        if providers is None and any(name.strip() not in available for name in order):
            raise ValueError('RANGEFORGE_PROVIDERS must list yfinance and/or yahoo-chart')
        self.providers=providers if providers is not None else [available[name.strip()]() for name in order]
        self.now=pd.Timestamp(now if now is not None else datetime.now(timezone.utc)).tz_convert('UTC')
        self.progress=progress or (lambda message:None)
    def get(self,symbol,interval,start,refresh=False):
        if not valid_symbol(symbol) or interval not in LIMITS: raise ValueError('Invalid ticker or interval')
        start=pd.Timestamp(start).normalize()
        if LIMITS[interval]: start=max(start,(self.now.tz_convert('America/New_York').tz_localize(None)-pd.Timedelta(days=LIMITS[interval])).normalize()+pd.Timedelta(days=1))
        schedule=calendar(start,self.now.date());schedule=schedule[(schedule.index>=start)&(schedule['close']<=self.now-pd.Timedelta(minutes=20))]
        if schedule.empty: raise ValueError('No completed exchange sessions in requested window')
        end=pd.Timestamp(schedule.index[-1])+pd.Timedelta(days=1)
        path=self.root/f'{symbol}_{interval}.cache.json'
        cached=None
        try:
            cached=json.loads(path.read_text(encoding='utf-8'))
            if cached.get('format')!=1 or cached['meta']['symbol']!=symbol or cached['meta']['interval']!=interval: cached=None
            if cached is not None:
                digest=hashlib.sha256(json.dumps(cached['records'],sort_keys=True).encode()).hexdigest()
                if cached.get('digest',digest)!=digest: cached=None
        except (OSError,ValueError,KeyError): pass
        old=pd.DataFrame(cached['records']) if cached else pd.DataFrame()
        if not old.empty and interval!='1d': old['timestamp']=pd.to_datetime(old.timestamp,utc=True)
        checked=pd.Timestamp(cached['checked_at']) if cached else pd.Timestamp('1970-01-01',tz='UTC')
        age=(self.now-checked).total_seconds()
        present=set(old.date) if not old.empty else set()
        wanted=[str(x)[:10] for x in schedule.index]
        missing=[d for d in wanted if d not in present]
        # A recent unsuccessful prefix probe (e.g. IPO) is not repeated on every click.
        if cached and age<21600 and not refresh:
            missing=[d for d in missing if d<cached['queried_start'] or d>cached['queried_end']]
        windows=[]
        if missing:
            group=[missing[0]]
            positions={d:i for i,d in enumerate(wanted)}
            for d in missing[1:]:
                if positions[d]==positions[group[-1]]+1: group.append(d)
                else: windows.append((group[0],str((pd.Timestamp(group[-1])+pd.Timedelta(days=1)).date())));group=[d]
            windows.append((group[0],str((pd.Timestamp(group[-1])+pd.Timedelta(days=1)).date())))
        if not old.empty and (refresh or age>=86400 or (missing and missing[-1]>max(present))):
            windows.append((wanted[max(0,len(wanted)-3)],str(end.date())))
        # Merge overlapping fetch windows.
        merged=[]
        for a,b in sorted(windows):
            if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
            else: merged.append((a,b))
        frames=[old] if not old.empty else [];errors=[];sources=[];fetched=False;notes=list(cached['meta'].get('provider_warnings',[])) if cached else [];split_reset=False
        for a,b in merged:
            succeeded=False
            for provider in self.providers:
                self.progress(f'Downloading {symbol} {interval}: {a} to {b} · {provider.name}')
                try:
                    raw=provider.fetch(symbol,interval,a,b)
                    part,issues=normalize(raw,interval,self.now)
                    validation_meta=dict(source=provider.name,retrieved_at=self.now.isoformat(),adjustment='split_adjusted_ohlcv',synthetic=False,symbol=symbol,interval=interval,timestamp_convention='bar_end')
                    validate(part,validation_meta,interval,self.now)
                    # New split or changed adjusted overlap invalidates historical price levels.
                    if not old.empty:
                        key='date' if interval=='1d' else 'timestamp'
                        overlap=old[[key,'close']].merge(part[[key,'close']],on=key,suffixes=('_old','_new'))
                        changed=not overlap.empty and ((overlap.close_new/overlap.close_old-1).abs()>.15).any()
                        split='stock_splits' in part and part.loc[~part.date.isin(present),'stock_splits'].fillna(0).ne(0).any()
                        if changed or split:
                            self.progress(f'Rebuilding outdated split-adjusted cache for {symbol} {interval}')
                            raw=provider.fetch(symbol,interval,str(min(start,pd.Timestamp(old.date.min())).date()),str(end.date()))
                            part,issues=normalize(raw,interval,self.now)
                            validate(part,validation_meta,interval,self.now)
                            frames=[];split_reset=True
                    frames.append(part);notes.extend(issues);sources.append(provider.name);fetched=True;succeeded=True;break
                except Exception as exc: errors.append(f'{provider.name}: {type(exc).__name__}: {str(exc)[:220]}')
            if not succeeded: notes.append(f'Download unavailable for {symbol} {interval} ({a} to {b}); cache retained if present')
        if not frames: raise ValueError('; '.join(errors) or 'No available history')
        key='date' if interval=='1d' else 'timestamp'
        combined=pd.concat(frames,ignore_index=True).drop_duplicates(key,keep='last').sort_values(key).reset_index(drop=True)
        source=', '.join(dict.fromkeys(([cached['meta']['source']] if cached and not split_reset else [])+sources))
        meta=dict(source=source,retrieved_at=self.now.isoformat() if fetched else cached['meta']['retrieved_at'],adjustment='split_adjusted_ohlcv',synthetic=False,symbol=symbol,interval=interval,timestamp_convention='bar_end',adjustment_note='Yahoo OHLC (auto_adjust=False); no dividend-adjusted close or price repair. Split basis is provider asserted.',provider_warnings=notes)
        selected=combined[combined.date>=str(start.date())].copy()
        if selected.empty: raise ValueError('Cached data has no observations in requested window')
        # Full validation before cache replacement; corrupt data never replaces a good snapshot.
        if interval in ('1d','5m'): selected,_,issues=validate(selected,meta,interval,self.now);notes.extend(issues)
        else:
            from .data import validate as validate_hourly
            selected,_,issues=validate_hourly(selected,meta,interval,self.now);notes.extend(issues)
        if fetched:
            records=json.loads(combined.to_json(orient='records',date_format='iso'))
            payload=dict(format=1,records=records,digest=hashlib.sha256(json.dumps(records,sort_keys=True).encode()).hexdigest(),meta=meta,checked_at=self.now.isoformat(),queried_start=str(start.date()),queried_end=str((end-pd.Timedelta(days=1)).date()))
            temp=path.with_suffix('.'+uuid.uuid4().hex+'.tmp');temp.write_text(json.dumps(payload,allow_nan=False),encoding='utf-8');os.replace(temp,path)
        self.progress(f'{symbol} {interval}: {len(selected)} observations ready')
        status=dict(symbol=symbol,interval=interval,source=source,start=selected.date.min(),end=selected.date.max(),observations=len(selected),last_refresh=meta['retrieved_at'],cache_status='refreshed' if fetched else ('stale cache' if errors else 'cache hit'),requested_windows=merged,warnings=notes,provider_errors=errors,coverage_limit_days=LIMITS[interval])
        return selected,meta,status


def prepare(root,symbol,benchmarks,months,modules,refresh=False,providers=None,now=None,progress=None):
    cache=MarketCache(root,providers,now,progress);snapshot=Snapshot()
    start=(cache.now.tz_convert('America/New_York').tz_localize(None)-pd.DateOffset(months=months)-pd.Timedelta(days=200)).normalize()
    if 'witching' in modules: start=min(start,(cache.now.tz_localize(None)-pd.DateOffset(years=5)-pd.Timedelta(days=200)).normalize())
    symbols=list(dict.fromkeys([symbol]+(benchmarks if 'etf' in modules else [])+(['SPY'] if 'witching' in modules else [])))
    for ticker in symbols:
        for interval in (['1d','1h','5m'] if 'intraday' in modules else ['1d']):
            try:
                frame,meta,status=cache.get(ticker,interval,start,refresh)
                snapshot.datasets[ticker,interval]=(frame,meta);snapshot.status.append(status)
            except Exception as exc:
                snapshot.status.append(dict(symbol=ticker,interval=interval,cache_status='unavailable',error=str(exc),coverage_limit_days=LIMITS[interval]))
                if ticker==symbol and interval=='1d': raise ValueError(f'Cannot obtain daily history for {symbol}. {exc}') from exc
    return snapshot
