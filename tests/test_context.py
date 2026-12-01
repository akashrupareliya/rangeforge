import pandas as pd
from rangeforge.context import level_outcomes,weekly_intraday,time_of_day,weekday_stability


def test_first_close_crossing_only():
    d=pd.DataFrame({'date':['2025-01-02']*4,'close':[99,101,99,102],
                    'prior_day_high':[100]*4,'fwd5':[0,1,0,-1],
                    'fwd15':[0,2,0,-2],'fwd30':[0,3,0,-3],'fwd60':[0,4,0,-4]})
    rows=level_outcomes(d)
    assert rows[0]['n_sessions']==1
    assert rows[0]['signed_mean_pct']==1


def test_weekly_extreme_timestamps():
    stamps=pd.to_datetime(['2025-01-02T15:00:00Z','2025-01-03T15:00:00Z'])
    d=pd.DataFrame({'date':['2025-01-02','2025-01-03'],'timestamp':stamps,'high':[105,104],'low':[99,98]})
    rows=weekly_intraday(d)
    assert rows[0]['high_timestamp']==stamps[0].isoformat()
    assert rows[0]['low_timestamp']==stamps[1].isoformat()


def test_time_of_day_does_not_invent_remaining_adr():
    d=pd.DataFrame({'date':['a','b'],'minute':[30,30],'adr_consumed_pct':[110,130],
                    'same_time_rvol':[1,2],'post_up_pct':[.2,.4],'post_down_pct':[.3,.5]})
    result=time_of_day(d)[0]
    assert result['median_adr_consumed_pct']==120
    assert abs(result['median_post_up_pct']-.3)<1e-9
