"""Completed five-minute bars, exchange-open anchored hourly features."""
import numpy as np
import pandas as pd
from .metrics import rsi


def analyze(bars, daily, schedule):
    b = bars.copy()
    bydate = daily.set_index('date')
    pieces, hours = [], []
    for date, g in b.groupby('date', sort=True):
        g = g.copy()
        op = schedule.loc[pd.Timestamp(date), 'open']
        g['minute'] = ((g.timestamp-op).dt.total_seconds()/60).astype(int)
        g['own'] = g.close.pct_change()*100
        g['from_open_pct'] = (g.close/g.open.iloc[0]-1)*100
        g['cum_volume'] = g.volume.cumsum()
        g['vwap'] = (((g.high+g.low+g.close)/3)*g.volume).cumsum()/g.cum_volume.replace(0,np.nan)
        g['range_so_far'] = g.high.cummax()-g.low.cummin()
        g['adr_consumed_pct'] = np.nan
        g['prior_day_high'],g['prior_day_low'] = np.nan,np.nan
        if date in bydate.index:
            row = bydate.loc[date]
            g['adr_consumed_pct'] = 100*g.range_so_far/row.prior_adr
            g['prior_day_high'],g['prior_day_low'] = row.prior_high,row.prior_low
            g['gap_pct'] = row.gap_pct
            g['ema_open_distance_pct'] = row.ema_open_distance_pct
        for minutes in [5,15,30]:
            opening = g[g.minute<=minutes]
            g[f'or{minutes}_high'] = opening.high.max()
            g[f'or{minutes}_low'] = opening.low.min()
            g.loc[g.minute<minutes,[f'or{minutes}_high',f'or{minutes}_low']] = np.nan
        # Strictly future bars: do not include the observation candle's extremes.
        future_high = g.high.iloc[::-1].cummax().iloc[::-1].shift(-1)
        future_low = g.low.iloc[::-1].cummin().iloc[::-1].shift(-1)
        g['post_up_pct'] = 100*(future_high/g.close-1)
        g['post_down_pct'] = 100*(1-future_low/g.close)
        for minutes in [5,15,30,60]:
            g[f'fwd{minutes}'] = (g.close.shift(-minutes//5)/g.close-1)*100
        for end in range(60, int(g.minute.max())+1,60):
            chunk = g[(g.minute>end-60)&(g.minute<=end)]
            if len(chunk)==12:
                hours.append(dict(timestamp=chunk.timestamp.iloc[-1],close=chunk.close.iloc[-1]))
        pieces.append(g)
    out = pd.concat(pieces).sort_values('timestamp').reset_index(drop=True)
    # Same-time cumulative volume only from preceding completed sessions.
    out['same_time_rvol'] = out.groupby('minute').cum_volume.transform(lambda s: s/s.shift().rolling(20,min_periods=20).mean())
    if hours:
        h = pd.DataFrame(hours).sort_values('timestamp')
        h['hourly_rsi14'] = rsi(h.close)
        out = pd.merge_asof(out,h[['timestamp','hourly_rsi14']],on='timestamp',direction='backward')
    else:
        out['hourly_rsi14'] = np.nan
    for upper in [55,60,65,70,75]:
        out[f'rsi_bull_{upper}'] = (out.hourly_rsi14>=upper).where(out.hourly_rsi14.notna())
        out[f'rsi_bear_{100-upper}'] = (out.hourly_rsi14<=100-upper).where(out.hourly_rsi14.notna())
    return out


def summaries(frame):
    rows=[]
    for date,g in frame.groupby('date'):
        rows.append(dict(date=date, high_time=g.loc[g.high.idxmax(),'timestamp'].isoformat(),
                         low_time=g.loc[g.low.idxmin(),'timestamp'].isoformat(),
                         late_range_pct=100*(g.tail(6).high.max()-g.tail(6).low.min())/g.close.iloc[-1],
                         gap_continuation=bool(np.sign(g.get('gap_pct',pd.Series([np.nan])).iloc[0])==np.sign(g.from_open_pct.iloc[-1])) if 'gap_pct' in g and pd.notna(g.gap_pct.iloc[0]) else None))
    return rows
