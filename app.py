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
from rangeforge.engine import DEFAULT_MAP, run
from rangeforge.storage import read_parquet
from rangeforge.vault import dumps
ROOT=Path(__file__).resolve().parent

def research_request(request, root=ROOT):
    symbol=str(request.get('symbol','')).strip().upper()
    if not symbol.isascii() or not symbol.isalnum() or len(symbol)>12:
        raise ValueError('Use an alphanumeric US ticker, e.g. AAPL. Class-share punctuation is not supported.')
    modules=request.get('modules',[])
    if not isinstance(modules,list) or not modules: raise ValueError('Select at least one research module.')
    indicators=request.get('indicators',False)
    if indicators and 'intraday' not in modules: raise ValueError('Select intraday to run indicator studies.')
    demo=request.get('mode')=='demo'
    if request.get('mode') not in ('demo','local'): raise ValueError('Select a valid data source.')
    etfs=request.get('benchmarks','').strip()
    etfs=[s.strip().upper() for s in etfs.split(',') if s.strip()] if etfs else DEFAULT_MAP.get(symbol,['SPY','QQQ'])
    if len(etfs)>12 or any(not s.isascii() or not s.isalnum() or len(s)>12 for s in etfs):
        raise ValueError('Use at most 12 comma-separated alphanumeric benchmark tickers.')
    etfs=list(dict.fromkeys(s for s in etfs if s!=symbol))
    data=root/'data'/'synthetic' if demo else Path(request.get('folder','')).expanduser()
    as_of='2025-12-01T00:00:00Z' if demo else request.get('as_of','')
    vault=root/'vault'/('demo' if demo else 'local')
    if demo and not (data/'READY').exists():
        from scripts.synthetic_demo import generate
        generate(data)
        (data/'READY').write_text('Synthetic fixtures only',encoding='utf-8')
    before={p.parent.name:p.stat().st_mtime_ns for p in vault.glob('*/report.json')}
    start=time.perf_counter()
    report=run(data,symbol,as_of,vault,modules,{'lookback_months':request.get('months',6),'etf_map':{symbol:etfs},'signal_research':bool(indicators)},request.get('calendar') or None)
    artifact=vault/report['experiment_hash']
    hit=before.get(report['experiment_hash'])==(artifact/'report.json').stat().st_mtime_ns
    return dict(report=report,cache_hit=hit,seconds=round(time.perf_counter()-start,3),months=request.get('months',6)),artifact

def result_zip(report,artifact):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('report.json',dumps(report))
        for p in artifact.glob('*.parquet'):
            archive.writestr(p.stem+'.csv',read_parquet(p).to_csv(index=False))
    return buf.getvalue()

def create_server(root=ROOT,port=0):
    root=Path(root); token=secrets.token_urlsafe(32); results={}; lock=threading.Lock()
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
            if path=='/health': return self.send(200,'{"status":"ok"}')
            if path=='/': return self.send(200,(root/'web'/'index.html').read_bytes(),'text/html; charset=utf-8')
            if path in ('/app.js','/style.css'):
                return self.send(200,(root/'web'/path[1:]).read_bytes(),'text/javascript; charset=utf-8' if path.endswith('.js') else 'text/css; charset=utf-8')
            if path=='/api/config': return self.send(200,json.dumps(dict(token=token,default_folder=str(root/'data'/'local'),as_of=datetime.now(timezone.utc).replace(microsecond=0).isoformat(),mapping=DEFAULT_MAP)))
            if path=='/api/guide': return self.send(200,(root/'references'/'data.md').read_bytes(),'text/plain; charset=utf-8')
            if path.startswith('/download/'):
                key=path.split('/')[-1]
                if key not in results: return self.send(404,'{"error":"Run research first"}')
                result,artifact=results[key]; kind=urlsplit(self.path).query
                if kind=='json': return self.send(200,dumps(result['report']),filename=result['report']['symbol']+'-research.json')
                if kind=='zip': return self.send(200,result_zip(result['report'],artifact),'application/zip',result['report']['symbol']+'-research.zip')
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
                result,artifact=research_request(request,root)
                key=secrets.token_urlsafe(18);results[key]=(result,artifact)
                while len(results)>20: results.pop(next(iter(results)))
                self.send(200,dumps(dict(result,download_id=key)))
            except Exception as exc:
                self.send(400,json.dumps({'error':f'Research could not run: {exc}. No results were substituted.'}))
            finally: lock.release()
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler);server.daemon_threads=True
    return server

if __name__=='__main__':
    server=create_server();print(f'http://127.0.0.1:{server.server_port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
