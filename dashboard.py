"""GroupAX presentation analytics. All calculations use the existing backtest outputs.
No changes to holdings, rebalance rules, asset universe or benchmark definitions.
"""
from html import escape
import calendar
import numpy as np
import pandas as pd
import model as m
import research

PERIODS = ['1M', 'YTD', '1Y', '3Y', '5Y', 'Inception']


def period_path(result, horizon='Inception', end=None):
    nav = result['nav']
    end = nav.index[-1] if end is None else pd.Timestamp(end)
    if end not in nav.index[1:]:
        raise ValueError('Choose a month with an observed return.')
    if horizon == 'Inception': start = nav.index[0]
    elif horizon == 'YTD': start = pd.Timestamp(end.year - 1, 12, 31)
    elif horizon in PERIODS:
        months = {'1M':1,'1Y':12,'3Y':36,'5Y':60}[horizon]
        start = (end.to_period('M')-months).to_timestamp(how='end').normalize()
    else: raise ValueError('Unknown period')
    start = max(start,nav.index[0])
    path = nav.loc[start:end].div(nav.loc[start])
    assert np.allclose((1+result['returns'].loc[path.index[1:]]).prod(),path.iloc[-1])
    return path


def allocation(result, date):
    bt = result['backtests'][m.STRATEGY]; date = pd.Timestamp(date)
    weights = bt['weights'].loc[date]
    actual = pd.Series({'Fixed income':weights[m.BOND], 'Equity':weights[m.SECTORS].sum()})
    target = pd.Series({'Fixed income':m.BOND_WEIGHT, 'Equity':m.EQUITY_WEIGHT})
    tab = pd.DataFrame({'Actual':actual,'Target':target,'Deviation (pp)':(actual-target)*100})
    assert np.isclose(actual.sum(),1)
    return tab,weights


def history(result, portfolio, kind='Monthly return (%)', benchmark=m.PRIMARY_BENCHMARK):
    p = result['returns']; nav = result['nav']; ledger=result['backtests'][portfolio]['ledger']
    if kind == 'Monthly return (%)': s = 100*p[portfolio]; annual = 100*result['annual'][portfolio]
    elif kind == 'Monthly P&L (USD)':
        s = ledger['NAV'].diff().dropna(); annual=s.groupby(s.index.year).sum()
        assert np.isclose(s.sum(),ledger['NAV'].iloc[-1]-ledger['NAV'].iloc[0])
    elif kind == 'Excess return (pp)':
        s=100*(p[portfolio]-p[benchmark]); annual=100*(result['annual'][portfolio]-result['annual'][benchmark])
    elif kind == 'Annual return (%)':
        s=100*p[portfolio]; annual=100*result['annual'][portfolio]
        return annual.rename('Annual').sort_index(ascending=False).to_frame()
    else: raise ValueError('Unknown display')
    grid=s.groupby([s.index.year,s.index.month]).first().unstack().reindex(columns=range(1,13))
    grid.columns=[calendar.month_abbr[i] for i in grid.columns]
    grid['Annual']=annual
    return grid.sort_index(ascending=False)


def risk_estimates(series, confidence=.95):
    """Historical loss quantile and mean of losses at or beyond that quantile.
    Signed loss convention: positive is a loss. Negative values can occur in all-gain samples.
    """
    if confidence not in (.95,.99): raise ValueError('Use 95% or 99%.')
    loss=-np.asarray(series,dtype=float)
    if not len(loss) or not np.isfinite(loss).all(): raise ValueError('Incomplete returns')
    var=float(np.quantile(loss,confidence)); tail=loss[loss>=var]
    es=float(tail.mean())
    assert es>=var-1e-12
    return var,es,len(tail)


def risk_history(result, confidence=.95, window=60):
    p=result['returns']
    if window not in (60,120): raise ValueError('Unsupported estimation window')
    var=-p.rolling(window,min_periods=window).quantile(1-confidence)
    es=p.rolling(window,min_periods=window).apply(lambda x:risk_estimates(x,confidence)[1],raw=True)
    assert (es.dropna()>=var.dropna()-1e-12).all().all()
    return var.dropna(),es.dropna()


def position_contributions(result, returns, path, portfolio=m.STRATEGY):
    """Period P&L by ETF, exact fees including opening fee only at inception."""
    bt=result['backtests'][portfolio]; ledger=bt['ledger']; dates=path.index[1:]
    bw=bt['weights'].shift(1).loc[dates]
    dollars=(bw*returns.loc[dates,bw.columns]).mul(ledger['Post-trade value'].shift(1).loc[dates],axis=0)
    dollars['Trading fees']=-ledger.loc[dates,'Cost USD']
    if path.index[0]==ledger.index[0]: dollars.iloc[0,dollars.columns.get_loc('Trading fees')]-=ledger['Cost USD'].iloc[0]
    opening=ledger.loc[path.index[0],'NAV']; pnl=dollars.sum()
    assert np.isclose(pnl.sum(),ledger.loc[path.index[-1],'NAV']-opening)
    return pd.DataFrame({'P&L (USD)':pnl,'Contribution (bps of opening NAV)':pnl/opening*10000})


def brinson(result, returns, path, benchmark=m.PRIMARY_BENCHMARK):
    """Two-sleeve monthly Brinson-Fachler decomposition with an exact net-cost residual.
    Link monthly active effects using prior portfolio growth and subsequent benchmark growth.
    The linked sum equals the difference of compounded NET returns over the chosen period.
    """
    if benchmark not in (m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK): raise ValueError('Invalid benchmark')
    dates=path.index[1:]; net=result['returns'].loc[dates]
    def segment(name):
        w=result['backtests'][name]['weights'].shift(1).loc[dates]
        assets=[x for x in w.columns if x!=m.BOND]
        weights=pd.DataFrame({'Fixed income':w[m.BOND],'Equity':w[assets].sum(axis=1)})
        rr=pd.DataFrame({'Fixed income':returns.loc[dates,m.BOND], 'Equity':(w[assets]*returns.loc[dates,assets]).sum(axis=1)/weights['Equity']})
        return weights,rr,(weights*rr).sum(axis=1)
    wp,rp,gp=segment(m.STRATEGY); wb,rb,gb=segment(benchmark)
    allocation=(wp-wb)*rb.sub(gb,axis=0); selection=wb*(rp-rb); interaction=(wp-wb)*(rp-rb)
    fee=(net[m.STRATEGY]-gp)-(net[benchmark]-gb)
    assert np.allclose((allocation+selection+interaction).sum(axis=1)+fee,net[m.STRATEGY]-net[benchmark])
    # Telescoping product-difference identity, exact over any contiguous period.
    p_growth=(1+net[m.STRATEGY]).cumprod().shift(1,fill_value=1.)
    b_future=(1+net[benchmark]).iloc[::-1].cumprod().shift(1,fill_value=1.).iloc[::-1]
    link=p_growth*b_future
    tab=pd.DataFrame({'Avg portfolio weight':wp.mean(),'Avg benchmark weight':wb.mean(),
        'Allocation':allocation.mul(link,axis=0).sum(),'Selection':selection.mul(link,axis=0).sum(),
        'Interaction':interaction.mul(link,axis=0).sum()})
    tab['Fees and funding']=0.
    tab.loc['Trading cost / funding']=[np.nan,np.nan,0.,0.,0.,float((fee*link).sum())]
    tab['Total effect']=tab[['Allocation','Selection','Interaction','Fees and funding']].sum(axis=1)
    tab.loc['Total']=tab.sum(axis=0); tab.loc['Total',['Avg portfolio weight','Avg benchmark weight']]=1.
    assert np.isclose(tab.loc['Total','Total effect'],path[m.STRATEGY].iloc[-1]-path[benchmark].iloc[-1],atol=1e-10)
    return tab


def trade_calculator(result,date,notional,cost_bps):
    """Scale actual historical pre-trade weights; use the original fee solver and target."""
    bt=result['backtests'][m.STRATEGY]; date=pd.Timestamp(date)
    if not bool(bt['ledger'].loc[date,'Rebalance']) or not np.isfinite(notional) or notional<=0: raise ValueError('Choose a rebalance and positive capital')
    before=bt['pre_weights'].loc[date]; target=bt['weights'].loc[date]
    holdings,trades,fees=m.execute_trade(before*notional,target,cost_bps/10000)
    assert np.isclose(holdings.sum()+fees.sum(),notional)
    assert np.isclose(trades.sum(),-fees.sum())
    out=pd.DataFrame({'Before weight':before,'Target weight':target,'Before (USD)':before*notional,'Trade (USD)':trades,'Cost (USD)':fees,'After (USD)':holdings})
    return out


def factsheet(official, data_id, retrieved_at):
    q=official['metrics'].loc[m.STRATEGY]; nav=official['nav']; weights=official['backtests'][m.STRATEGY]['weights'].iloc[-1]
    metrics=[('Portfolio value',f'${q["Final value (USD)"]:,.2f}'),('Total return',f'{nav[m.STRATEGY].iloc[-1]-1:.2%}'),('Annualized mean return',f'{q["Annualized average return"]:.2%}'),('Net CAGR',f'{q["CAGR (net)"]:.2%}'),('Annualized volatility',f'{q["Annualized volatility"]:.2%}'),('Sharpe ratio',f'{q["Sharpe ratio"]:.3f}'),('Alpha vs SPY',f'{q["Alpha (annualized, vs SPY)"]:.2%}'),('Beta vs SPY',f'{q["Beta (vs SPY)"]:.3f}'),('Information ratio',f'{q["Information ratio (vs primary)"]:.3f}'),('Maximum drawdown',f'{q["Maximum drawdown (monthly)"]:.2%}')]
    cards=''.join(f'<div class="card"><small>{escape(k)}</small><strong>{escape(v)}</strong></div>' for k,v in metrics)
    rows=''.join(f'<tr><td>{escape(k)}</td><td>{v:.2%}</td></tr>' for k,v in weights.items())
    curves=''; colors=['#176b84','#7b8797','#c18440']; lo=min(1.,nav.min().min())*.95; hi=nav.max().max()*1.03
    for col,color in zip(nav,colors):
        pts=' '.join(f'{30+i*710/(len(nav)-1):.1f},{180-160*(v-lo)/(hi-lo):.1f}' for i,v in enumerate(nav[col])); curves+=f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>'
    interpretation = research.historical_summary(official)[-1][1]
    benchmark_rows = ''.join(
        f'<tr><td>{escape(label)}</td><td>{official["metrics"].loc[name,"CAGR (net)"]:.2%}</td>'
        f'<td>{official["metrics"].loc[name,"Sharpe ratio"]:.3f}</td></tr>'
        for name, label in [(m.STRATEGY, 'GroupAX'), (m.PRIMARY_BENCHMARK, 'Passive 60/40'),
                            (m.SECONDARY_BENCHMARK, 'Uncapped sectors')])
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GroupAX Factsheet</title><style>
    @page{{size:A4;margin:12mm}}body{{font:13px Arial,sans-serif;color:#173345;max-width:850px;margin:24px auto;padding:15px}}h1{{font-size:32px;margin:0;color:#176b84}}h2{{font-size:16px;margin:16px 0 7px}}.grid{{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}}.card{{padding:9px;border:1px solid #dbe4e8;border-radius:4px}}small{{display:block;color:#536777}}.card strong{{display:block;font-size:17px;margin-top:5px}}table{{width:100%;border-collapse:collapse}}th,td{{padding:4px;border-bottom:1px solid #e5ebee;text-align:right}}th:first-child,td:first-child{{text-align:left}}th{{font-size:11px;color:#536777}}svg{{width:100%;height:auto}}p{{line-height:1.4;margin:7px 0}}.details{{display:grid;grid-template-columns:1fr 2fr;gap:24px}}.legend{{font-size:11px;color:#536777}}.source{{font-size:11px;color:#455969;line-height:1.45}}a{{color:#176b84}}@media(max-width:600px){{.grid{{grid-template-columns:repeat(2,1fr)}}.details{{grid-template-columns:1fr;gap:0}}}}@media print{{body{{font-size:12px;margin:0;padding:0}}h1{{font-size:28px}}h2{{font-size:15px}}.card{{break-inside:avoid;padding:7px}}.card strong{{font-size:15px}}h2{{break-after:avoid}}tr{{break-inside:avoid}}.source{{font-size:10.5px}}}}</style></head><body>
    <h1>GroupAX</h1><p>Official investment factsheet | Full historical sample: 31 Jan 2007 to 31 Oct 2026 | USD</p>
    <p><b>Mandate:</b> $10,000 initial investment, five-year horizon, 60% IEI / 40% nine sector ETFs, 20% XLK cap and 25% other sector caps at quarterly rebalancing; 10 bps per dollar bought or sold, including entry. Long-only, no leverage.</p>
    <div class="grid">{cards}</div>
    <h2>Growth of one dollar</h2><svg viewBox="0 0 770 200" role="img" aria-label="Three normalized wealth curves">{curves}<text x="30" y="195" font-size="11">Jan 2007</text><text x="740" y="195" font-size="11" text-anchor="end">Oct 2026</text></svg><p class="legend">Blue: GroupAX | Gray: passive 60/40 | Amber: uncapped sectors. All three series start at 1 before entry costs.</p>
    <div class="details"><section><h2>Final observed allocation</h2><table>{rows}</table></section><section><h2>Historical comparison</h2><table><thead><tr><th>Portfolio</th><th>Net CAGR</th><th>Sharpe</th></tr></thead><tbody>{benchmark_rows}</tbody></table><p>{escape(interpretation)}</p><p class="source">Annualized mean is arithmetic; CAGR is compounded. Sharpe uses net excess returns. Alpha and beta use SPY excess returns; beta is not annualized. Information ratio uses matched passive 60/40. Maximum drawdown uses month-end observations.</p></section></div>
    <h2>Biases and limitations</h2><p>{escape(research.COMPACT_LIMITATIONS)}</p>
    <h2>Data and source verification</h2><p class="source">Yahoo Finance adjusted monthly prices; prior-month FRED DGS3MO yield divided by 100 and 12. {escape(research.SOURCE_VERIFICATION)} <a href="{escape(research.SEC_URL, quote=True)}">{escape(research.SEC_LABEL)}</a>.</p>
    <p class="source">Historical research, not investment advice. Data retrieved UTC: {escape(str(retrieved_at))}</p></body></html>'''


