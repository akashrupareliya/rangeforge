"""Bounded chronological experiments with session-block uncertainty."""
import numpy as np
import pandas as pd


def block_interval(values, seed=17, repeats=4999, block=5, alpha=.05):
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) < max(20, 2*block):
        return [None, None]
    rng = np.random.default_rng(seed)
    starts = rng.integers(0,len(x),size=(repeats,int(np.ceil(len(x)/block))))
    idx = ((starts[:,:,None]+np.arange(block)) % len(x)).reshape(repeats,-1)[:,:len(x)]
    draws = x[idx].mean(axis=1)
    return np.quantile(draws, [alpha/2, 1-alpha/2]).tolist()


def predictive(frame, feature, horizon, family_size=1):
    """Expanding OOS OLS: own return baseline vs own + lag-known ETF return.

    Splits are whole sessions, with a full-session embargo. Standardization is
    unnecessary for OLS. Outcomes never cross a session. CI clusters overlapping
    horizon errors within a session, then resamples five-session blocks.
    """
    cols = ['date','own',feature,horizon]
    d = frame[cols].dropna().copy()
    dates = sorted(d.date.unique())
    if len(dates) < 60:
        return dict(status='insufficient_data', n_sessions=len(dates))
    losses, effects = [], []
    for fold in range(3):
        start = int(len(dates)*(.5+fold/6))
        end = int(len(dates)*(.5+(fold+1)/6))
        train = d[d.date.isin(dates[:max(0,start-1)])]
        test = d[d.date.isin(dates[start:end])].copy()
        if len(train) < 30 or test.empty:
            continue
        y = train[horizon].to_numpy()
        a = np.column_stack([np.ones(len(train)), train.own])
        b = np.column_stack([a, train[feature]])
        if np.linalg.matrix_rank(b) < 3:
            continue
        pa = np.column_stack([np.ones(len(test)), test.own]) @ np.linalg.lstsq(a,y,rcond=None)[0]
        pb = np.column_stack([np.ones(len(test)), test.own,test[feature]]) @ np.linalg.lstsq(b,y,rcond=None)[0]
        test['gain'] = (test[horizon]-pa)**2 - (test[horizon]-pb)**2
        test['base'] = (test[horizon]-pa)**2
        effects.append(float(test.gain.mean()))
        losses.append(test.groupby('date')[['gain','base']].mean())
    if not losses:
        return dict(status='degenerate', n_sessions=len(dates))
    loss = pd.concat(losses).sort_index()
    ci = block_interval(loss.gain, alpha=.05/max(1,family_size))
    base = float(loss.base.mean())
    return dict(status='out_of_sample', n_sessions=len(loss), n_observations=len(d),
                mse_improvement=float(loss.gain.mean()), relative_mse_improvement=float(loss.gain.mean()/base) if base else None,
                simultaneous_ci=ci, family_size=family_size, fold_effects=effects,
                robust=len(effects)==3 and min(effects)>0 and ci[0] is not None and ci[0]>0)


def filter_findings(candidates, minimum_effect=.02, minimum_sessions=30):
    selected = []
    for c in sorted(candidates, key=lambda c: (-(c.get('relative_mse_improvement') or 0), c['id'])):
        if c.get('status')!='out_of_sample' or not c.get('robust') or c.get('n_sessions',0)<minimum_sessions:
            continue
        if (c.get('relative_mse_improvement') or 0)<minimum_effect or c.get('mechanical_unresolved', True) or c.get('synthetic', True):
            continue
        if c.get('leveraged') or c.get('redundancy_group') in {x.get('redundancy_group') for x in selected}:
            continue
        selected.append(c)
        if len(selected)==5:
            break
    return selected
