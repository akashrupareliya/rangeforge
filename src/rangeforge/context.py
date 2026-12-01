"""Weekly levels, weekday stability, regimes and time-of-day aggregates."""
import pandas as pd
from .evidence import block_interval


def weekday_stability(daily):
    midpoint=len(daily)//2
    rows=[]
    for day in ['Monday','Tuesday','Wednesday','Thursday','Friday']:
        effects=[];counts=[]
        for part in [daily.iloc[:midpoint],daily.iloc[midpoint:]]:
            group=part[part.weekday==day].range_avg_pct
            baseline=part[part.weekday!=day].range_avg_pct
            effects.append(group.mean()-baseline.mean());counts.append(len(group))
        rows.append(dict(weekday=day,n_periods=counts,effect_pct_points=effects,status='exploratory',
                         consistent_direction=bool(effects[0]*effects[1]>0)))
    return rows


def weekly_intraday(frame):
    b=frame.copy();b['week']=pd.to_datetime(b.date).dt.to_period('W-FRI').astype(str)
    return [dict(week=week,high_timestamp=g.loc[g.high.idxmax(),'timestamp'].isoformat(),
                 low_timestamp=g.loc[g.low.idxmin(),'timestamp'].isoformat()) for week,g in b.groupby('week')]


def level_outcomes(frame):
    rows=[]
    for label,column,direction in [('prior_day_high','prior_day_high',1),('prior_day_low','prior_day_low',-1),
                                   ('prior_week_high','prior_week_high',1),('prior_week_low','prior_week_low',-1)]:
        if column not in frame:continue
        # First completed-bar close crossing only; not an assumed fill at the level.
        crossed=(frame.close-frame[column])*direction>0
        previous=(frame.groupby('date').close.shift()-frame[column])*direction<=0
        sample=frame[crossed&previous].groupby('date',sort=True).head(1)
        for horizon in [5,15,30,60]:
            x=sample[f'fwd{horizon}'].dropna()*direction
            rows.append(dict(level=label,horizon_minutes=horizon,n_sessions=len(x),
                             signed_mean_pct=x.mean(),continuation_frequency=(x>0).mean() if len(x) else None,
                             reversal_frequency=(x<0).mean() if len(x) else None,
                             ci=block_interval(x,alpha=.05/16),status='exploratory'))
    return rows


def time_of_day(frame):
    rows=[]
    for minute,g in frame.groupby('minute'):
        if minute%30!=0:continue
        rows.append(dict(minute_after_open=int(minute),n_sessions=int(g.date.nunique()),
            median_adr_consumed_pct=g.adr_consumed_pct.median(),median_rvol=g.same_time_rvol.median(),
            median_post_up_pct=g.post_up_pct.median(),median_post_down_pct=g.post_down_pct.median()))
    return rows
