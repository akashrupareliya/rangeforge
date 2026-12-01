"""Fast offline installation acceptance check with explicitly synthetic data."""
import sys
from pathlib import Path
import tempfile
import numpy as np
import http.server
import yfinance
from rangeforge.market_data import valid_symbol
assert valid_symbol("GOOGL") and valid_symbol("BRK-B")
from rangeforge.metrics import daily
from rangeforge.engine import run
from rangeforge.data import LocalProvider
sys.path.insert(0,str(Path(__file__).resolve().parent))
from synthetic_demo import generate

with tempfile.TemporaryDirectory(prefix='rangeforge-check-') as temp:
    root=Path(temp)
    generate(root/'data',intraday=False)
    raw,_=LocalProvider(root/'data').load('AAPL','1d')
    assert np.isfinite(daily(raw).atr14.iloc[-1])
    first=run(root/'data','AAPL','2025-12-01T00:00:00Z',root/'vault',['range','weekly'])
    second=run(root/'data','AAPL','2025-12-01T00:00:00Z',root/'vault',['range','weekly'])
    assert first==second and first['synthetic']
    assert not first['findings']
print('PASS: imports, synthetic research, cache round trip; no AI calls.')
