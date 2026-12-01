"""Start the local app without additional web-framework dependencies."""
from pathlib import Path
import sys
import threading
import webbrowser
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

def main():
    from app import create_server
    server=create_server()
    url=f'http://127.0.0.1:{server.server_port}'
    print(f'RangeForge is ready: {url}\nKeep this window open. Press Ctrl+C to stop.',flush=True)
    if '--no-browser' not in sys.argv:
        opener=threading.Timer(.5,webbrowser.open,args=(url,));opener.daemon=True;opener.start()
    try: server.serve_forever()
    except KeyboardInterrupt: print('RangeForge stopped.')
    finally: server.server_close()

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'RangeForge could not start: {exc}\nRun Install-RangeForge.bat to repair dependencies.',file=sys.stderr)
        sys.exit(1)
