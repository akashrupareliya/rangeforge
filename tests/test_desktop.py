from pathlib import Path
import importlib.util
import io
import json
import threading
import urllib.request
import urllib.error
import zipfile
import pytest
from rangeforge.engine import run
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('desktop_app',ROOT/'app.py')
app=importlib.util.module_from_spec(spec);spec.loader.exec_module(app)

@pytest.fixture(scope='module')
def workspace(tmp_path_factory):
    root=tmp_path_factory.mktemp('desktop')
    spec=importlib.util.spec_from_file_location('demo',ROOT/'scripts'/'synthetic_demo.py')
    demo=importlib.util.module_from_spec(spec);spec.loader.exec_module(demo)
    demo.generate(root/'data'/'synthetic')
    (root/'data'/'synthetic'/'READY').write_text('Synthetic')
    return root

def request():
    return dict(mode='demo',symbol='AAPL',months=6,modules=['range','weekly','etf','intraday','witching'],indicators=True,benchmarks='',calendar='')

def test_lookback_preserves_indicator_warmup(workspace):
    q=request();q.update(modules=['range','weekly'],indicators=False,months=1)
    a,_=app.research_request(q,workspace)
    q['months']=6;b,_=app.research_request(q,workspace)
    assert a['report']['coverage']['recent_sessions']<b['report']['coverage']['recent_sessions']
    assert a['report']['modules']['range']['latest']==b['report']['modules']['range']['latest']
    assert a['report']['experiment_hash']!=b['report']['experiment_hash']

@pytest.mark.parametrize('change,match',[({'symbol':'../bad'},'ticker'),({'modules':[]},'at least one'),({'modules':['range']},'Select intraday'),({'months':True},'Lookback'),({'benchmarks':'../SPY'},'benchmark'),({'mode':'unknown'},'data source')])
def test_invalid_request_rejected(workspace,change,match):
    q=request();q.update(change)
    with pytest.raises(ValueError,match=match):app.research_request(q,workspace)

def test_real_engine_modules_cache_and_export(workspace):
    result,artifact=app.research_request(request(),workspace)
    r=result['report']
    assert r['synthetic'] and not r['findings']
    assert r['modules']['intraday']['n_sessions']>60
    assert r['modules']['intraday']['signal_experiments']
    assert r['modules']['etf']['relationships']['QQQ']['lead_lag']
    assert r['modules']['witching']['status']=='missing_official_calendar'
    again,_=app.research_request(request(),workspace)
    assert again['cache_hit'] and again['report']==r
    with zipfile.ZipFile(io.BytesIO(app.result_zip(r,artifact))) as z:
        assert z.testzip() is None
        assert json.loads(z.read('report.json'))==r
        assert 'daily.csv' in z.namelist() and 'AAPL_intraday.csv' in z.namelist()

def test_http_workflow_and_request_protection(workspace):
    server=app.create_server(workspace);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}'
    def post(payload,headers):
        req=urllib.request.Request(url+'/api/research',json.dumps(payload).encode(),headers=headers)
        return urllib.request.urlopen(req,timeout=60)
    try:
        assert server.server_address[0]=='127.0.0.1'
        with urllib.request.urlopen(url+'/health') as response: assert json.load(response)['status']=='ok'
        with urllib.request.urlopen(url+'/api/config') as response: config=json.load(response)
        headers={'Content-Type':'application/json','Origin':url,'X-RangeForge-Token':config['token']}
        for bad in [dict(headers,Origin='https://example.com'),dict(headers,**{'X-RangeForge-Token':'wrong'})]:
            with pytest.raises(urllib.error.HTTPError) as err:post(request(),bad)
            assert err.value.code==403
        q=request();q.update(modules=['range'],indicators=False)
        with post(q,headers) as response: result=json.load(response)
        with urllib.request.urlopen(url+'/download/'+result['download_id']+'?json') as response:
            assert json.load(response)==result['report']
            assert 'attachment' in response.headers['Content-Disposition']
        q.update(mode='local',folder=str(workspace/'absent'),as_of='2025-12-01T00:00:00Z')
        with pytest.raises(urllib.error.HTTPError) as err: post(q,headers)
        assert err.value.code==400 and b'No results were substituted' in err.value.read()
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
