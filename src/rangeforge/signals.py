"""Predeclared indicator condition research; no signals or parameter optimization."""
import numpy as np
import pandas as pd
from .evidence import block_interval


def research(frame):
    rows=[]
    # Fixed hypotheses; do not choose thresholds after looking at outcomes.
    for upper in [55,60,65,70,75]:
        for side in [1,-1]:
            condition=frame.hourly_rsi14.ge(upper) if side==1 else frame.hourly_rsi14.le(100-upper)
            for vwap in [False,True]:
                mask=condition.copy()
                if vwap: mask &= (frame.close-frame.vwap)*side>0
                for horizon in [5,15,30,60]:
                    valid=frame[f'fwd{horizon}'].notna() & frame.hourly_rsi14.notna()
                    sample=frame.loc[valid].copy()
                    sample['outcome']=sample[f'fwd{horizon}']*side
                    sample['selected']=mask.loc[sample.index]
                    dates=sorted(sample.date.unique())
                    split=int(len(dates)*.7)
                    train_dates,test_dates=dates[:max(0,split-1)],dates[split:]
                    periods={}
                    for label,keys in [('exploratory',train_dates),('held_out',test_dates)]:
                        p=sample[sample.date.isin(keys)]
                        selected=p[p.selected]
                        # Paired within-session effect controls for broad session direction.
                        effects=selected.groupby('date').outcome.mean()-p.groupby('date').outcome.mean()
                        periods[label]=dict(n_bars=len(selected),n_sessions=int(selected.date.nunique()),
                            mean_signed_return_pct=selected.outcome.mean(),baseline_mean_pct=p.outcome.mean(),
                            mean_session_uplift_pct=effects.mean(),ci=block_interval(effects,alpha=.05/80))
                    rows.append(dict(rsi_upper=upper,rsi_lower=100-upper,side=side,vwap_confirmation=vwap,
                        horizon_minutes=horizon,periods=periods,status='predeclared_holdout_descriptive',
                        limitation='Overlapping observations; session-block interval; no execution costs or causal claim'))
    return rows
