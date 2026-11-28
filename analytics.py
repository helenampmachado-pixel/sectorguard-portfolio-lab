"""Presentation and audit helpers. The investment engine in model.py is unchanged."""
from html import escape
import hashlib
import numpy as np
import pandas as pd
import model as m
import research

STRESS_PERIODS = {'GFC (Nov 2007 to Mar 2009)':('2007-11','2009-03'),
                  'COVID shock (Feb to Mar 2020)':('2020-02','2020-03'),
                  'Rate shock (2022)':('2022-01','2022-12'),
                  'Tech-led rally (2023 to 2025)':('2023-01','2025-12')}
LABELS = {m.STRATEGY:'GroupAX', m.PRIMARY_BENCHMARK:'Passive 60/40',
          m.SECONDARY_BENCHMARK:'Uncapped sectors'}
COLORS = {m.STRATEGY:'#176b84',m.PRIMARY_BENCHMARK:'#7b8797',m.SECONDARY_BENCHMARK:'#c18440'}
# Rounded observations from the saved, executed original Colab, 27 Nov 2026 20:46 UTC.
# These are audit targets ONLY; they are never used in calculations or as fallback inputs.
CHECKPOINT = {
 'Annualized average return': ([.0618,.0637,.0649],.00005,'percent'),
 'Annualized volatility': ([.0625,.0637,.0641],.00005,'percent'),
 'Sharpe ratio': ([.731,.749,.762],.0005,'number'),
 'Alpha (annualized, vs SPY)': ([.0092,.0099,.0110],.00005,'percent'),
 'Beta (vs SPY)': ([.371,.384,.384],.0005,'number'),
 'Information ratio (vs primary)': ([-.191,np.nan,.183],.0005,'number'),
 'Tracking error (annualized, vs primary)': ([.01,0,.0066],.00005,'percent'),
 'CAGR (net)': ([.0615,.0635,.0647],.00005,'percent'),
 'Maximum drawdown (monthly)': ([.1687,.1696,.1687],.00005,'percent'),
 'Final value (USD)': ([32523.22,33717.99,34505.27],.005,'usd'),
 'CAGR (zero explicit trading costs)': ([.0617,.0637,.0649],.00005,'percent'),
 'Annual cost drag (bps)': ([1.95,2.02,2.02],.005,'bps'),
 'Total trading costs (USD)': ([55.23,59.31,59.56],.005,'usd'),
 'Annual gross traded fraction (excl. entry)': ([.1327,.1392,.1388],.00005,'percent'),
 'Cap-binding rebalances': ([30,0,0],0,'integer'),
}

def fingerprint(prices, rf):
    # Explicit canonical representation of dates, column order and numerical inputs.
    payload = prices.to_csv(float_format='%.17g',date_format='%Y-%m-%d',lineterminator='\n')
    payload += rf.to_csv(float_format='%.17g',date_format='%Y-%m-%d',lineterminator='\n')
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()

def checkpoint_table(official):
    rows=[]
    names=list(LABELS)
    for metric,(values,tol,unit) in CHECKPOINT.items():
        for name,expected in zip(names,values):
            actual=float(official['metrics'].loc[name,metric])
            ok=bool(np.isclose(actual,expected,atol=tol+1e-10,rtol=0,equal_nan=True))
            def fmt(x):
                if np.isnan(x): return 'N/A'
                return {'percent':lambda:f'{x:.2%}','number':lambda:f'{x:.3f}',
                        'usd':lambda:f'${x:,.2f}','bps':lambda:f'{x:.2f} bps',
                        'integer':lambda:f'{x:.0f}'}[unit]()
            rows.append({'Metric':metric,'Portfolio':LABELS[name], 'Saved Colab':fmt(expected),
                         'Current API run':fmt(actual),'Check':'Match' if ok else 'Review'})
    return pd.DataFrame(rows)


def attribution(result, returns):
    """Adapt notebook §7.2 only to pass inputs/capital explicitly (same arithmetic)."""
    def contributions(bt):
        ledger=bt['ledger']
        beginning_weights=bt['weights'].shift(1).loc[returns.index]
        invested=ledger['Post-trade value'].shift(1).loc[returns.index]
        prior_nav=ledger['NAV'].shift(1).loc[returns.index]
        dollars=(beginning_weights*returns).mul(invested,axis=0)
        dollars['Trading fees']=-ledger.loc[returns.index,'Cost USD']
        dollars.loc[returns.index[0],'Trading fees']-=ledger['Cost USD'].iloc[0]
        contribution=dollars.div(prior_nav,axis=0)
        assert np.allclose(contribution.sum(axis=1),ledger.loc[returns.index,'Net return'])
        assert np.isclose(dollars.to_numpy().sum(),ledger['NAV'].iloc[-1]-ledger['NAV'].iloc[0])
        return contribution,dollars
    c,cd=contributions(result['backtests'][m.STRATEGY]); u,ud=contributions(result['backtests'][m.SECONDARY_BENCHMARK])
    table=pd.DataFrame({'Capped annualized contribution':12*c.mean(),
        'Uncapped annualized contribution':12*u.mean(),
        'Active annualized contribution':12*(c-u).mean(),
        'Active cumulative P&L (USD)':(cd-ud).sum()}).drop(index=m.EQUITY_BENCHMARK)
    table.loc['Total']=table.sum(axis=0)
    metric=result['metrics']; a=metric.loc[m.STRATEGY]; b=metric.loc[m.SECONDARY_BENCHMARK]
    assert np.isclose(table.loc['Total','Active annualized contribution'],a['Annualized average return']-b['Annualized average return'])
    assert np.isclose(table.loc['Total','Active cumulative P&L (USD)'],a['Final value (USD)']-b['Final value (USD)'])
    return table


def rebalance_detail(result,date):
    bt=result['backtests'][m.STRATEGY]; date=pd.Timestamp(date)
    if date not in bt['ledger'].index or not bool(bt['ledger'].loc[date,'Rebalance']):
        raise ValueError('Select an actual scheduled quarter-end rebalance.')
    before=bt['pre_weights'].loc[date]; after=bt['weights'].loc[date]
    eq_before=before[m.SECTORS]/before[m.SECTORS].sum()
    eq_after=after[m.SECTORS]/after[m.SECTORS].sum()
    table=pd.DataFrame({'Before (equity)':eq_before,'After (equity)':eq_after,
                        'Change (equity pp)':100*(eq_after-eq_before),
                        'Before (portfolio)':before[m.SECTORS], 'After (portfolio)':after[m.SECTORS]})
    trades=bt['trades'].loc[bt['trades']['Date'].eq(date)].set_index('ETF')
    table['Trade USD']=trades['Trade USD'].reindex(table.index,fill_value=0.)
    table['Cost USD']=trades['Cost USD'].reindex(table.index,fill_value=0.)
    assert np.isclose(eq_before.sum(),1) and np.isclose(eq_after.sum(),1)
    assert np.isclose(after[m.BOND],m.BOND_WEIGHT)
    assert np.isclose(trades['Cost USD'].sum(),bt['ledger'].loc[date,'Cost USD'])
    return table,trades.reset_index(),before,after


def episode_detail(result,episode):
    start,end=STRESS_PERIODS[episode]; nav=result['nav']
    mask=(nav.index.to_period('M')>=pd.Period(start,'M')-1)&(nav.index.to_period('M')<=pd.Period(end,'M'))
    path=nav.loc[mask]; path=path/path.iloc[0]
    table=pd.DataFrame({n:m.episode_statistics(nav[n],start,end) for n in nav},index=['Total return','Local maximum drawdown','Recovery months from trough']).T
    table['Active return vs passive']=table['Total return']-table.loc[m.PRIMARY_BENCHMARK,'Total return']
    table['Active return vs uncapped']=table['Total return']-table.loc[m.SECONDARY_BENCHMARK,'Total return']
    assert np.allclose(path.iloc[-1]-1,table['Total return'])
    return path,table


def scenario_summary(result, cap, fee):
    q=result['metrics'].loc[m.STRATEGY]
    return {'Technology cap (%)':cap,'Cost (bps)':fee,'Net CAGR':q['CAGR (net)'],
            'Annualized volatility':q['Annualized volatility'],'Sharpe ratio':q['Sharpe ratio'],
            'Maximum drawdown':q['Maximum drawdown (monthly)'],
            '2022 return':result['annual'].loc[2022,m.STRATEGY],
            'Worst annualized five-year return':result['five_table'].loc[m.STRATEGY,'Worst annualized five-year return'],
            'Annual cost drag (bps)':q['Annual cost drag (bps)'],'Final value (USD)':q['Final value (USD)'],
            'Total trading fees (USD)':q['Total trading costs (USD)'],'Cap-binding rebalances':q['Cap-binding rebalances']}


def comparison(official, selected):
    fields=['CAGR (net)','Annualized average return','Annualized volatility','Sharpe ratio','Alpha (annualized, vs SPY)',
            'Beta (vs SPY)','Information ratio (vs primary)','Tracking error (annualized, vs primary)',
            'Maximum drawdown (monthly)','Annual cost drag (bps)','Final value (USD)']
    base=official['metrics'].loc[m.STRATEGY,fields]
    custom=selected['metrics'].loc[m.STRATEGY,fields]
    return pd.DataFrame({'Official rule':base,'Selected scenario':custom,'Difference':custom-base})


def five_year_entry(result,entry):
    # Continuing portfolio; do not reinitialize or charge a new entry fee.
    entry=pd.Timestamp(entry); nav=result['nav']; end=(entry.to_period('M')+60).to_timestamp(how='end').normalize()
    if entry not in nav.index or end not in nav.index: raise ValueError('Choose an entry with a full 60-month history.')
    path=nav.loc[entry:end]/nav.loc[entry]
    assert len(path)==61 and np.allclose(path.iloc[-1]-1,result['five'].loc[end])
    return path,end


def investment_report(result, original, returns, cap, fee, capital, data_id, retrieved_at):
    """Self-contained, printable HTML report of the current scenario (no personal data)."""
    q=result['metrics'].loc[m.STRATEGY]; b=result['metrics'].loc[m.PRIMARY_BENCHMARK]
    metrics=result['metrics'].copy().rename(index=LABELS)
    percent=[c for c in metrics if c.startswith(('Annualized','Alpha','Tracking error','CAGR','Maximum drawdown','Annual gross')) and c!='Annual cost drag (bps)']
    formats={c:'{:.2%}' for c in percent}; formats.update({'Sharpe ratio':'{:.3f}','Beta (vs SPY)':'{:.3f}','Information ratio (vs primary)':'{:.3f}','Final value (USD)':'${:,.2f}','Total trading costs (USD)':'${:,.2f}','Annual cost drag (bps)':'{:.2f}','Cap-binding rebalances':'{:.0f}'})
    metrics_display = metrics.T.copy().astype(object)
    for metric in metrics_display.index:
        fmt = formats.get(metric, '{:.3f}')
        metrics_display.loc[metric] = [fmt.format(v) if pd.notna(v) else 'N/A'
                                       for v in metrics[metric]]
    comp=comparison(original,result); comp_display=comp.copy().astype(object)
    for metric in comp.index:
        if metric in percent: fmt=lambda x:f'{x:.2%}'
        elif 'USD' in metric: fmt=lambda x:f'${x:,.2f}'
        else: fmt=lambda x:f'{x:.3f}'
        comp_display.loc[metric]=[fmt(x) if pd.notna(x) else 'N/A' for x in comp.loc[metric]]
    attrib=attribution(result,returns)
    f=result['five_table'].rename(index=LABELS)
    s=pd.concat({e:episode_detail(result,e)[1].rename(index=LABELS) for e in STRESS_PERIODS})
    def html_table(df,fmt):
        d=df.copy().astype(object)
        for col in d.columns:
            f=fmt.get(col,'{:.3f}')
            d[col]=[f.format(v) if pd.notna(v) else 'N/A' for v in df[col]]
        return d.to_html(escape=True,border=0)
    # Compact offline SVG of the three actual NAV series, based on the simulated data.
    nav=result['nav']; upper=float(nav.max().max())*1.04; lower=min(.9,float(nav.min().min())*.97)
    def xy(i,value): return f'{50+700*i/(len(nav)-1):.2f},{255-205*(value-lower)/(upper-lower):.2f}'
    paths=''.join(f'<polyline points="{" ".join(xy(i,v) for i,v in enumerate(nav[n]))}" fill="none" stroke="{COLORS[n]}" stroke-width="2.4"/>' for n in nav)
    ticks=''.join(f'<line x1="50" x2="750" y1="{255-205*(v-lower)/(upper-lower):.2f}" y2="{255-205*(v-lower)/(upper-lower):.2f}" stroke="#dae3e8"/><text x="44" y="{259-205*(v-lower)/(upper-lower):.2f}" text-anchor="end" font-size="12">{v:.1f}</text>' for v in np.linspace(lower,upper,5))
    legend=' · '.join(f'<span style="color:{COLORS[n]}">{escape(LABELS[n])}</span>' for n in nav)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>GroupAX | Scenario report</title><style>
    @page{{size:A4;margin:14mm}}body{{font:14px system-ui,Arial,sans-serif;max-width:1050px;margin:28px auto;padding:0 18px;color:#163044}}h1{{font-size:32px;letter-spacing:-1px}}h2{{font-size:20px;margin-top:32px;border-bottom:1px solid #cddbdc;padding-bottom:8px}}p{{line-height:1.55}}.tag{{color:#087f72;font-weight:700;letter-spacing:.08em}}table{{border-collapse:collapse;width:100%;font-size:12px;display:table}}th,td{{padding:8px 9px;text-align:right;border-bottom:1px solid #dce5e6}}th{{background:#eff5f4;color:#163044}}th:first-child,td:first-child{{text-align:left}}.scroll{{overflow-x:auto}}.note{{background:#eff5f4;padding:14px;border-left:3px solid #087f72}}svg{{width:100%;height:auto}}small{{overflow-wrap:anywhere}}@media print{{body{{font-size:12px;line-height:1.4;margin:0;padding:0;max-width:none}}table{{font-size:10px}}th,td{{padding:4px}}h2{{font-size:18px;margin-top:24px;break-after:avoid}}tr{{break-inside:avoid}}.metrics-block{{break-inside:avoid}}}}</style></head><body>
    <p class="tag">GROUPAX / HISTORICAL SCENARIO REPORT</p><h1>Portfolio Lab</h1><p>Full historical sample: 31 Jan 2007 to 31 Oct 2026 · USD</p>
    <div class="note"><strong>Selected scenario:</strong> 60% IEI / 40% nine sector ETFs; XLK cap {cap}%, other caps 25%, quarterly rebalance, {fee} bps per dollar bought or sold, initial capital ${capital:,.0f}. Official cap 20%, fee 10 bps, original initial capital $10,000. Scenario comparisons normalize to the same entered capital.</div>
    <h2>Investment outcome</h2><p>Ending wealth <strong>${q['Final value (USD)']:,.2f}</strong>; net CAGR {q['CAGR (net)']:.2%}; annual volatility {q['Annualized volatility']:.2%}; Sharpe {q['Sharpe ratio']:.3f}; maximum month-end drawdown {q['Maximum drawdown (monthly)']:.2%}. Passive 60/40 net CAGR {b['CAGR (net)']:.2%}. The results are historical, not a forecast.</p>
    <svg viewBox="0 0 800 290" role="img" aria-label="Normalized historical wealth of the three portfolios">{ticks}{paths}<text x="50" y="280" font-size="12">Jan 2007</text><text x="750" y="280" text-anchor="end" font-size="12">Oct 2026</text></svg><p>{legend}</p>
    <section class="metrics-block"><h2>Performance metrics</h2>{metrics_display.to_html(escape=True,border=0)}</section><p>Annualized arithmetic mean; sample standard deviations; alpha and beta vs SPY excess returns; IR vs passive 60/40. IR against itself is undefined. Month-end drawdowns only.</p>
    <h2>What the historical results show</h2>{research.summary_html(result)}
    <h2>Official rule vs selected scenario</h2>{comp_display.to_html(escape=True,border=0)}<p>Differences use decimal return units formatted as percentages, not percentage changes. Both scenarios use the same selected capital.</p>
    <h2>Five-year outcomes</h2>{html_table(f,{c:'{:.2%}' for c in f})}<p>Overlapping windows follow the continuing portfolio; no new entry fee is charged for later windows. Historical frequencies are not probabilities of future outcomes.</p>
    <h2>Net return attribution vs uncapped</h2>{html_table(attrib,{c:'{:.3%}' for c in attrib.columns[:3]}|{'Active cumulative P&L (USD)':'${:,.2f}'})}<p>Annualized contributions are additive arithmetic return contributions; dollar P&amp;L is path-dependent, not individual CAGR.</p>
    <h2>Historical stress and recovery</h2>{html_table(s,{c:'{:.2%}' for c in s if 'months' not in c}|{'Recovery months from trough':'{:.0f}'})}<p>Local month-end drawdown; recovery from trough to preceding local peak may occur after the episode. N/A means not recovered by sample end.</p>
    <h2>Methodology and sources</h2><p>Monthly adjusted ETF prices from <a href="https://finance.yahoo.com/">Yahoo Finance</a> provide simple returns from February 2007 to October 2026. The <a href="https://fred.stlouisfed.org/series/DGS3MO">FRED DGS3MO</a> risk-free proxy uses the previous month's annual yield divided by 100 and 12. Portfolio returns compound the holdings actually held before each month, with quarterly rebalancing and funded costs on purchases and sales. Both benchmarks use the same sample, trading calendar and selected transaction-cost assumption.</p><p>{escape(research.SOURCE_VERIFICATION)} <a href="{escape(research.SEC_URL, quote=True)}">{escape(research.SEC_LABEL)}</a>.</p>
    <h2>Biases and limitations</h2>{research.limitations_html()}
    <p>Historical research; not investment advice.</p><small>Data retrieved (UTC): {escape(str(retrieved_at))}</small></body></html>'''


