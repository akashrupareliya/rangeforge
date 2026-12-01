import numpy as np
import pandas as pd
from rangeforge.relationships import partial_correlation,lead_lag
from rangeforge.witching import research
from rangeforge.metrics import daily
from rangeforge.data import calendar
import pytest


def test_market_partial_removes_common_factor():
    rng=np.random.default_rng(13);n=5000;m=rng.normal(size=n)
    def frame(v):return pd.DataFrame({'date':np.arange(n),'return_pct':v})
    result=partial_correlation(frame(m+rng.normal(0,.1,n)),frame(m+rng.normal(0,.1,n)),frame(m))
    assert abs(result['partial_correlation'])<.05


def test_lead_lag_never_crosses_session():
    a=pd.DataFrame({'date':['a','a','b','b'],'timestamp':[1,2,3,4],'own':[1,2,3,4]})
    result=lead_lag(a,a)
    assert result[1]['n']==2
    assert result[2]['n']==0


def test_expiration_requires_official_source():
    events=pd.DataFrame({'date':['2025-03-21'],'source_url':['https://example.com'],'verified_at':['2025-01-01']})
    with pytest.raises(ValueError,match='official'):
        research(pd.DataFrame(),events,pd.DataFrame())


def test_shifted_expiration_offset_uses_sessions():
    s=calendar('2025-01-02','2025-11-28').loc['2025-01-02':'2025-11-28']
    d=daily(pd.DataFrame({'date':s.index.astype(str).str[:10],'open':100.,'high':102.,'low':99.,'close':101.,'volume':1000.}))
    e=pd.DataFrame({'date':['2025-03-21','2025-06-20','2025-09-19'],'source_url':['https://cdn.cboe.com/calendar.pdf']*3,'verified_at':['2025-01-01']*3})
    r=research(d,e,s)
    assert len(r['results'])==30
    assert {x['offset'] for x in r['results']}=={-2,-1,0,1,2}
    assert all(x['status']=='exploratory' for x in r['results'])
