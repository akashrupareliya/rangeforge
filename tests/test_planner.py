"""Synthetic fixtures verify causal acquisition envelopes."""
import pandas as pd
import pytest
from rangeforge.data import calendar
from rangeforge.planner import range_plan

def test_range_plan_never_uses_target_day_or_future():
    dates=calendar('2024-01-01','2025-06-12').index
    d=pd.DataFrame(dict(date=dates.strftime('%Y-%m-%d'),open=100.,high=102.,low=99.,close=101.,volume=1000.))
    before=range_plan(d,'QQQ','2025-06-10',as_of='2025-06-10T13:30Z')
    d.loc[d.date>='2025-06-10','high']=9999
    after=range_plan(d,'QQQ','2025-06-10',as_of='2025-06-10T13:30Z')
    assert before==after and before['samples']>=20
    with pytest.raises(ValueError,match='stale'):
        range_plan(d[d.date<'2025-06-09'],'QQQ','2025-06-10',as_of='2025-06-10T13:30Z')
