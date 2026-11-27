"""Offline deterministic checks; synthetic observations are NOT historical evidence.
Run with python test_model.py. The app never displays these synthetic data.
"""
import numpy as np
import pandas as pd
import model as m

def synthetic_inputs():
    idx=pd.date_range('2007-01-31','2026-10-31',freq=pd.offsets.MonthEnd())
    rng=np.random.default_rng(2270)
    ret=rng.normal(.006,.035,(237,len(m.TICKERS)))
    ret[:,0]=rng.normal(.002,.01,237)
    ret[:,m.TICKERS.index('XLK')]+=.012
    prices=pd.DataFrame(np.vstack([np.ones(len(m.TICKERS)),np.cumprod(1+ret,axis=0)]),index=idx,columns=m.TICKERS)
    rf=pd.DataFrame({'DGS3MO':np.linspace(.1,5,len(idx))},index=idx)
    return prices,rf

def main():
    prices,rf=synthetic_inputs()
    p,returns,risk_free=m.prepare_data(prices,rf)
    assert len(p)==238 and len(returns)==237
    assert np.isclose(risk_free.iloc[0],rf.iloc[0,0]/1200)
    try: m.prepare_data(prices.drop(index=prices.index[8]),rf)
    except ValueError: pass
    else: raise AssertionError('Missing month must be rejected.')
    try: m.prepare_data(prices.drop(columns=['XLK']),rf)
    except ValueError: pass
    else: raise AssertionError('Missing ETF must be rejected.')
    base=m.run_scenario(returns,risk_free,20,10,10000)
    tight=m.run_scenario(returns,risk_free,15,10,10000)
    free=m.run_scenario(returns,risk_free,20,0,10000)
    higher=m.run_scenario(returns,risk_free,20,20,10000)
    mixed=m.run_scenario(returns,risk_free,30,20,25000)
    for n in base['nav']:
        assert np.allclose(base['nav'][n],m.run_backtest(returns,*m.portfolio_specs(.20)[n])['ledger']['Cumulative performance'])
        assert (free['nav'][n]>=base['nav'][n]-1e-10).all()
        assert (base['nav'][n]>=higher['nav'][n]-1e-10).all()
        assert np.allclose(base['backtests'][n]['weights'],higher['backtests'][n]['weights'])
    for n in [m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK]:
        assert np.allclose(base['nav'][n],tight['nav'][n])
    assert np.isclose(tight['backtests'][m.STRATEGY]['weights'].iloc[0]['XLK'],.15*.4)
    assert np.isclose(base['metrics'].loc[m.PRIMARY_BENCHMARK,'Tracking error (annualized, vs primary)'],0)
    assert np.isnan(base['metrics'].loc[m.PRIMARY_BENCHMARK,'Information ratio (vs primary)'])
    assert np.isclose(mixed['backtests'][m.STRATEGY]['ledger']['NAV'].iloc[0],25000)
    assert len(base['five'])==178 and len(base['stress'])==4
    print('PASS: data integrity, base-case engine, tighter cap, fee monotonicity, matching benchmarks, combined scenario, normalized NAV, five-year windows and risk metrics.')
if __name__=='__main__': main()
