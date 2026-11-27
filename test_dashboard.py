"""Deterministic tests for app-only supplementary analytics. No live data used."""
import numpy as np
import pandas as pd
import model as m
import dashboard as d
from test_model import synthetic_inputs


def main():
    _,returns,rf=m.prepare_data(*synthetic_inputs())
    for cap,fee,capital in [(20,10,10000),(15,20,25000),(30,0,1000)]:
        r=m.run_scenario(returns,rf,cap,fee,capital)
        for date in r['nav'].index:
            allocation,w=d.allocation(r,date)
            assert np.isclose(allocation['Actual'].sum(),1)
        for end in [r['nav'].index[1],r['nav'].index[12],r['nav'].index[60],r['nav'].index[-1]]:
            for horizon in d.PERIODS:
                path=d.period_path(r,horizon,end)
                p=d.position_contributions(r,returns,path)
                assert np.isclose(p['Contribution (bps of opening NAV)'].sum(),(path[m.STRATEGY].iloc[-1]-1)*10000)
                for benchmark in [m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK]:
                    b=d.brinson(r,returns,path,benchmark)
                    assert np.isclose(b.loc['Total','Total effect'],path[m.STRATEGY].iloc[-1]-path[benchmark].iloc[-1])
        for n in r['nav']:
            for kind in ['Monthly return (%)','Monthly P&L (USD)','Annual return (%)','Excess return (pp)']:
                tab=d.history(r,n,kind)
                if kind!='Annual return (%)': assert tab.iloc[:,:12].count().sum()==237
                if kind=='Monthly P&L (USD)': assert np.isclose(tab['Annual'].sum(),r['metrics'].loc[n,'Final value (USD)']-capital)
                if kind=='Monthly return (%)': assert np.isclose((1+tab['Annual']/100).prod(),r['nav'][n].iloc[-1])
            for conf in [.95,.99]:
                var,es,n_tail=d.risk_estimates(r['returns'][n],conf)
                assert es>=var and n_tail>0
        for conf in [.95,.99]:
            for window in [60,120]:
                v,e=d.risk_history(r,conf,window)
                assert len(v)==238-window and len(e)==len(v)
                for n in v:
                    var,es,_=d.risk_estimates(r['returns'][n].iloc[-window:],conf)
                    assert np.isclose(v[n].iloc[-1],var) and np.isclose(e[n].iloc[-1],es)
        bt=r['backtests'][m.STRATEGY]; ledger=bt['ledger']
        for date in ledger.index[ledger['Rebalance']]:
            notional=ledger.loc[date,'Post-trade value']+ledger.loc[date,'Cost USD']
            calc=d.trade_calculator(r,date,notional,fee)
            observed=bt['trades'].loc[bt['trades']['Date'].eq(date)].set_index('ETF')['Trade USD'].reindex(calc.index,fill_value=0.)
            assert np.allclose(calc['Trade (USD)'],observed,atol=1e-7)
            assert np.isclose(calc['Cost (USD)'].sum(),ledger.loc[date,'Cost USD'])
            assert np.isclose(calc.loc[m.BOND,'Target weight'],.6)
        html=d.factsheet(m.run_scenario(returns,rf),'test','test')
        assert 'GroupAX' in html and '$10,000' in html and '20% XLK cap' in html and '<svg' in html
    print('PASS: three scenarios; 714 allocation checks; 72 period/position checks and 144 Brinson reconciliations; 36 history grids; VaR/ES full and rolling; all 237 historical trade calculations; official factsheet.')

if __name__=='__main__':main()
