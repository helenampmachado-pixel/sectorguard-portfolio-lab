"""Offline validation of supplementary app analytics; no real-data claims."""
import numpy as np
import pandas as pd
import analytics as a
import model as m
from test_model import synthetic_inputs


def main():
    prices, returns, rf = m.prepare_data(*synthetic_inputs())
    base = m.run_scenario(returns,rf)
    for cap,fee,capital in [(20,10,10000),(15,20,25000),(30,0,1000)]:
        x = m.run_scenario(returns,rf,cap,fee,capital)
        same_capital_official = m.run_scenario(returns,rf,20,10,capital)
        assert len(a.checkpoint_table(base)) == 45
        assert a.checkpoint_table(base)['Check'].eq('Review').any() # not the historical dataset
        attrib = a.attribution(x,returns)
        assert np.isclose(attrib.loc['Total','Active cumulative P&L (USD)'], x['metrics'].loc[m.STRATEGY,'Final value (USD)']-x['metrics'].loc[m.SECONDARY_BENCHMARK,'Final value (USD)'])
        dates = x['backtests'][m.STRATEGY]['ledger'].query('Rebalance').index
        assert len(dates)==79
        for day in dates:
            tab, trades, before, after = a.rebalance_detail(x,day)
            assert np.isclose(tab['After (equity)'].sum(),1)
            assert tab.loc['XLK','After (equity)'] <= cap/100 + 1e-10
        for episode in a.STRESS_PERIODS: a.episode_detail(x,episode)
        for entry in x['nav'].index[:-60]: a.five_year_entry(x,entry)
        assert len(x['nav'].index[:-60])==178
        assert len(a.comparison(same_capital_official,x))==11
        assert a.scenario_summary(x,cap,fee)['Technology cap (%)']==cap
        text = a.investment_report(x,same_capital_official,returns,cap,fee,capital,a.fingerprint(prices,rf),'synthetic test')
        assert '<svg' in text and 'N/A' in text and f'${capital:,.0f}' in text and 'Official cap 20%' in text
    assert a.fingerprint(prices,rf)==a.fingerprint(prices.copy(),rf.copy())
    p2=prices.copy(); p2.iloc[-1,0]+=1
    assert a.fingerprint(p2,rf)!=a.fingerprint(prices,rf)
    print('PASS: 3 scenarios, all rebalances and five-year entries, stress, attribution, audit fingerprint and report.')

if __name__=='__main__': main()
