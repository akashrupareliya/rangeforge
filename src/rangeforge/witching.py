"""Only supplied, sourced quarterly dates; never infer official expiration dates."""
import pandas as pd
from .evidence import block_interval


def research(daily, events, schedule, market=None, intraday_sessions=None):
    required={'date','source_url','verified_at'}
    if not required <= set(events) or events.empty:
        raise ValueError('Expiration calendar requires date, source_url, verified_at')
    if events.date.duplicated().any():
        raise ValueError('Duplicate expiration events')
    if not events.source_url.str.startswith(('https://www.cboe.com/','https://cdn.cboe.com/','https://www.optionseducation.org/')).all():
        raise ValueError('Use official Cboe/OCC expiration sources')
    if not pd.to_datetime(events.date).dt.month.isin([3,6,9,12]).all():
        raise ValueError('Only quarterly expirations are in scope')
    sessions=list(schedule.index.astype(str).str[:10])
    event_windows=set()
    for date in events.date:
        if date not in sessions:
            if daily.date.min()<=date<=daily.date.max():
                raise ValueError('Expiration date is not an exchange session')
            continue
        i=sessions.index(date)
        event_windows.update(sessions[max(0,i-2):i+3])
    d=daily.set_index('date').copy()
    # Regime is computed before observation, and market controls are never inferred.
    base=market if market is not None else daily
    regime=base.set_index('date').close.pct_change(20).shift()
    d['regime']=regime.apply(lambda x: None if pd.isna(x) else ('up' if x>0 else 'down')).reindex(d.index)
    control_name='SPY' if market is not None else 'stock fallback'
    metrics=['range_avg_pct','atr_normalized_range','up_pct','down_pct','gap_pct','relative_volume']
    if intraday_sessions:
        intraday=pd.DataFrame(intraday_sessions).set_index('date')
        d['late_range_pct']=intraday.late_range_pct.reindex(d.index)
        metrics.append('late_range_pct')
    results=[]
    for offset in [-2,-1,0,1,2]:
        for metric in metrics:
            diffs=[]
            for date in events.date:
                if date not in sessions:
                    continue
                i=sessions.index(date)+offset
                if i<0 or i>=len(sessions) or sessions[i] not in d.index:
                    continue
                row=d.loc[sessions[i]]
                if pd.isna(row.regime) or pd.isna(row[metric]):
                    continue
                distance=(pd.to_datetime(d.index)-pd.Timestamp(sessions[i])).days
                mask=(d.weekday==row.weekday)&(d.regime==row.regime)&(~d.index.isin(event_windows))&(abs(distance)<=90)&(abs(distance)>0)
                controls=d.loc[mask,metric].dropna()
                if len(controls)>=4:
                    diffs.append(float(row[metric]-controls.mean()))
            results.append(dict(offset=offset,metric=metric,n_events=len(diffs),matched_mean_difference=pd.Series(diffs,dtype=float).mean(),
                                ci=block_interval(diffs,block=4,alpha=.05/(5*len(metrics))),status='exploratory',
                                control=f'same weekday, +/-90 calendar days, past-only {control_name} trend; excludes every event window'))
    return dict(results=results,calendar=events.to_dict('records'),
                limitation=f'Regime source: {control_name}. No predictive claims; sparse events and dependence remain material. Intraday coverage may be shorter than daily history.')
