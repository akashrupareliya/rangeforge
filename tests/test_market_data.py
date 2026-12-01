"""Offline provider-contract tests. Fake adapters generate labeled test fixtures only."""
from pathlib import Path
import importlib.util
import json
import pandas as pd
import pytest
from rangeforge.market_data import MarketCache,prepare,normalize,valid_symbol,data_directory
from rangeforge.data import calendar

class FixtureProvider:
    name='TEST FIXTURE ADAPTER'
    def __init__(self,fail=False): self.calls=[];self.fail=fail
    def fetch(self,symbol,interval,start,end):
        self.calls.append((symbol,interval,start,end))
        if self.fail: raise ConnectionError('fixture outage')
        sched=calendar(start,end).loc[start:pd.Timestamp(end)-pd.Timedelta(days=1)]
        if interval=='1d': index=pd.DatetimeIndex(sched.index).tz_localize('America/New_York')
        else:
            mins=5 if interval=='5m' else 60
            values=[]
            for _,s in sched.iterrows():values.extend(pd.date_range(s['open'],s['close']-pd.Timedelta(minutes=1),freq=f'{mins}min'))
            index=pd.DatetimeIndex(values)
        return pd.DataFrame({'Open':100.,'High':102.,'Low':99.,'Close':101.,'Volume':1000.,'Stock Splits':0.},index=index)


def test_empty_cache_incremental_reuse_and_refresh(tmp_path):
    adapter=FixtureProvider();cache=MarketCache(tmp_path,[adapter],now='2025-11-26T22:00:00Z')
    a,meta,status=cache.get('GOOGL','1d','2025-11-01')
    assert len(adapter.calls)==1 and len(a)>10 and not meta['synthetic']
    cache.get('GOOGL','1d','2025-11-01');assert len(adapter.calls)==1
    later=MarketCache(tmp_path,[adapter],now='2025-12-01T22:00:00Z')
    b,_,_=later.get('GOOGL','1d','2025-11-01')
    assert len(b)>len(a)
    assert all(x[2]>='2025-11-26' for x in adapter.calls[1:])
    n=len(adapter.calls);later.get('GOOGL','1d','2025-11-01',refresh=True)
    assert len(adapter.calls)==n+1 and adapter.calls[-1][2]>='2025-11-25'


def test_fallback_and_offline_stale_cache(tmp_path):
    bad=FixtureProvider(True);good=FixtureProvider()
    cache=MarketCache(tmp_path,[bad,good],now='2025-11-26T22:00:00Z')
    _,_,s=cache.get('AAPL','1d','2025-11-01')
    assert bad.calls and good.calls and s['provider_errors']
    old=MarketCache(tmp_path,[bad],now='2025-12-01T22:00:00Z')
    d,_,s=old.get('AAPL','1d','2025-11-01')
    assert d.date.max()=='2025-11-26' and s['cache_status']=='stale cache'
    with pytest.raises(ValueError,match='outage'):old.get('NVDA','1d','2025-11-01')


def test_benchmarks_coverage_limits_and_no_upsampling(tmp_path):
    adapter=FixtureProvider()
    snapshot=prepare(tmp_path,'NVDA',['QQQ','SPY','SOXX','SMH','SOXL'],6,['range','etf','intraday'],providers=[adapter],now='2025-12-01T22:00:00Z')
    assert len(snapshot.datasets)==18
    assert {x[0] for x in adapter.calls}=={'NVDA','QQQ','SPY','SOXX','SMH','SOXL'}
    for _,interval,start,_ in adapter.calls:
        if interval=='5m':assert pd.Timestamp(start)>=pd.Timestamp('2025-10-03')
    hours,_=snapshot.load('NVDA','1h');five,_=snapshot.load('NVDA','5m')
    assert len(hours)>14 and len(five)>14
    assert (hours.timestamp.dt.minute==30).all()


def test_optional_intraday_failure_does_not_remove_daily(tmp_path):
    class DailyOnly(FixtureProvider):
        def fetch(self,symbol,interval,start,end):
            if interval!='1d': raise ValueError('No intraday entitlement')
            return super().fetch(symbol,interval,start,end)
    snapshot=prepare(tmp_path,'TSLA',['SPY'],6,['range','etf','intraday'],providers=[DailyOnly()],now='2025-12-01T22:00:00Z')
    assert ('TSLA','1d') in snapshot.datasets and ('TSLA','5m') not in snapshot.datasets
    assert any(x['cache_status']=='unavailable' for x in snapshot.status)


def test_invalid_prices_not_cached_and_complete_sessions_only(tmp_path):
    class Bad(FixtureProvider):
        def fetch(self,*args):
            d=super().fetch(*args);d.iloc[2,d.columns.get_loc('High')]=1;return d
    with pytest.raises(ValueError,match='OHLC'):MarketCache(tmp_path,[Bad()],now='2025-12-01T22:00:00Z').get('SPY','1d','2025-11-01')
    assert not list(tmp_path.glob('*.cache.json'))
    raw=FixtureProvider().fetch('SPY','5m','2025-11-26','2025-12-02')
    normalized,notes=normalize(raw,'5m',pd.Timestamp('2025-12-01T15:00:00Z'))
    assert normalized.date.max()=='2025-11-28'
    assert len(normalized[normalized.date=='2025-11-28'])==42


def test_symbols_relative_paths_and_corrupt_cache(tmp_path):
    assert all(valid_symbol(x) for x in ['GOOGL','BRK-B','BRK.B','SPY','SOXX'])
    assert not any(valid_symbol(x) for x in ['../GOOGL','A/B','', '^VIX','AAPL;bad'])
    assert data_directory(tmp_path,'portable/cache')==tmp_path/'portable'/'cache'
    p=tmp_path/'QQQ_1d.cache.json';p.write_text('broken')
    _,_,s=MarketCache(tmp_path,[FixtureProvider()],now='2025-12-01T22:00:00Z').get('QQQ','1d','2025-11-01')
    assert s['cache_status']=='refreshed' and json.loads(p.read_text())['format']==1


def test_split_rebuild_replaces_outdated_history(tmp_path):
    adapter=FixtureProvider();MarketCache(tmp_path,[adapter],now='2025-11-26T22:00:00Z').get('AAPL','1d','2025-11-01')
    class Split(FixtureProvider):
        def fetch(self,*args):
            d=super().fetch(*args);d[['Open','High','Low','Close']]/=2;d['Volume']*=2;return d
    split=Split();d,_,_=MarketCache(tmp_path,[split],now='2025-12-01T22:00:00Z').get('AAPL','1d','2025-11-01')
    assert d.close.eq(50.5).all() and any(x[2]=='2025-11-01' for x in split.calls)
