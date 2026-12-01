"""Point-in-time indicators and descriptive session statistics."""
import numpy as np
import pandas as pd

THRESHOLDS = [.25, .5, .75, 1., 1.5, 2., 3.]


def wilder(values, n=14):
    s = pd.Series(values, dtype=float)
    out = np.full(len(s),np.nan)
    # A missing observation restarts warmup; never bridge a data hole.
    run = []
    last = None
    for i, x in enumerate(s.to_numpy()):
        if not np.isfinite(x):
            run, last = [], None
            continue
        if last is None:
            run.append(x)
            if len(run) == n:
                last = float(np.mean(run))
        else:
            last = (last * (n - 1) + x) / n
        if last is not None:
            out[i] = last
    return pd.Series(out,index=s.index)


def ema(values,n=5):
    """SMA-seeded EMA, matching TA-Lib default compatibility."""
    s=pd.Series(values,dtype=float)
    out=np.full(len(s),np.nan);warm=[];last=None
    for i,x in enumerate(s.to_numpy()):
        if not np.isfinite(x):
            warm=[];last=None
            continue
        if last is None:
            warm.append(x)
            if len(warm)==n:last=float(np.mean(warm))
        else:last=last+2/(n+1)*(x-last)
        if last is not None:out[i]=last
    return pd.Series(out,index=s.index)


def rsi(close, n=14):
    change = close.diff()
    gain, loss = wilder(change.clip(lower=0), n), wilder(-change.clip(upper=0), n)
    result = 100 - 100 / (1 + gain / loss)
    result[(gain == 0) & (loss == 0)] = 0
    return result


def daily(bars):
    d = bars.copy()
    prev = d.close.shift()
    d['range'] = d.high - d.low
    d['range_low_pct'] = 100 * d['range'] / d.low
    d['range_high_pct'] = 100 * d['range'] / d.high
    d['range_avg_pct'] = (d.range_low_pct + d.range_high_pct) / 2
    d['up_pct'] = 100 * (d.high - d.open) / d.open
    d['down_pct'] = 100 * (d.open - d.low) / d.open
    d['oc_pct'] = 100 * (d.close / d.open - 1)
    d['gap_pct'] = 100 * (d.open / prev - 1)
    d['return_pct'] = 100 * (d.close / prev - 1)
    tr = pd.concat([d['range'], (d.high-prev).abs(), (d.low-prev).abs()], axis=1).max(axis=1)
    tr=tr.where(prev.notna())
    d['atr14'] = wilder(tr)
    d['atr_pct'] = 100 * d.atr14 / d.close
    d['adr20'] = d['range'].rolling(20).mean()
    d['adr_pct'] = 100 * d.adr20 / d.close
    d['prior_atr'] = d.atr14.shift()
    d['prior_adr'] = d.adr20.shift()
    d['atr_normalized_range'] = d['range'] / d.prior_atr
    d['relative_volume'] = d.volume / d.volume.shift().rolling(20).mean()
    d['ema5_prior'] = ema(d.close,5).shift()
    d['ema_open_distance_pct'] = 100 * (d.open / d.ema5_prior - 1)
    d['ema_open_abs_distance_pct'] = d.ema_open_distance_pct.abs()
    d['prior_high'], d['prior_low'] = d.high.shift(), d.low.shift()
    d['weekday'] = pd.to_datetime(d.date).dt.day_name()
    return d


def distribution(d):
    out = {}
    for key in ['range_avg_pct', 'up_pct', 'down_pct', 'gap_pct', 'oc_pct', 'atr_pct', 'adr_pct']:
        s = d[key].dropna()
        out[key] = dict(n=len(s), mean=s.mean(), median=s.median(), p25=s.quantile(.25), p75=s.quantile(.75), p90=s.quantile(.9))
    out['threshold_frequency'] = [{
        'threshold_pct': t, 'n': len(d),
        'up': (d.up_pct >= t).mean(), 'down': (d.down_pct >= t).mean(),
        'either': ((d.up_pct >= t) | (d.down_pct >= t)).mean(),
    } for t in THRESHOLDS]
    return out


def weekly(d, schedule):
    d = d.copy()
    d['week'] = pd.to_datetime(d.date).dt.to_period('W-FRI').astype(str)
    expected = pd.DataFrame({'date': schedule.index.astype(str).str[:10]})
    expected['week'] = pd.to_datetime(expected.date).dt.to_period('W-FRI').astype(str)
    rows = []
    for key, g in d.groupby('week', sort=True):
        high, low, op = g.high.max(), g.low.min(), g.open.iloc[0]
        rows.append(dict(week=key, complete=set(g.date)==set(expected[expected.week==key].date),
                         n=len(g), high=high, low=low, range=high-low,
                         range_low_pct=100*(high-low)/low, range_high_pct=100*(high-low)/high,
                         up_pct=100*(high/op-1), down_pct=100*(1-low/op),
                         high_date=g.loc[g.high.idxmax(), 'date'], low_date=g.loc[g.low.idxmin(), 'date']))
    w = pd.DataFrame(rows)
    if not w.empty:
        w['prior_high'] = w.high.where(w.complete).shift()
        w['prior_low'] = w.low.where(w.complete).shift()
        w['broke_prior_high'] = (w.high > w.prior_high).where(w.prior_high.notna())
        w['broke_prior_low'] = (w.low < w.prior_low).where(w.prior_low.notna())
    return w
