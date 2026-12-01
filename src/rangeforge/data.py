"""Strict interchange contract; providers are replaceable, data is never invented."""
from pathlib import Path
from typing import Protocol
import json
import re
import numpy as np
import pandas as pd
import exchange_calendars as xc
from .storage import read_parquet


class Provider(Protocol):
    def load(self, symbol: str, interval: str) -> tuple[pd.DataFrame, dict]: ...


class LocalProvider:
    def __init__(self, root):
        self.root = Path(root)

    def load(self, symbol, interval):
        if not re.fullmatch(r'[A-Z][A-Z0-9]*(?:[.-][A-Z0-9]+)*',symbol) or interval not in ('1d', '5m','1h'):
            raise ValueError('Invalid symbol or interval')
        stem = self.root / f'{symbol}_{interval}'
        meta = json.loads(Path(str(stem)+'.json').read_text())
        parquet = Path(str(stem)+'.parquet')
        frame = read_parquet(parquet) if parquet.exists() else pd.read_csv(Path(str(stem)+'.csv'))
        return frame, meta


def calendar(start, end):
    # Include full bounding weeks so partial weeks cannot masquerade as complete.
    a, b = pd.Timestamp(start), pd.Timestamp(end)
    a -= pd.Timedelta(days=7)
    b += pd.Timedelta(days=7)
    return xc.get_calendar('XNYS', start=a, end=b).schedule


def validate(frame, meta, interval, as_of):
    for key in ['source', 'retrieved_at', 'adjustment', 'synthetic', 'symbol', 'interval']:
        if key not in meta:
            raise ValueError(f'Missing provenance: {key}')
    if meta['adjustment'] != 'split_adjusted_ohlcv':
        raise ValueError('Require consistently split-adjusted OHLC and volume; no dividend-only adjusted close')
    if meta['interval'] != interval or not isinstance(meta['synthetic'], bool):
        raise ValueError('Invalid metadata interval/synthetic flag')
    now = pd.Timestamp(as_of)
    if now.tzinfo is None:
        raise ValueError('as_of must have an explicit timezone')
    retrieved = pd.Timestamp(meta['retrieved_at'])
    if retrieved.tzinfo is None or retrieved > now:
        raise ValueError('retrieved_at must be timezone-aware and no later than as_of')
    d = frame.copy()
    timekey = 'date' if interval == '1d' else 'timestamp'
    required = [timekey, 'open', 'high', 'low', 'close', 'volume']
    if not set(required) <= set(d):
        raise ValueError(f'Required columns: {required}')
    if len(d) == 0 or len(d) > 1000000:
        raise ValueError('Dataset empty or exceeds one million bars')
    if d[timekey].duplicated().any():
        raise ValueError('Duplicate candles')
    for col in required[1:]:
        d[col] = pd.to_numeric(d[col], errors='raise')
    if not np.isfinite(d[required[1:]].to_numpy()).all():
        raise ValueError('Non-finite OHLCV')
    if (d[['open','high','low','close']] <= 0).any().any() or (d.volume < 0).any():
        raise ValueError('Invalid price or volume')
    if ((d.high < d[['open','close','low']].max(axis=1)) | (d.low > d[['open','close','high']].min(axis=1))).any():
        raise ValueError('Invalid OHLC relationships')
    if interval == '1d':
        dates = pd.to_datetime(d.date, format='%Y-%m-%d', errors='raise')
        d['date'] = dates.dt.strftime('%Y-%m-%d')
    else:
        if meta.get('timestamp_convention') != 'bar_end':
            raise ValueError('Intraday timestamps must label bar ends')
        if any(pd.Timestamp(t).tzinfo is None for t in d.timestamp):
            raise ValueError('Naive intraday timestamps')
        d['timestamp'] = pd.to_datetime(d.timestamp, utc=True)
        d['date'] = d.timestamp.dt.tz_convert('America/New_York').dt.strftime('%Y-%m-%d')
    if not d[timekey].is_monotonic_increasing:
        raise ValueError('Candles must be sorted')
    if d[timekey].duplicated().any():
        raise ValueError('Duplicate normalized timestamps')
    sched = calendar(d.date.min(), d.date.max())
    sessions = {str(i)[:10]: r for i, r in sched.iterrows()}
    for date, g in d.groupby('date'):
        if date not in sessions:
            raise ValueError(f'Non-session date: {date}')
        s = sessions[date]
        if s['close'] > now:
            raise ValueError(f'Incomplete session: {date}')
        if interval in ('5m','1h'):
            minutes=5 if interval=='5m' else 60
            expected = pd.date_range(s['open'] + pd.Timedelta(minutes=minutes), s['close'], freq=f'{minutes}min')
            actual=pd.DatetimeIndex(g.timestamp).as_unit('ns')
            if not actual.equals(expected.as_unit('ns')):
                raise ValueError(f'Missing/off-grid/extended-session candles: {date}')
    expected_dates = [k for k in sessions if d.date.min() <= k <= d.date.max()]
    if set(expected_dates) != set(d.date):
        raise ValueError('Missing trading sessions inside dataset')
    # Flag rather than automatically correcting genuine large moves or undisclosed splits.
    daily_close = d.groupby('date').close.last()
    warnings = []
    if daily_close.pct_change().abs().gt(.4).any():
        warnings.append('Large discontinuity: verify split adjustment before interpreting')
    age = (now.tz_convert('America/New_York').date()-pd.Timestamp(d.date.max()).date()).days
    if age > 7:
        warnings.append(f'Historical/stale dataset: latest session is {age} calendar days before as_of')
    return d.reset_index(drop=True), sched, warnings


def reconcile(daily_bars,intraday_bars):
    aggregated=intraday_bars.groupby('date').agg(open=('open','first'),high=('high','max'),low=('low','min'),close=('close','last'),volume=('volume','sum'))
    joined=daily_bars.set_index('date').join(aggregated,lsuffix='_daily',rsuffix='_intraday',how='inner')
    if joined.empty: raise ValueError('Daily and intraday data have no overlapping sessions')
    for col in ['open','high','low','close']:
        if not np.allclose(joined[col+'_daily'],joined[col+'_intraday'],rtol=1e-5,atol=.005):
            raise ValueError(f'Daily/intraday {col} mismatch; verify adjustment and session definitions')
    # Consolidated daily volume may include auction adjustments absent from bars.
    ratio=joined.volume_intraday/joined.volume_daily.replace(0,np.nan)
    return ['Daily/intraday volume differs by more than 5%; verify provider definitions'] if ((ratio-1).abs()>.05).any() else []
