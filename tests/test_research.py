import json
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from rangeforge.metrics import daily,wilder,rsi,distribution,weekly
from rangeforge.data import validate,calendar,LocalProvider,reconcile
from rangeforge.intraday import analyze
from rangeforge.engine import run,compact
from rangeforge.vault import fingerprint,merge_incremental
from rangeforge.evidence import filter_findings,predictive,block_interval


@pytest.fixture(scope='module')
def fixture_data(tmp_path_factory):
    root=tmp_path_factory.mktemp('synthetic')
    path=Path(__file__).parents[1]/'scripts/synthetic_demo.py'
    spec=importlib.util.spec_from_file_location('demo',path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    mod.generate(root)
    return root


def test_wilder_seed_and_recurrence():
    a=wilder(pd.Series(range(1,17)))
    assert a.iloc[:13].isna().all()
    assert a.iloc[13]==7.5
    assert a.iloc[14]==pytest.approx((7.5*13+15)/14)


def test_rsi_limits():
    assert rsi(pd.Series(np.arange(30,dtype=float))).iloc[-1]==100
    assert rsi(pd.Series(np.ones(30))).iloc[-1]==0


def test_metrics_and_either_no_double_count():
    d=pd.DataFrame(dict(date=['2025-01-02'],open=[100],high=[102],low=[98],close=[101],volume=[10]))
    r=daily(d)
    assert r.range_low_pct.iloc[0]==pytest.approx(400/98)
    assert r.range_high_pct.iloc[0]==pytest.approx(400/102)
    assert r.gap_pct.isna().all()
    assert distribution(r)['threshold_frequency'][0]['either']==1


def test_early_close_holiday_and_dst():
    s=calendar('2025-03-01','2025-11-30')
    assert '2025-07-04' not in s.index
    assert (s.loc['2025-11-28','close']-s.loc['2025-11-28','open']).total_seconds()==210*60
    assert s.loc['2025-03-07','open'].hour==14
    assert s.loc['2025-03-10','open'].hour==13


@pytest.mark.parametrize('mutation',['duplicate','missing','ohlc','zero','unordered','incomplete','adjustment'])
def test_bad_data_rejected(fixture_data,mutation):
    d,m=LocalProvider(fixture_data).load('AAPL','1d')
    cutoff='2025-12-01T00:00:00Z'
    if mutation=='duplicate': d=pd.concat([d,d.tail(1)])
    if mutation=='missing': d=d.drop(10)
    if mutation=='ohlc': d.loc[0,'high']=1
    if mutation=='zero': d.loc[0,'low']=0
    if mutation=='unordered': d=d.iloc[::-1]
    if mutation=='incomplete': cutoff='2025-11-28T15:00:00Z';m['retrieved_at']=cutoff
    if mutation=='adjustment': m['adjustment']='raw'
    with pytest.raises(ValueError):validate(d,m,'1d',cutoff)


def test_intraday_future_mutation_does_not_change_features(fixture_data):
    p=LocalProvider(fixture_data)
    d,m=p.load('AAPL','1d');d,s,_=validate(d,m,'1d','2025-12-01T00:00:00Z')
    b,m=p.load('AAPL','5m');b,_,_=validate(b,m,'5m','2025-12-01T00:00:00Z')
    b=b[b.date.isin(b.date.unique()[:5])].copy()
    a=analyze(b,daily(d),s)
    pivot=b.timestamp.iloc[150]
    altered=b.copy();mask=altered.timestamp>pivot
    altered.loc[mask,['open','high','low','close']]*=2
    z=analyze(altered,daily(d),s)
    keys=['vwap','range_so_far','hourly_rsi14','or30_high','adr_consumed_pct']
    pd.testing.assert_frame_equal(a.loc[a.timestamp<=pivot,keys],z.loc[z.timestamp<=pivot,keys])
    assert a.groupby('date').fwd60.apply(lambda x:x.tail(12).isna().all()).all()


def test_opening_range_unavailable_until_complete(fixture_data):
    p=LocalProvider(fixture_data);d,m=p.load('AAPL','1d');d,s,_=validate(d,m,'1d','2025-12-01T00:00:00Z')
    b,m=p.load('AAPL','5m');b,_,_=validate(b,m,'5m','2025-12-01T00:00:00Z')
    a=analyze(b[b.date==b.date.iloc[0]],daily(d),s)
    assert a.loc[a.minute<30,'or30_high'].isna().all()
    assert a.loc[a.minute==30,'or30_high'].notna().all()
    assert a.post_up_pct.iloc[-1]!=a.post_up_pct.iloc[-1]


def test_cache_schema_and_reproducibility(fixture_data,tmp_path):
    a=run(fixture_data,'AAPL','2025-12-01T00:00:00Z',tmp_path,['range','weekly','witching'])
    b=run(fixture_data,'AAPL','2025-12-01T00:00:00Z',tmp_path,['range','weekly','witching'])
    assert a==b
    assert a['synthetic'] and a['findings']==[]
    import jsonschema
    schema=json.loads((Path(__file__).parents[1]/'schemas/report.schema.json').read_text())
    jsonschema.validate(a,schema)
    assert len(json.dumps(compact(a)))<4000
    assert len(list(tmp_path.glob('*/daily.parquet')))==1


def test_week_is_incomplete_at_boundary(fixture_data):
    d,m=LocalProvider(fixture_data).load('AAPL','1d');d,s,_=validate(d,m,'1d','2025-12-01T00:00:00Z')
    w=weekly(daily(d.head(1)),s)
    assert not w.complete.iloc[0]


def test_hash_and_incremental_corrections():
    a=pd.DataFrame({'date':['2025-01-02'],'close':[100]})
    b=pd.DataFrame({'date':['2025-01-02'],'close':[101]})
    assert fingerprint({'x':a},{})!=fingerprint({'x':b},{})
    assert merge_incremental(a,b,'date').close.tolist()==[101]


def test_filter_blocks_synthetic_and_mechanical():
    c=dict(id='x',status='out_of_sample',robust=True,n_sessions=100,relative_mse_improvement=.5,redundancy_group='x',synthetic=False,mechanical_unresolved=False)
    assert len(filter_findings([c]))==1
    assert filter_findings([dict(c,synthetic=True)])==[]
    assert filter_findings([dict(c,mechanical_unresolved=True)])==[]


def test_oos_detects_known_relationship():
    rng=np.random.default_rng(11);n=180
    x=rng.normal(size=n)
    d=pd.DataFrame({'date':pd.bdate_range('2024-01-01',periods=n).astype(str),'own':rng.normal(size=n),'etf':x,'target':2*x+rng.normal(0,.1,n)})
    result=predictive(d,'etf','target',4)
    assert result['status']=='out_of_sample'
    assert result['robust']
    assert result['relative_mse_improvement']>.9
    assert result['n_sessions']==90


def test_block_uncertainty_is_deterministic():
    assert block_interval(range(100))==block_interval(range(100))


def test_intraday_missing_candle_and_naive_time_fail(fixture_data):
    d,m=LocalProvider(fixture_data).load('AAPL','5m')
    with pytest.raises(ValueError,match='Missing/off-grid'):
        validate(d.drop(5),m,'5m','2025-12-01T00:00:00Z')
    d.loc[0,'timestamp']='2025-01-02T14:35:00'
    with pytest.raises(ValueError,match='Naive'):
        validate(d,m,'5m','2025-12-01T00:00:00Z')


def test_daily_intraday_adjustment_mismatch_fails(fixture_data):
    p=LocalProvider(fixture_data)
    d,m=p.load('AAPL','1d')
    b,m=p.load('AAPL','5m');b,_,_=validate(b,m,'5m','2025-12-01T00:00:00Z')
    assert reconcile(d,b)==[]
    d.loc[0,'close']*=2
    with pytest.raises(ValueError,match='mismatch'):
        reconcile(d,b)
