import importlib.util
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from rangeforge.engine import run,compact
from rangeforge.vault import merge_incremental
from rangeforge.evidence import predictive


@pytest.fixture(scope='module')
def benchmark_data(tmp_path_factory):
    path=Path(__file__).parents[1]/'benchmarks/dataset.py'
    spec=importlib.util.spec_from_file_location('fixture_generator',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    root=tmp_path_factory.mktemp('benchmark')
    first=module.generate(root/'a');second=module.generate(root/'b')
    assert first==second
    return root/'a'


def test_no_ai_key_or_network_and_cache_integrity(benchmark_data,tmp_path,monkeypatch):
    for name in ['OPENAI_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY']:
        monkeypatch.delenv(name,raising=False)
    def reject(*args,**kwargs):raise AssertionError('Network access attempted')
    monkeypatch.setattr(socket,'create_connection',reject)
    monkeypatch.setattr(socket.socket,'connect',reject)
    report=run(benchmark_data,'AAPL','2025-09-01T00:00:00Z',tmp_path,['range'])
    raw=pd.read_csv(benchmark_data/'AAPL_1d.csv')
    assert report['coverage']['recent_sessions']==int((raw.date>='2025-02-28').sum())
    table=tmp_path/report['experiment_hash']/'daily.parquet'
    expected=table.read_bytes()
    stamp=table.stat().st_mtime_ns
    assert run(benchmark_data,'AAPL','2025-09-01T00:00:00Z',tmp_path,['range'])==report
    assert table.stat().st_mtime_ns==stamp
    table.write_bytes(b'corrupted')
    repaired=run(benchmark_data,'AAPL','2025-09-01T00:00:00Z',tmp_path,['range'])
    assert repaired==report and table.read_bytes()==expected
    import jsonschema
    schema=json.loads((Path(__file__).parents[1]/'schemas/compact.schema.json').read_text())
    jsonschema.validate(compact(report),schema)


def test_incremental_refresh_equals_full_and_invalidates_cache(benchmark_data,tmp_path):
    d=pd.read_csv(benchmark_data/'AAPL_1d.csv')
    merged=merge_incremental(d.iloc[:100],d.iloc[95:],'date')
    pd.testing.assert_frame_equal(merged,d)
    changed=d.copy();changed.loc[120,'high']+=1
    corrected=merge_incremental(d,changed.iloc[120:121],'date')
    pd.testing.assert_frame_equal(corrected,changed)
    from rangeforge.metrics import daily
    pd.testing.assert_frame_equal(daily(corrected),daily(changed))
    from rangeforge.vault import fingerprint
    assert fingerprint({'d':d},{})!=fingerprint({'d':corrected},{})


def test_timestamp_merge_normalizes_equivalent_timezones():
    old=pd.DataFrame({'timestamp':pd.to_datetime(['2025-01-02T14:35:00Z']),'close':[1]})
    new=pd.DataFrame({'timestamp':['2025-01-02T09:35:00-05:00'],'close':[2]})
    merged=merge_incremental(old,new,'timestamp')
    assert len(merged)==1 and merged.close.iloc[0]==2


def test_placebo_feature_not_robust():
    rng=np.random.default_rng(41);n=360
    own=rng.normal(size=n)
    d=pd.DataFrame({'date':pd.bdate_range('2024-01-01',periods=n).astype(str),'own':own,
                    'placebo':rng.normal(size=n),'target':.5*own+rng.normal(size=n)})
    result=predictive(d,'placebo','target',family_size=4)
    assert not result['robust']


def test_hourly_rsi_waits_for_completed_hour(benchmark_data):
    from rangeforge.data import LocalProvider,validate
    from rangeforge.metrics import daily
    from rangeforge.intraday import analyze
    provider=LocalProvider(benchmark_data)
    d,m=provider.load('AAPL','1d');d,s,_=validate(d,m,'1d','2025-09-01T00:00:00Z')
    bars,m=provider.load('AAPL','5m');bars,_,_=validate(bars,m,'5m','2025-09-01T00:00:00Z')
    selected=bars[bars.date.isin(bars.date.unique()[:5])].copy()
    before=analyze(selected,daily(d),s)
    last_date=selected.date.iloc[-1]
    day=before[before.date==last_date]
    assert day.hourly_rsi14.iloc[0]==day.hourly_rsi14.iloc[10]
    changed=selected.copy()
    changed.loc[changed.date==last_date,['open','high','low','close']]*=2
    after=analyze(changed,daily(d),s)
    mask=(before.date==last_date)&(before.minute<60)
    assert before.loc[mask,'hourly_rsi14'].notna().all()
    pd.testing.assert_series_equal(before.loc[mask,'hourly_rsi14'],after.loc[mask,'hourly_rsi14'])


def test_incremental_cli_persists_append_and_correction(benchmark_data,tmp_path):
    from rangeforge.storage import read_parquet
    script=Path(__file__).parents[1]/'scripts/ingest.py'
    original=pd.read_csv(benchmark_data/'AAPL_1d.csv')
    incoming=tmp_path/'incoming.csv';destination=tmp_path/'data'
    def ingest(frame):
        frame.to_csv(incoming,index=False)
        completed=subprocess.run([sys.executable,str(script),'--incoming',str(incoming),'--metadata',str(benchmark_data/'AAPL_1d.json'),
            '--destination',str(destination),'--as-of','2025-09-01T00:00:00Z'],capture_output=True,text=True)
        assert completed.returncode==0,completed.stderr
    ingest(original.iloc[:100]);ingest(original.iloc[95:])
    pd.testing.assert_frame_equal(read_parquet(destination/'AAPL_1d.parquet'),original,check_dtype=False)
    corrected=original.copy();corrected.loc[120,'high']+=1
    ingest(corrected.iloc[120:121])
    pd.testing.assert_frame_equal(read_parquet(destination/'AAPL_1d.parquet'),corrected,check_dtype=False)
