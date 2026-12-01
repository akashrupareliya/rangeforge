"""Loopback-only app using Python's standard library and the shared engine."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
import io
import json
import secrets
import threading
import time
import zipfile
import os
import pandas as pd
from rangeforge.market_data import valid_symbol, data_directory, prepare
from rangeforge.engine import DEFAULT_MAP, run
from rangeforge.storage import read_parquet
from rangeforge.vault import dumps
ROOT=Path(__file__).resolve().parent

def research_request(request, root=ROOT, progress=None):
    progress=progress or (lambda message:None)
    symbol=str(request.get('symbol','')).strip().upper()
    if not valid_symbol(symbol):
        raise ValueError('Use a valid US stock or ETF ticker, e.g. AAPL or BRK-B.')
    modules=request.get('modules',[])
    if not isinstance(modules,list) or not modules: raise ValueError('Select at least one research module.')
    indicators=request.get('indicators',False)
    if indicators and 'intraday' not in modules: raise ValueError('Select intraday to run indicator studies.')
    demo=request.get('mode')=='demo'
    if request.get('mode','auto') not in ('demo','local','auto'): raise ValueError('Select a valid data source.')
    etfs=request.get('benchmarks','').strip()
    etfs=[s.strip().upper() for s in etfs.split(',') if s.strip()] if etfs else DEFAULT_MAP.get(symbol,['SPY','QQQ'])
    if len(etfs)>12 or any(not valid_symbol(s) for s in etfs):
        raise ValueError('Use at most 12 comma-separated alphanumeric benchmark tickers.')
    etfs=list(dict.fromkeys(s for s in etfs if s!=symbol))
    auto=request.get('mode','auto')=='auto'
    data=root/'data'/'synthetic' if demo else (data_directory(root,request.get('folder')) if auto else Path(request.get('folder','')).expanduser())
    as_of='2025-12-01T00:00:00Z' if demo else request.get('as_of','')
    vault=data/'research-vault' if auto else root/'vault'/('demo' if demo else 'local')
    provider=None
    if auto:
        progress('Preparing historical data and benchmarks…')
        provider=prepare(data,symbol,etfs,request.get('months',6),modules,refresh=bool(request.get('refresh')),progress=progress)
        timestamps=[pd.Timestamp(meta['retrieved_at']) for _,meta in provider.datasets.values()]
        as_of=max([pd.Timestamp.now('UTC').normalize()]+timestamps).isoformat()
    if demo and not (data/'READY').exists():
        from scripts.synthetic_demo import generate
        generate(data)
        (data/'READY').write_text('Synthetic fixtures only',encoding='utf-8')
    before={p.parent.name:p.stat().st_mtime_ns for p in vault.glob('*/report.json')}
    start=time.perf_counter()
    progress('Validating history and calculating research…')
    report=run(data,symbol,as_of,vault,modules,{'lookback_months':request.get('months',6),'etf_map':{symbol:etfs},'signal_research':bool(indicators),'download_hourly':auto,'optional_data_failures':auto},request.get('calendar') or None,provider=provider)
    if provider is not None:
        for status in provider.status:
            key=f"{status['symbol']}_{status['interval']}"
            status['research_status']='validated' if key in report['provenance'] else 'unavailable for selected research'
    artifact=vault/report['experiment_hash']
    hit=before.get(report['experiment_hash'])==(artifact/'report.json').stat().st_mtime_ns
    return dict(report=report,cache_hit=hit,seconds=round(time.perf_counter()-start,3),months=request.get('months',6),data_status=provider.status if provider else [],data_directory=str(data)),artifact

def result_zip(report,artifact,data_status=None):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('report.json',dumps(report))
        if data_status is not None: archive.writestr('data-access.json',dumps(data_status))
        for p in artifact.glob('*.parquet'):
            archive.writestr(p.stem+'.csv',read_parquet(p).to_csv(index=False))
    return buf.getvalue()

def create_server(root=ROOT,port=0):
    root=Path(root); token=secrets.token_urlsafe(32); results={}; lock=threading.Lock(); progress={'message':'Ready','running':False}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,format,*args): pass
        def send(self,status,body,mime='application/json',filename=None):
            if isinstance(body,str): body=body.encode('utf-8')
            self.send_response(status)
            for key,value in {'Content-Type':mime,'Content-Length':str(len(body)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"}.items(): self.send_header(key,value)
            if filename: self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
            self.end_headers();self.wfile.write(body)
        def host_valid(self): return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
        def do_GET(self):
            if not self.host_valid(): return self.send(403,'{"error":"Invalid local host"}')
            path=urlsplit(self.path).path
            if path=='/api/progress': return self.send(200,json.dumps(progress))
            if path=='/health': return self.send(200,'{"status":"ok"}')
            if path=='/': return self.send(200,(root/'web'/'index.html').read_bytes(),'text/html; charset=utf-8')
            if path in ('/app.js','/style.css'):
                return self.send(200,(root/'web'/path[1:]).read_bytes(),'text/javascript; charset=utf-8' if path.endswith('.js') else 'text/css; charset=utf-8')
            if path=='/api/config': return self.send(200,json.dumps(dict(token=token,default_folder=os.environ.get('RANGEFORGE_DATA_DIR','data/market'),as_of=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),mapping=DEFAULT_MAP)))
            if path=='/api/guide': return self.send(200,(root/'references'/'data.md').read_bytes(),'text/plain; charset=utf-8')
            if path.startswith('/download/'):
                key=path.split('/')[-1]
                if key not in results: return self.send(404,'{"error":"Run research first"}')
                result,artifact=results[key]; kind=urlsplit(self.path).query
                if kind=='json': return self.send(200,dumps(result['report']),filename=result['report']['symbol']+'-research.json')
                if kind=='zip': return self.send(200,result_zip(result['report'],artifact,result.get('data_status')),'application/zip',result['report']['symbol']+'-research.zip')
            self.send(404,'{"error":"Not found"}')
        def do_POST(self):
            origin=f'http://127.0.0.1:{self.server.server_port}'
            if not self.host_valid() or self.headers.get('Origin')!=origin or self.headers.get('X-RangeForge-Token')!=token:
                return self.send(403,'{"error":"Invalid local request; reload the app"}')
            if self.path!='/api/research': return self.send(404,'{"error":"Not found"}')
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.send(415,'{"error":"JSON required"}')
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=16384: return self.send(413,'{"error":"Request too large or empty"}')
                request=json.loads(self.rfile.read(length))
                if not isinstance(request,dict): raise ValueError('Expected research settings')
            except (ValueError,TypeError): return self.send(400,'{"error":"Invalid research request"}')
            if not lock.acquire(blocking=False): return self.send(409,'{"error":"Research is already running. Wait and retry."}')
            try:
                progress.update(running=True,message='Starting research…')
                result,artifact=research_request(request,root,progress=lambda message:progress.update(message=message))
                key=secrets.token_urlsafe(18);results[key]=(result,artifact)
                while len(results)>20: results.pop(next(iter(results)))
                self.send(200,dumps(dict(result,download_id=key)))
            except Exception as exc:
                self.send(400,json.dumps({'error':f'Research could not run: {exc}. No results were substituted.'}))
            finally:
                progress.update(running=False)
                lock.release()
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler);server.daemon_threads=True
    return server

if __name__=='__main__':
    server=create_server();print(f'http://127.0.0.1:{server.server_port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
