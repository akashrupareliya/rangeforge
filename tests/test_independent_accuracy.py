"""TA-Lib is a test-only oracle, never a runtime dependency."""
import numpy as np
import pandas as pd
import pytest
from rangeforge.metrics import daily,ema,rsi

talib=pytest.importorskip('talib',reason='Install rangeforge[benchmark] to run independent accuracy checks')


@pytest.mark.parametrize('kind',['random','flat','rising','falling','gaps','short'])
def test_talib_agreement(kind):
    rng=np.random.default_rng(123)
    close=100+np.cumsum(rng.normal(0,1,300))
    if kind=='flat':close[:]=100
    if kind=='rising':close=np.linspace(100,200,300)
    if kind=='falling':close=np.linspace(200,100,300)
    if kind=='gaps':close[100:]+=20;close[200:]-=30
    if kind=='short':close=close[:8]
    high=close+1;low=close-1
    frame=pd.DataFrame({'date':pd.bdate_range('2024-01-01',periods=len(close)).astype(str),'open':close,'high':high,'low':low,'close':close,'volume':100})
    actual=daily(frame)
    for result,oracle in [(actual.atr14,talib.ATR(high,low,close,14)),(ema(frame.close,5),talib.EMA(close,5)),(rsi(frame.close),talib.RSI(close,14))]:
        np.testing.assert_allclose(result,oracle,rtol=1e-12,atol=1e-10,equal_nan=True)


def test_daily_future_sentinel_does_not_change_features():
    close=pd.Series(np.linspace(90,120,80))
    d=pd.DataFrame({'date':pd.bdate_range('2025-01-01',periods=80).astype(str),'open':close,'high':close+1,'low':close-1,'close':close,'volume':100})
    expected=daily(d)
    changed=d.copy();changed.loc[51:,['open','high','low','close']]*=9
    actual=daily(changed)
    pd.testing.assert_frame_equal(expected.iloc[:51],actual.iloc[:51])
    # Daily predictive inputs at row 51 cannot depend on row 51 close/high/low.
    for column in ['prior_atr','prior_adr','ema5_prior','prior_high','prior_low']:
        assert actual.loc[51,column]==expected.loc[51,column]
