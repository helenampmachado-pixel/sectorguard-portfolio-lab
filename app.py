"""SectorGuard: interactive extension of the group's validated Colab model."""
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import model as m
import analytics as a

st.set_page_config(page_title='SectorGuard | Portfolio Lab', page_icon='📊', layout='wide')
NAMES, COLORS = a.LABELS, a.COLORS
PAGES = ['Overview','Strategy Lab','Performance','Risk & Diversification','Investor Journey','Transparency']

@st.cache_data(ttl=86400, show_spinner=False)
def get_data():
    p, r, rf = m.load_market_data()
    return p, r, rf, datetime.now(timezone.utc).isoformat(timespec='seconds'), a.fingerprint(p, rf)

@st.cache_data(show_spinner=False, max_entries=32)
def calculate(returns, rf, cap, fees, capital):
    return m.run_scenario(returns, rf, cap, fees, capital)


def layout(fig, y_title='', height=390, percent=False, horizontal_legend=True):
    fig.update_layout(height=height, margin=dict(l=12,r=12,t=22,b=45), template='plotly_white',
        font=dict(family='Arial, sans-serif',color='#163044',size=12), hovermode='closest',
        legend=dict(orientation='h',y=-.19) if horizontal_legend else dict(orientation='v'),
        yaxis_title=y_title, xaxis_title=None)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor='#e5ebed',zerolinecolor='#cdd7dc')
    if percent: fig.update_yaxes(tickformat='.0%')
    return fig


def line_chart(df, y_title, percent=False, height=390):
    fig=go.Figure()
    scenario_colors={'15% cap':'#446C99','20% cap':'#087F72','25% cap':'#A66A38','30% cap':'#775FA5',
                     '0 bps':'#446C99','10 bps':'#087F72','20 bps':'#A66A38',
                     'Official 20% / 10 bps':'#446C99','Selected scenario':'#087F72'}
    for n in df:
        color=COLORS.get(n, scenario_colors.get(n,'#087F72'))
        fig.add_trace(go.Scatter(x=df.index,y=df[n],mode='lines',name=NAMES.get(n,n),
            line=dict(color=color,width=2.7 if n==m.STRATEGY or 'Selected' in str(n) else 1.8,
                      dash='dash' if 'Official' in str(n) else 'solid'),
            hovertemplate='%{x|%b %Y}<br>%{y:'+('.2%' if percent else ',.3f')+'}<extra>%{fullData.name}</extra>'))
    layout(fig,y_title,height,percent); fig.update_layout(hovermode='x unified')
    return fig


def show_chart(fig, key):
    st.plotly_chart(fig, use_container_width=True, config={'displaylogo':False,'responsive':True},key=key)


def table(df, formats=None, hide_index=False):
    return st.dataframe(df.rename(index=NAMES,columns=NAMES).style.format(formats or {},na_rep='N/A'),
                        use_container_width=True,hide_index=hide_index)


def download(df, label, filename, key):
    st.download_button(label,df.to_csv().encode('utf-8'),filename,'text/csv',key=key)


def metric_formats(columns):
    d={}
    for c in columns:
        if 'USD' in c: d[c]='${:,.2f}'
        elif 'bps' in c: d[c]='{:.2f}'
        elif 'rebalances' in c or 'Recovery months' in c or c=='Technology cap (%)': d[c]='{:.0f}'
        elif any(x in c.lower() for x in ['return','volatility','alpha','drawdown','cagr','tracking error','fraction','weight','windows']): d[c]='{:.2%}'
        else: d[c]='{:.3f}'
    return d


def reset_inputs():
    st.session_state['cap_choice']=20
    st.session_state['cost_choice']=10
    st.session_state['capital_choice']=10000


def comparison_display(comp):
    out=comp.copy().astype(object)
    for metric, row in comp.iterrows():
        fmt=metric_formats([metric])[metric]
        vals=[]
        for col,v in row.items():
            if pd.isna(v): vals.append('N/A')
            elif col=='Difference' and fmt=='{:.2%}': vals.append(f'{v*100:+.2f} pp')
            elif col=='Difference' and 'USD' in metric: vals.append(f'{v:+,.2f} USD')
            elif col=='Difference' and 'bps' in metric: vals.append(f'{v:+.2f} bps')
            elif col=='Difference': vals.append(f'{v:+.3f}')
            else: vals.append(fmt.format(v))
        out.loc[metric]=vals
    return out

with st.sidebar:
    st.markdown('## SECTORGUARD')
    st.caption('2270 Financial Modeling · Portfolio Lab v2.0')
    page=st.radio('Explore',PAGES, key='page')
    st.divider()
    st.markdown('**Official group mandate: fixed**')
    st.progress(.60,text='60% IEI · 40% sector equity')
    st.caption('20% XLK cap · 25% other sector caps · 10 bps · quarterly · $10,000 · 5-year horizon')
    st.divider()
    st.markdown('**What-if controls**')
    st.caption('Changes affect the selected simulation only, never the official strategy or notebook.')
    cap=st.select_slider('Technology cap (% of equity)',options=list(m.TECH_CAP_OPTIONS),value=20,key='cap_choice')
    cost=st.select_slider('Trading cost (bps per dollar traded)',options=list(m.COST_OPTIONS),value=10,key='cost_choice')
    capital=st.number_input('Initial investment (USD)',min_value=1000,max_value=1000000,value=10000,step=1000,key='capital_choice')
    st.button('Reset to group strategy',on_click=reset_inputs,use_container_width=True)
    st.caption(f'Selected XLK maximum at rebalancing: {cap*.4:.1f}% of total portfolio. 60/40, other caps and frequency stay fixed.')
    st.divider()
    if st.button('Refresh historical data',use_container_width=True):
        get_data.clear(); calculate.clear(); st.rerun()
    st.caption('Educational historical analysis, not investment advice.')

st.caption('SECTORGUARD  /  U.S. MULTI-ASSET STRATEGY  /  RESEARCH')
st.title(page)
st.caption('31 January 2007 to 31 October 2026 · monthly adjusted prices · USD')
if cap==20 and cost==10 and capital==10000:
    st.success('Official group strategy is selected: 60/40 · 20% XLK cap · 10 bps · $10,000.')
else:
    st.info(f'What-if simulation: {cap}% XLK cap · {cost} bps · ${capital:,.0f}. The official group strategy remains 20% / 10 bps / $10,000.')
try:
    with st.spinner('Retrieving and validating Yahoo Finance and FRED data…'):
        prices,returns,rf,retrieved_at,data_id=get_data()
    with st.spinner('Calculating the official strategy and selected simulation…'):
        official=calculate(returns,rf,20,10,10000)
        original=official if capital==10000 else calculate(returns,rf,20,10,capital)
        r=original if cap==20 and cost==10 else calculate(returns,rf,cap,cost,capital)
        audit=a.checkpoint_table(official)
except Exception as e:
    st.error('Historical data or calculation could not be validated. No invented or synthetic values are displayed.')
    st.caption('Refresh historical data or check the deployment logs and API availability. The fixed sample must remain complete.')
    with st.expander('Technical details'): st.code(str(e))
    st.stop()

metrics=r['metrics']; q=metrics.loc[m.STRATEGY]; passive=metrics.loc[m.PRIMARY_BENCHMARK]
nav=r['nav']; five=r['five']; w=r['weights']; bt=r['backtests'][m.STRATEGY]; led=bt['ledger']
all_match=bool(audit['Check'].eq('Match').all())
if not all_match:
    st.warning('Some current API results differ from the rounded saved Colab checkpoints. See Transparency for details; reconcile on identical inputs before submission.')

def kpis():
    c1,c2,c3,c4=st.columns(4)
    c1.metric('Ending wealth',f'${q["Final value (USD)"]:,.0f}',f'{q["Final value (USD)"]-passive["Final value (USD)"]:+,.0f} USD vs passive',delta_color='off')
    c2.metric('Net CAGR',f'{q["CAGR (net)"]:.2%}',f'{100*(q["CAGR (net)"]-passive["CAGR (net)"]):+.2f} pp vs passive',delta_color='off')
    c3.metric('Annual volatility',f'{q["Annualized volatility"]:.2%}',f'{100*(q["Annualized volatility"]-passive["Annualized volatility"]):+.2f} pp vs passive',delta_color='inverse')
    c4.metric('Max. drawdown',f'{q["Maximum drawdown (monthly)"]:.2%}',f'{100*(q["Maximum drawdown (monthly)"]-passive["Maximum drawdown (monthly)"]):+.2f} pp vs passive',delta_color='inverse')


def compare_official(key):
    st.subheader('Official rule vs. selected scenario')
    st.caption(f'Comparison at the same entered capital (${capital:,.0f}). The original submission uses $10,000. Differences in return measures are percentage points.')
    comp=a.comparison(original,r)
    st.dataframe(comparison_display(comp),use_container_width=True)
    curves=pd.DataFrame({'Official 20% / 10 bps':original['nav'][m.STRATEGY], 'Selected scenario':nav[m.STRATEGY]})
    show_chart(line_chart(curves,'Normalized wealth (start = 1)',height=320),key)

if page=='Overview':
    st.markdown('A disciplined 60/40 portfolio designed for a moderately conservative retail investor. The objective is to control equity-sector concentration while retaining long-term growth exposure.')
    kpis()
    st.subheader('Growth of one dollar')
    show_chart(line_chart(nav,'Normalized wealth (start = 1)'), 'overview_nav')
    st.caption('All three portfolios start at 1 before entry costs and are compared at identical trading costs in the selected scenario.')
    c1,c2,c3=st.columns(3)
    c1.metric('Official group CAGR',f'{official["metrics"].loc[m.STRATEGY,"CAGR (net)"]:.2%}')
    c2.metric('Selected effective sectors',f'{r["effective"][m.STRATEGY].iloc[-1]:.2f} / 9')
    c3.metric('Selected worst 5-year return',f'{five[m.STRATEGY].min():.2%}')
    active=(q['Annualized average return']-passive['Annualized average return'])*100
    vol=(q['Annualized volatility']-passive['Annualized volatility'])*100
    hhi=r['hhi'].iloc[-1]; gap=(hhi[m.STRATEGY]-hhi[m.SECONDARY_BENCHMARK])
    st.markdown(f'**What the historical results show:** annualized mean return {active:+.2f} pp and volatility {vol:+.2f} pp versus the passive 60/40. The end-of-sample sector HHI differs from the uncapped sleeve by {gap:+.4f}. Concentration control is distinct from improving Sharpe or guaranteeing capital protection.')
    compare_official('overview_comp')
    st.caption(f'{len(prices)} monthly prices × {len(prices.columns)} ETFs · {len(returns)} returns · financial assertions passed · data retrieved {retrieved_at}.')

elif page=='Strategy Lab':
    view=st.radio('Analysis', ['Rebalancing lab','Scenario comparison','Sensitivity dashboard'],horizontal=True,key='lab_view')
    if view=='Rebalancing lab':
        st.subheader('Watch the sector caps in action')
        dates=led.index[led['Rebalance']]
        binding=led.index[led['Rebalance'] & led['Cap binding']]
        only_binding=st.checkbox('Show only dates when a sector cap binds',value=True, key='only_binding')
        options=binding if only_binding and len(binding) else dates
        if only_binding and not len(binding): st.caption('No binding dates in this simulation. Showing scheduled rebalances.')
        date=st.selectbox('Historical quarter-end',list(options[::-1]),format_func=lambda x:pd.Timestamp(x).strftime('%d %b %Y'))
        detail,trades,before,after=a.rebalance_detail(r,date)
        c1,c2,c3,c4=st.columns(4)
        c1.metric('XLK before',f'{detail.loc["XLK","Before (equity)"]:.2%}')
        c2.metric('XLK after',f'{detail.loc["XLK","After (equity)"]:.2%}')
        c3.metric('IEI weight',f'{after[m.BOND]:.2%}',f'{100*(after[m.BOND]-before[m.BOND]):+.2f} pp',delta_color='off')
        c4.metric('Trade costs',f'${led.loc[date,"Cost USD"]:,.2f}')
        fig=go.Figure()
        for col,color in [('Before (equity)','#94a3b8'),('After (equity)','#087F72')]:
            fig.add_bar(x=detail.index,y=detail[col],name=col,marker_color=color,hovertemplate='%{x}: %{y:.2%}<extra>%{fullData.name}</extra>')
        fig.add_trace(go.Scatter(x=detail.index,y=[cap/100 if s=='XLK' else .25 for s in detail.index],mode='markers',marker=dict(symbol='line-ew-open',size=17,color='#a66a38',line=dict(width=2)),name='Applicable cap'))
        fig.update_layout(barmode='group'); show_chart(layout(fig,'Share of equity sleeve',percent=True),'rebalance_bar')
        st.write('Caps binding: '+(led.loc[date,'Capped sectors'] or 'none')+'. Excess is redistributed proportionally, then the total portfolio resets to 60/40.')
        table(detail,{'Before (equity)':'{:.2%}','After (equity)':'{:.2%}','Change (equity pp)':'{:+.2f}','Before (portfolio)':'{:.2%}','After (portfolio)':'{:.2%}','Trade USD':'${:,.2f}','Cost USD':'${:,.2f}'})
        st.subheader('Actual trades at this rebalance')
        table(trades[['ETF','Side','Trade USD','Cost USD','Reason']],{'Trade USD':'${:,.2f}','Cost USD':'${:,.2f}'},True)
        st.caption('Historical positions and trades generated by the same engine, not a stylized or invented example. Bond trades are included in the actual trade table.')
        download(trades,'Download this rebalance','rebalance_trades.csv','rebalance_export')
    elif view=='Scenario comparison':
        compare_official('lab_compare')
        st.subheader('The selected simulation and matched-cost benchmarks')
        table(metrics,metric_formats(metrics.columns))
    else:
        st.subheader('Pre-specified sensitivity analysis')
        st.caption('One variable at a time, using the group’s original scenario grid. Capital is fixed at $10,000 for comparability. Not a portfolio optimization or a replacement of the official rule.')
        with st.spinner('Reusing the existing engine for the pre-specified scenarios…'):
            cap_rows=[]; cost_rows=[]; cap_paths={}; cost_paths={}
            for c in m.TECH_CAP_OPTIONS:
                x=calculate(returns,rf,c,10,10000); cap_rows.append(a.scenario_summary(x,c,10)); cap_paths[f'{c}% cap']=x['nav'][m.STRATEGY]
            for f in m.COST_OPTIONS:
                x=calculate(returns,rf,20,f,10000); cost_rows.append(a.scenario_summary(x,20,f)); cost_paths[f'{f} bps']=x['nav'][m.STRATEGY]
            cap_df=pd.DataFrame(cap_rows); cost_df=pd.DataFrame(cost_rows)
        fig=go.Figure()
        for _,row in cap_df.iterrows():
            c=int(row['Technology cap (%)']); fig.add_scatter(x=[row['Annualized volatility']],y=[row['Net CAGR']],mode='markers+text',text=[f'{c}%'+(' · official' if c==20 else '')],textposition='top center',name=f'{c}% cap',marker=dict(size=14 if c==20 else 10,color='#087F72' if c==20 else '#6486ac'))
        for n in [m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK]:
            row=official['metrics'].loc[n]; fig.add_scatter(x=[row['Annualized volatility']],y=[row['CAGR (net)']],mode='markers+text',text=[NAMES[n]],textposition='bottom center',name=NAMES[n],marker=dict(size=10,color=COLORS[n],symbol='diamond'))
        layout(fig,'Net CAGR',percent=True); fig.update_xaxes(title='Annualized volatility',tickformat='.2%'); fig.update_yaxes(tickformat='.2%'); fig.update_layout(showlegend=False)
        show_chart(fig,'sensitivity_scatter')
        st.caption('Historical risk and return observations, not an efficient frontier. A higher historical Sharpe is not a reason to retrospectively change the strategy.')
        st.markdown('**Technology cap · fixed 10 bps**'); table(cap_df,metric_formats(cap_df.columns),True)
        show_chart(line_chart(pd.DataFrame(cap_paths),'Normalized wealth'), 'sens_cap_paths')
        st.markdown('**Trading costs · fixed 20% cap**'); table(cost_df,metric_formats(cost_df.columns),True)
        # Tiny fee effects are easier to read as a matched zero-cost wealth difference.
        fee_gap=pd.DataFrame({k:(v-cost_paths['0 bps'])*10000 for k,v in cost_paths.items()})
        show_chart(line_chart(fee_gap,'Wealth difference vs. zero explicit costs (USD)'), 'sens_fee_paths')
        download(cap_df,'Download cap scenarios','technology_cap_sensitivity.csv','cap_csv')
        download(cost_df,'Download cost scenarios','transaction_cost_sensitivity.csv','fee_csv')

elif page=='Performance':
    kpis(); st.subheader('Net cumulative performance'); show_chart(line_chart(nav,'Normalized wealth (start = 1)'),'perf_nav')
    st.subheader('Comparable performance metrics')
    table(metrics,metric_formats(metrics.columns))
    with st.expander('How to read the financial metrics',expanded=True):
        st.markdown('**Return:** arithmetic annualized mean vs. compounded CAGR. **Volatility:** annualized standard deviation of monthly returns. **Sharpe:** excess return per unit of excess-return risk. **Alpha and beta:** regression against SPY excess returns; beta is not annualized and positive alpha does not isolate bond exposure or prove skill. **Information ratio:** active return per unit of tracking error against matched passive 60/40; undefined for the benchmark itself. **Drawdown:** loss from a month-end peak. **Cost drag:** zero-explicit-cost CAGR minus net CAGR.')
    annual=r['annual']; fig=go.Figure(); labels=[str(y)+(' (partial)' if y in (2007,2026) else '') for y in annual.index]
    for n in annual: fig.add_bar(x=labels,y=annual[n],name=NAMES[n],marker_color=COLORS[n],hovertemplate='%{x}: %{y:.2%}<extra>%{fullData.name}</extra>')
    fig.update_layout(barmode='group'); st.subheader('Calendar-year performance'); show_chart(layout(fig,'Compounded net return',percent=True),'annual')
    st.caption('2007 and 2026 cover partial years and are not annualized.')
    st.subheader('What explains the difference vs. uncapped sectors?')
    attribution=a.attribution(r,returns); vals=attribution.drop(index='Total')['Active annualized contribution']*100
    fig=go.Figure(go.Waterfall(x=list(vals.index)+['Net impact'],y=list(vals)+[0],measure=['relative']*len(vals)+['total'],connector={'line':{'color':'#a3b4b7'}},increasing={'marker':{'color':'#087F72'}},decreasing={'marker':{'color':'#bb655b'}},totals={'marker':{'color':'#446c99'}},hovertemplate='%{x}: %{y:.3f} pp<extra></extra>'))
    show_chart(layout(fig,'Annualized contribution (pp)',height=400),'attrib')
    d=attribution.copy(); d.iloc[:,:3]=100*d.iloc[:,:3]
    d=d.rename(columns={c:c+' (pp)' for c in d.columns[:3]})
    table(d,{c:'{:+.3f}' for c in d.columns[:3]}|{'Active cumulative P&L (USD)':'${:,.2f}'})
    st.write(f'XLK contributes {100*attribution.loc["XLK","Active annualized contribution"]:+.3f} pp/year; the total active contribution is {100*attribution.loc["Total","Active annualized contribution"]:+.3f} pp/year. Costs are included and the total reconciles to the return difference.')
    st.caption('Dollar contributions are path-dependent cumulative P&L differences, not separate compounded returns. This is an additive contribution analysis, not a Brinson attribution.')
    download(attribution,'Download return attribution','return_attribution.csv','attr_csv'); download(metrics,'Download performance metrics','performance_metrics.csv','metrics_csv')

elif page=='Risk & Diversification':
    st.subheader('Drawdowns from historical peaks'); show_chart(line_chart(-r['drawdowns'],'Drawdown from high-water mark',True),'risk_dd')
    st.caption('Month-end drawdowns shown as negative losses. Intramonth losses can be larger.')
    st.subheader('Sector concentration')
    c1,c2,c3=st.columns(3)
    c1.metric('Selected effective sectors',f'{r["effective"][m.STRATEGY].iloc[-1]:.2f} / 9')
    c2.metric('Uncapped effective sectors',f'{r["effective"][m.SECONDARY_BENCHMARK].iloc[-1]:.2f} / 9')
    c3.metric('Cap-binding quarter-ends',f'{int(led["Cap binding"].sum())} / {int(led["Rebalance"].sum())}')
    tech=pd.DataFrame({n:ww['XLK'] for n,ww in w.items()}); fig=line_chart(tech,'XLK share of equities',True)
    fig.add_hline(y=cap/100,line_dash='dash',line_color='#a66a38',annotation_text='Cap at rebalancing'); show_chart(fig,'tech_cap')
    show_chart(line_chart(r['effective'],'Effective number of sectors (1 / HHI)',height=320),'effective')
    hhi=r['hhi']; stats=pd.DataFrame({'Mean HHI':hhi.mean(),'Final HHI':hhi.iloc[-1],'Final effective sectors':r['effective'].iloc[-1], 'Max sector weight':pd.Series({n:x.max().max() for n,x in w.items()})})
    table(stats,{'Mean HHI':'{:.4f}','Final HHI':'{:.4f}','Final effective sectors':'{:.2f}','Max sector weight':'{:.2%}'})
    share=(hhi[m.STRATEGY]<hhi[m.SECONDARY_BENCHMARK]-1e-12).mean(); st.write(f'Strictly lower concentration at {share:.2%} of month-end observations. HHI measures sector allocation, not correlation or individual-stock concentration.')
    st.subheader('End-of-sample sector allocation'); final_w=pd.DataFrame({NAMES[n]:ww.iloc[-1].rename(m.SECTOR_NAMES) for n,ww in w.items()}); table(final_w,{c:'{:.2%}' for c in final_w})
    st.subheader('Historical stress and recovery'); episode=st.selectbox('Choose an episode',list(a.STRESS_PERIODS),index=2)
    path,stress=a.episode_detail(r,episode); show_chart(line_chart(path,'Episode wealth (start = 1)',height=320),'episode_path')
    table(stress,{c:'{:.2%}' for c in stress if 'months' not in c}|{'Recovery months from trough':'{:.0f}'})
    st.caption('Local drawdown from the preceding local peak. Recovery is measured from the trough and can extend past the episode; N/A means unrecovered by sample end. Fixed historical dates; no universal protection is implied.')

elif page=='Investor Journey':
    st.subheader('A five-year investor’s historical experience'); show_chart(line_chart(five,'60-month compounded return',True),'five_rolling')
    table(r['five_table'],{c:'{:.2%}' for c in r['five_table']})
    st.caption(f'{len(five)} overlapping observations of the continuing portfolio, not independent trials. Later windows do not add a new entry fee.')
    win=(five[m.STRATEGY]>five[m.PRIMARY_BENCHMARK]+1e-12).mean(); st.write(f'The selected strategy exceeded passive 60/40 in {win:.2%} of observed five-year windows. This is historical frequency, not a probability forecast.')
    entry=st.selectbox('Explore an actual five-year entry date',list(nav.index[:-60]),format_func=lambda x:x.strftime('%b %Y'),index=len(nav.index[:-60])-1)
    path,end=a.five_year_entry(r,entry); st.caption(f'{entry:%b %Y} to {end:%b %Y} · normalized continuing-portfolio values scaled to ${capital:,.0f}; not a fresh account with new trading fees.')
    c=st.columns(3)
    for i,n in enumerate(nav): c[i].metric(NAMES[n],f'${capital*path[n].iloc[-1]:,.0f}',f'{path[n].iloc[-1]-1:.2%}',delta_color='off')
    show_chart(line_chart(path*capital,'Illustrative wealth (USD)',height=340),'five_entry')
    download(five,'Download all five-year returns','five_year_returns.csv','five_csv')
    st.subheader('Export your historical scenario report')
    report=a.investment_report(r,original,returns,cap,cost,capital,data_id,retrieved_at)
    st.download_button('Download report (printable HTML)',report.encode('utf-8'),'SectorGuard_scenario_report.html','text/html',key='report')
    st.caption('Open the downloaded report in a browser and print to PDF. Includes inputs, benchmark results, attribution, stress evidence and limitations. No personal information is collected.')

else:
    view=st.radio('Transparency', ['Trade log & costs','Data & model validation','Methodology & sources'],horizontal=True,key='transparency_view')
    if view=='Trade log & costs':
        st.subheader('Implementation costs')
        cols=['Total trading costs (USD)','Annual cost drag (bps)','Annual gross traded fraction (excl. entry)','Cap-binding rebalances']
        table(metrics[cols],metric_formats(cols))
        st.caption('Every buy and sell, including entry fees. Cost drag is measured relative to a matched zero-explicit-cost run. Fund expenses are embedded in adjusted prices. Gross traded fraction counts both legs and excludes entry.')
        chosen=st.selectbox('Portfolio',list(NAMES),format_func=NAMES.get); trades=r['trades'].loc[r['trades']['Portfolio']==chosen].copy()
        yr=st.selectbox('Year',['All years']+sorted(trades['Date'].dt.year.unique().tolist(),reverse=True))
        if yr!='All years': trades=trades.loc[trades['Date'].dt.year==yr]
        cols=['Date','ETF','Side','Trade USD','Cost USD','Pre-trade weight','Target weight','Reason']
        table(trades.sort_values('Date',ascending=False)[cols],{'Trade USD':'${:,.2f}','Cost USD':'${:,.2f}','Pre-trade weight':'{:.2%}','Target weight':'{:.2%}'},True)
        download(trades,'Download trade log','trade_log.csv','trade_csv')
    elif view=='Data & model validation':
        st.subheader('Reproducibility and model integrity')
        c1,c2,c3=st.columns(3); c1.metric('Price observations',str(len(prices))); c2.metric('Return months',str(len(returns))); c3.metric('Colab checkpoint matches',f'{audit["Check"].eq("Match").sum()} / {len(audit)}')
        st.write('All model assertions passed for this simulation: complete dates, valid weights, caps at rebalancing, matched costs, lagged returns and compounded wealth.')
        if all_match: st.success('All rounded official-case checkpoints match the saved Colab results.')
        else: st.warning('Review differences before submission. Live provider revisions or input differences can affect checkpoints; matching rounded metrics is not a substitute for identical-input comparison.')
        st.caption('Checkpoint comparison always uses the original $10,000, 20% cap, 10 bps official case, even when what-if inputs are selected. Checkpoints are never used to calculate performance.')
        st.dataframe(audit,use_container_width=True,hide_index=True); download(audit,'Download validation report','colab_checkpoint_audit.csv','audit_csv')
        st.write('Data retrieved (UTC): '+retrieved_at); st.code(data_id); st.caption('SHA-256 fingerprint of the price panel and aligned monthly risk-free series. Use to identify data versions.')
        download(prices,'Download input prices (audit only)','price_panel.csv','prices_csv'); download(rf.to_frame('Monthly risk-free proxy'),'Download risk-free input (audit only)','risk_free.csv','rf_csv')
    else:
        st.subheader('The official investment mandate')
        st.write('Beginning, moderately conservative retail investor; five-year investment horizon; $10,000 initial capital; 60% IEI and 40% nine sector ETFs. At each quarter-end, cap XLK at 20% of equity and every other sector at 25%; redistribute excess proportionally and iteratively. Restore 60/40, charge 10 bps per dollar bought or sold and let weights drift between rebalances. New weights earn subsequent returns. No leverage or short selling.')
        st.subheader('Opening sector weights'); table(pd.DataFrame({'Market cap (USD bn)':m.sector_market_caps,'Initial equity weight':m.initial_equity_weights}),{'Market cap (USD bn)':'{:,.3f}','Initial equity weight':'{:.2%}'})
        st.write('Prior-publication snapshot: 31 Dec 2006, filed 26 Jan 2007, used for the 31 Jan 2007 allocation. Capitalization-based proxies, not exact float-adjusted weights at inception. The XLK figure remains pending independent source verification.')
        st.markdown('**Benchmarks:** passive 60% IEI / 40% SPY; 60% IEI / 40% same nine ETFs without caps. Same calendar and transaction costs in every comparison.')
        st.markdown('**Data:** [Yahoo Finance](https://finance.yahoo.com/) via yfinance; adjusted monthly prices. [FRED DGS3MO](https://fred.stlouisfed.org/series/DGS3MO); prior-month annual yield divided by 100 and 12. [SEC issuer filing](https://www.sec.gov/Archives/edgar/data/1064641/000095013507000351/b63430rle485bpos.txt). Fractional holdings, reinvested distributions, entry costs, no taxes or terminal liquidation.')
        st.markdown('**Limitations:** monthly sampling; execution at observed quarter-end close is an approximation; retrospective choice of universe and rationale; sector classifications changed, so nine ETFs do not perfectly replicate SPY. Currency, equity and Treasury interest-rate risk remain. No guarantee of positive returns. Live data may be revised. Overlapping five-year windows are descriptive, not independent forecasts.')
        st.markdown('**AI disclosure:** ChatGPT assisted in adapting the group’s existing Colab implementation into this interface and added presentation, audit and scenario tools. Group members must review the code, source inputs and live deployment and disclose actual AI use. No change to the official investment rules.')

st.divider(); st.caption('SectorGuard · Academic research tool · Official strategy unchanged · No financial advice')
