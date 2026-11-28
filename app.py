"""GroupAX investment research workspace."""
from datetime import datetime, timezone
import logging
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import model as m
import analytics as a
import dashboard as d
import presentation as ui
import research
from html import escape

st.set_page_config(page_title='GroupAX | Investment Management', page_icon=':material/account_balance:', layout='wide')
NAMES = a.LABELS
COLORS = {m.STRATEGY:ui.BLUE,m.PRIMARY_BENCHMARK:'#7b8ba1',m.SECONDARY_BENCHMARK:ui.TEAL}
PAGES = ['Portfolio','Performance','History','Factsheet','Risk Analytics','Strategy Lab','Investor Journey','Trade Calculator','Blotter','Methodology']
PAGE_TITLES = {'Portfolio':'Portfolio overview','Performance':'Performance analysis','History':'Return history',
    'Factsheet':'Investment factsheet','Risk Analytics':'Risk analytics','Strategy Lab':'Strategy lab',
    'Investor Journey':'Investor journey','Trade Calculator':'Rebalance calculator','Blotter':'Trade blotter',
    'Methodology':'Research & methodology'}
PAGE_DESCRIPTIONS = {
    'Portfolio':'Your investment portfolio, at a glance.',
    'Performance':'Explore returns, benchmark comparisons and the sources of performance.',
    'History':'A month-by-month view of returns and portfolio value.',
    'Factsheet':'The official mandate, performance record and investment approach.',
    'Risk Analytics':'Understand drawdowns, tail losses and sector concentration.',
    'Strategy Lab':'Inspect historical rebalances and the existing scenario grid.',
    'Investor Journey':'Explore the portfolio through a five-year investment horizon.',
    'Trade Calculator':'Examine the trades behind a historical quarterly rebalance.',
    'Blotter':'A searchable record of historical trades and implementation costs.',
    'Methodology':'Investment rules, data sources and historical coverage in one place.'}

@st.cache_data(ttl=86400, show_spinner=False)
def get_data():
    p, r, rf = m.load_market_data()
    return p, r, rf, datetime.now(timezone.utc).isoformat(timespec='seconds'), a.fingerprint(p, rf)

@st.cache_data(show_spinner=False, max_entries=32)
def calculate(returns, rf, cap, fees, capital):
    return m.run_scenario(returns, rf, cap, fees, capital)


def layout(fig, y_title='', height=390, percent=False, horizontal_legend=True):
    ui.apply_chart_theme(fig,pct=percent,height=height)
    fig.update_layout(yaxis_title=y_title,xaxis_title=None)
    if not horizontal_legend: fig.update_layout(legend=dict(orientation='v'))
    return fig


def line_chart(df, y_title, percent=False, height=390):
    fig=go.Figure()
    scenario_colors={'15% cap':'#7b8ba1','20% cap':'#345bd3','25% cap':'#087f6d','30% cap':'#9776b5',
                     '0 bps':'#7b8ba1','10 bps':'#345bd3','20 bps':'#087f6d',
                     'Official 20% / 10 bps':'#7b8ba1','Selected scenario':'#345bd3'}
    for n in df:
        color=COLORS.get(n, scenario_colors.get(n,'#345bd3'))
        fig.add_trace(go.Scatter(x=df.index,y=df[n],mode='lines',name=NAMES.get(n,n),
            line=dict(color=color,width=2.7 if n==m.STRATEGY or 'Selected' in str(n) else 1.8,
                      dash='dash' if 'Official' in str(n) else 'solid'),
            hovertemplate='%{x|%b %Y}<br>%{y:'+('.2%' if percent else ',.3f')+'}<extra>%{fullData.name}</extra>'))
    layout(fig,y_title,height,percent); fig.update_layout(hovermode='x unified')
    return fig


def show_chart(fig, key):
    st.plotly_chart(fig, use_container_width=True, theme=None,
        config={'displaylogo':False,'responsive':True,'displayModeBar':'hover','scrollZoom':False,
                'toImageButtonOptions':{'format':'png','filename':'GroupAX_'+key,'scale':2}},key=key)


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

ui.inject_styles()


def cards(items):
    ui.metric_cards(items)


def sign_color(v): return ui.TEAL if v>0 else ui.RED if v<0 else ui.INK


def allocation_panel(tab):
    rows=''
    for name,row in tab.iterrows():
        actual=float(row['Actual']); target=float(row['Target']); delta=float(row['Deviation (pp)'])
        rows+=f'<div class="ax-allocation-row"><div class="ax-alloc-label"><b>{escape(name)}</b><span>{actual:.1%} / {target:.0%} ({delta:+.2f} pp)</span></div><div class="ax-track"><div class="ax-fill" style="width:{actual*100:.6f}%"></div><div class="ax-target" style="left:{target*100:.6f}%"></div></div></div>'
    st.markdown('<div class="ax-allocation"><b>Allocation vs. target</b>'+rows+'<div class="ax-note">Blue: observed weight. Amber marker: target at rebalancing.</div></div>',unsafe_allow_html=True)


with st.sidebar:
    ui.brand()
    page=ui.sidebar_navigation(PAGES)
    st.markdown('<div class="ax-mandate"><div class="ax-mandate-label">Official investment mandate</div><div class="ax-mandate-value">60% bonds / 40% equity</div><div class="ax-mandate-bar"><span></span><span></span></div><div class="ax-mandate-detail">IEI + 9 sector ETFs<br>Quarterly rebalancing · 10 bps<br>XLK cap 20% · Other sectors 25%</div></div>',unsafe_allow_html=True)
    with st.expander('Data controls',expanded=False):
        st.caption('Historical sample: January 2007 to October 2026. Data refresh daily.')
        if st.button('Refresh historical data',use_container_width=True):
            get_data.clear(); calculate.clear(); st.rerun()
    st.markdown('<div class="ax-sidebar-footer">GROUPAX · INVESTMENT WORKSPACE<br>Historical research · USD</div>',unsafe_allow_html=True)

for scenario_key,scenario_default in (('cap_choice',20.0),('cost_choice',10.0),('capital_choice',10000)):
    scenario_value=st.session_state.get(scenario_key,scenario_default)
    st.session_state[scenario_key]=round(float(scenario_value),2) if isinstance(scenario_default,float) else int(scenario_value)
header_slot=st.container()
with st.container(border=True,key='scenario_controls'):
    intro_col,reset_col=st.columns([3.3,1.2],vertical_alignment='center')
    with intro_col:
        ui.section_heading('What-if simulator',
            'Adjust the inputs below to explore historical portfolio results.')
    with reset_col:
        st.button('Reset to official inputs',key='reset_scenario',on_click=reset_inputs,
            use_container_width=True)
    is_factsheet=page=='Factsheet'
    cap_col,cost_col,capital_col=st.columns(3,gap='medium')
    with cap_col:
        cap=st.number_input('Technology cap (% of equity)',min_value=float(min(m.TECH_CAP_OPTIONS)),
            max_value=float(max(m.TECH_CAP_OPTIONS)),step=0.01,format='%.2f',key='cap_choice',disabled=is_factsheet)
        st.caption('Type a value from 15% to 30%, including decimals.')
    with cost_col:
        cost=st.number_input('Trading cost (bps per dollar traded)',min_value=float(min(m.COST_OPTIONS)),
            max_value=float(max(m.COST_OPTIONS)),step=0.01,format='%.2f',key='cost_choice',disabled=is_factsheet)
        st.caption('Type a value from 0 to 20 bps, including decimals.')
    with capital_col:
        capital=st.number_input('Initial investment (USD)',min_value=1000,max_value=1000000,
            step=1000,key='capital_choice',disabled=is_factsheet)
        st.caption('Enter an amount from USD 1,000 to 1,000,000.')
    is_official=cap==20 and cost==10 and capital==10000
    if is_factsheet:
        note_col,overview_col=st.columns([3.3,1.2],vertical_alignment='center')
        with note_col:
            st.caption('This factsheet shows the official strategy. Open Overview to use the simulator.')
        with overview_col:
            st.button('Open Overview',key='scenario_overview',on_click=ui._navigate,
                args=('Portfolio',),use_container_width=True,type='tertiary')
    else:
        status='Official inputs' if is_official else 'Simulation active'
        total_cap_label=f'{cap*.4:.3f}'.rstrip('0').rstrip('.')
        cost_rate_label=f'{cost/100:.4f}'.rstrip('0').rstrip('.')
        st.caption(f'**{status}** · Results update automatically · XLK limit at rebalancing: {total_cap_label}% of the total portfolio · Trading cost: {cost_rate_label}% per dollar traded')
case_label='Official strategy' if is_official else 'What-if simulation'
header_case='Official strategy' if is_factsheet else case_label
with header_slot:
    ui.workspace_header(PAGE_TITLES[page],PAGE_DESCRIPTIONS[page],'31 Oct 2026',header_case)
try:
    with st.spinner('Retrieving and validating Yahoo Finance and FRED data…'):
        prices,returns,rf,retrieved_at,data_id=get_data()
    with st.spinner('Calculating the official strategy and selected simulation…'):
        official=calculate(returns,rf,20,10,10000)
        original=official if capital==10000 else calculate(returns,rf,20,10,capital)
        r=original if cap==20 and cost==10 else calculate(returns,rf,cap,cost,capital)
except Exception:
    logging.getLogger(__name__).exception('Historical portfolio loading failed')
    ui.section_heading('Historical data unavailable','Please try again in a moment.')
    st.error('The historical portfolio could not be loaded.')
    if st.button('Try loading again',key='retry_data',type='primary'):
        get_data.clear(); calculate.clear(); st.rerun()
    st.stop()

metrics=r['metrics']; q=metrics.loc[m.STRATEGY]; passive=metrics.loc[m.PRIMARY_BENCHMARK]
nav=r['nav']; five=r['five']; w=r['weights']; bt=r['backtests'][m.STRATEGY]; led=bt['ledger']

def kpis():
    c1,c2,c3,c4=st.columns(4)
    c1.metric('Ending wealth',f'${q["Final value (USD)"]:,.0f}',f'{q["Final value (USD)"]-passive["Final value (USD)"]:+,.0f} USD vs passive',delta_color='off')
    c2.metric('Net CAGR',f'{q["CAGR (net)"]:.2%}',f'{100*(q["CAGR (net)"]-passive["CAGR (net)"]):+.2f} pp vs passive',delta_color='off')
    c3.metric('Annual volatility',f'{q["Annualized volatility"]:.2%}',f'{100*(q["Annualized volatility"]-passive["Annualized volatility"]):+.2f} pp vs passive',delta_color='inverse')
    c4.metric('Max. drawdown',f'{q["Maximum drawdown (monthly)"]:.2%}',f'{100*(q["Maximum drawdown (monthly)"]-passive["Maximum drawdown (monthly)"]):+.2f} pp vs passive',delta_color='inverse')


def compare_official(key):
    ui.section_heading('Official rule vs. selected scenario')
    st.caption(f'Comparison at the same entered capital (USD {capital:,.0f}). The reference investment is USD 10,000. Differences in return measures are percentage points.')
    comp=a.comparison(original,r)
    st.dataframe(comparison_display(comp),use_container_width=True)
    curves=pd.DataFrame({'Official 20% / 10 bps':original['nav'][m.STRATEGY], 'Selected scenario':nav[m.STRATEGY]})
    show_chart(line_chart(curves,'Normalized wealth (start = 1)',height=320),key)

if page=='Portfolio':
    total=nav[m.STRATEGY].iloc[-1]-1
    ui.portfolio_hero(q['Final value (USD)'],total,capital,nav.index[-1],case_label)
    cards([
        ('Net annual growth',f'{q["CAGR (net)"]:.2%}','Compounded annual return',ui.INK),
        ('Annual volatility',f'{q["Annualized volatility"]:.2%}','Based on monthly returns',ui.INK),
        ('Sharpe ratio',f'{q["Sharpe ratio"]:.3f}','Return per unit of excess risk',ui.INK),
        ('Maximum drawdown',f'{q["Maximum drawdown (monthly)"]:.2%}','Largest month-end peak loss',ui.INK)])
    growth_col,allocation_col=st.columns([1.85,1],gap='medium')
    with growth_col:
        with st.container(border=True,key='wealth_panel'):
            ui.section_heading('Portfolio growth','Net portfolio value compared with the two existing benchmarks.')
            horizon=st.radio('Chart period',d.PERIODS,index=5,horizontal=True,key='overview_period',label_visibility='collapsed')
            chart_period=d.period_path(r,horizon)
            visible_nav=nav.loc[chart_period.index]*capital
            fig=line_chart(visible_nav,'Portfolio value (USD)',height=360)
            fig.update_yaxes(tickprefix='$',tickformat=',.0f')
            for trace in fig.data:
                trace.hovertemplate='%{x|%b %Y}<br>$%{y:,.2f}<extra>%{fullData.name}</extra>'
            show_chart(fig,'overview_nav')
            st.caption(f'{visible_nav.index[0]:%b %Y} to {visible_nav.index[-1]:%b %Y} · Continuing portfolio · Net of explicit trading costs')
    with allocation_col:
        with st.container(border=True,key='allocation_panel'):
            ui.section_heading('Asset allocation','Observed weights at the selected month-end.')
            alloc_date=st.selectbox('Allocation date',list(nav.index[::-1]),format_func=lambda x:x.strftime('%d %b %Y'),key='portfolio_date',label_visibility='collapsed')
            alloc,holdings=d.allocation(r,alloc_date)
            holdings=holdings.reindex([m.BOND]+m.SECTORS)
            donut=go.Figure(go.Pie(labels=alloc.index,values=alloc['Actual'],hole=.76,sort=False,direction='clockwise',rotation=90,
                marker=dict(colors=[ui.BLUE,ui.TEAL],line=dict(color='white',width=4)),textinfo='none',
                hovertemplate='%{label}<br>%{value:.2%}<extra></extra>'))
            ui.apply_chart_theme(donut,height=210)
            donut.update_layout(showlegend=False,margin=dict(l=10,r=10,t=5,b=5),
                annotations=[dict(text=f'<b>{len(holdings)}</b><br>ETFs',x=.5,y=.5,showarrow=False,font=dict(size=20,color=ui.INK))])
            show_chart(donut,'overview_allocation')
            allocation_panel(alloc)
    with st.container(border=True,key='positions_panel'):
        ui.section_heading('Portfolio holdings',f'Positions at {alloc_date:%d %b %Y}. Values reflect the historical portfolio after any scheduled trades.')
        positions=pd.DataFrame({'ETF':holdings.index,
            'Asset':[{m.BOND:'US Treasury 3 to 7 years',**m.SECTOR_NAMES}.get(t,t) for t in holdings.index],
            'Asset class':['Fixed income' if t==m.BOND else 'Equity' for t in holdings.index],
            'Weight':holdings.values,
            'Invested value (USD)':holdings.values*led.loc[alloc_date,'Post-trade value']})
        table(positions,{'Weight':'{:.2%}','Invested value (USD)':'${:,.2f}'},True)
        download(positions.set_index('ETF'),'Export holdings','groupax_holdings.csv','holdings_csv')
    ui.section_heading('Portfolio perspective','A disciplined 60/40 allocation with quarterly sector concentration controls.')
    cards([
        ('Reference portfolio CAGR',f'{official["metrics"].loc[m.STRATEGY,"CAGR (net)"]:.2%}','USD 10,000 initial investment',ui.INK),
        ('Effective equity sectors',f'{r["effective"][m.STRATEGY].iloc[-1]:.2f} / 9','Based on current sector concentration',ui.INK),
        ('Worst five-year return',f'{five[m.STRATEGY].min():.2%}','Observed overlapping 60-month windows',ui.INK)])
    active=(q['Annualized average return']-passive['Annualized average return'])*100
    vol=(q['Annualized volatility']-passive['Annualized volatility'])*100
    hhi=r['hhi'].iloc[-1]; gap=(hhi[m.STRATEGY]-hhi[m.SECONDARY_BENCHMARK])
    st.markdown(f'<div class="ax-insight"><strong>Historical perspective</strong><br>Annualized mean return is {active:+.2f} pp and volatility is {vol:+.2f} pp versus passive 60/40. Sector HHI at the end of the sample differs from the uncapped sleeve by {gap:+.4f}. Concentration controls do not guarantee higher returns or capital protection.</div>',unsafe_allow_html=True)
    with st.expander('Official strategy and selected scenario'):
        compare_official('overview_comp')
    retrieved_label=pd.Timestamp(retrieved_at).strftime('%d %b %Y, %H:%M UTC')
    st.caption(f'{len(prices)} monthly prices · {len(prices.columns)} source ETFs · {len(returns)} return months · Retrieved {retrieved_label}')

elif page=='Strategy Lab':
    view=st.radio('Analysis', ['Rebalancing lab','Scenario comparison','Sensitivity dashboard'],horizontal=True,key='lab_view')
    if view=='Rebalancing lab':
        ui.section_heading('Watch the sector caps in action')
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
        for col,color in [('Before (equity)','#94a3b8'),('After (equity)','#345bd3')]:
            fig.add_bar(x=detail.index,y=detail[col],name=col,marker_color=color,hovertemplate='%{x}: %{y:.2%}<extra>%{fullData.name}</extra>')
        fig.add_trace(go.Scatter(x=detail.index,y=[cap/100 if s=='XLK' else .25 for s in detail.index],mode='markers',marker=dict(symbol='line-ew-open',size=17,color='#a66a38',line=dict(width=2)),name='Applicable cap'))
        fig.update_layout(barmode='group'); show_chart(layout(fig,'Share of equity sleeve',percent=True),'rebalance_bar')
        st.write('Caps binding: '+(led.loc[date,'Capped sectors'] or 'none')+'. Excess is redistributed proportionally, then the total portfolio resets to 60/40.')
        table(detail,{'Before (equity)':'{:.2%}','After (equity)':'{:.2%}','Change (equity pp)':'{:+.2f}','Before (portfolio)':'{:.2%}','After (portfolio)':'{:.2%}','Trade USD':'${:,.2f}','Cost USD':'${:,.2f}'})
        ui.section_heading('Actual trades at this rebalance')
        table(trades[['ETF','Side','Trade USD','Cost USD','Reason']],{'Trade USD':'${:,.2f}','Cost USD':'${:,.2f}'},True)
        st.caption('The trade table includes both bond and sector ETF positions at the selected rebalance.')
        download(trades,'Download this rebalance','rebalance_trades.csv','rebalance_export')
    elif view=='Scenario comparison':
        compare_official('lab_compare')
        ui.section_heading('The selected simulation and matched-cost benchmarks')
        table(metrics,metric_formats(metrics.columns))
    else:
        ui.section_heading('Pre-specified sensitivity analysis')
        st.caption('Each comparison changes one parameter. Initial capital is USD 10,000 across all scenarios.')
        with st.spinner('Reusing the existing engine for the pre-specified scenarios…'):
            cap_rows=[]; cost_rows=[]; cap_paths={}; cost_paths={}
            for c in m.TECH_CAP_OPTIONS:
                x=calculate(returns,rf,c,10,10000); cap_rows.append(a.scenario_summary(x,c,10)); cap_paths[f'{c}% cap']=x['nav'][m.STRATEGY]
            for f in m.COST_OPTIONS:
                x=calculate(returns,rf,20,f,10000); cost_rows.append(a.scenario_summary(x,20,f)); cost_paths[f'{f} bps']=x['nav'][m.STRATEGY]
            cap_df=pd.DataFrame(cap_rows); cost_df=pd.DataFrame(cost_rows)
        fig=go.Figure()
        for _,row in cap_df.iterrows():
            c=int(row['Technology cap (%)']); fig.add_scatter(x=[row['Annualized volatility']],y=[row['Net CAGR']],mode='markers+text',text=[f'{c}%'+(' · official' if c==20 else '')],textposition='top center',name=f'{c}% cap',marker=dict(size=14 if c==20 else 10,color='#345bd3' if c==20 else '#6486ac'))
        for n in [m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK]:
            row=official['metrics'].loc[n]; fig.add_scatter(x=[row['Annualized volatility']],y=[row['CAGR (net)']],mode='markers+text',text=[NAMES[n]],textposition='bottom center',name=NAMES[n],marker=dict(size=10,color=COLORS[n],symbol='diamond'))
        layout(fig,'Net CAGR',percent=True); fig.update_xaxes(title='Annualized volatility',tickformat='.2%'); fig.update_yaxes(tickformat='.2%'); fig.update_layout(showlegend=False)
        show_chart(fig,'sensitivity_scatter')
        st.caption('The chart compares historical risk and return for the selected scenarios and benchmarks.')
        st.markdown('**Technology cap · fixed 10 bps**'); table(cap_df,metric_formats(cap_df.columns),True)
        show_chart(line_chart(pd.DataFrame(cap_paths),'Normalized wealth'), 'sens_cap_paths')
        st.markdown('**Trading costs · fixed 20% cap**'); table(cost_df,metric_formats(cost_df.columns),True)
        # Tiny fee effects are easier to read as a matched zero-cost wealth difference.
        fee_gap=pd.DataFrame({k:(v-cost_paths['0 bps'])*10000 for k,v in cost_paths.items()})
        show_chart(line_chart(fee_gap,'Wealth difference vs. zero explicit costs (USD)'), 'sens_fee_paths')
        download(cap_df,'Download cap scenarios','technology_cap_sensitivity.csv','cap_csv')
        download(cost_df,'Download cost scenarios','transaction_cost_sensitivity.csv','fee_csv')

elif page=='Performance':
    period_controls,ending_control=st.columns([2.4,1])
    with period_controls:
        horizon=st.radio('Historical period',d.PERIODS,index=5,horizontal=True,key='perf_period')
    with ending_control:
        period_end=st.selectbox('Period ending',list(nav.index[:0:-1]),format_func=lambda x:x.strftime('%b %Y'),key='perf_end')
    path=d.period_path(r,horizon,period_end); total=path.iloc[-1]-1
    full_sample_dates=f'{nav.index[0]:%d %b %Y} to {nav.index[-1]:%d %b %Y}'
    benchmark=st.selectbox('Attribution benchmark',[m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK],format_func=NAMES.get,key='perf_benchmark')
    active=total[m.STRATEGY]-total[benchmark]
    st.caption(f'Selected period: {path.index[0]:%d %b %Y} to {path.index[-1]:%d %b %Y} · {len(path)-1} monthly returns · continuing portfolio')
    st.caption('The period controls apply to the return cards, cumulative performance and period attribution. Calendar-year performance and full-sample analytics retain the complete historical sample.')
    cards([(NAMES[n]+' return',f'{total[n]:+.2%}','Compounded net return',sign_color(total[n])) for n in path]+[('Excess return',f'{100*active:+.2f} pp','GroupAX less selected benchmark',sign_color(active))])
    performance_tab,attribution_tab,metrics_tab=st.tabs(['Returns','Attribution','Full-sample analytics'])
    with performance_tab:
        ui.section_heading('Net cumulative performance'); show_chart(line_chart(path,'Normalized wealth (start = 1)'),'perf_nav')
        st.caption('The selected period is rebased to 1. Later periods follow the continuing portfolio and do not charge a new entry fee.')
        annual=r['annual']; fig=go.Figure(); labels=[str(y)+(' (partial)' if y in (2007,2026) else '') for y in annual.index]
        for n in annual: fig.add_bar(x=labels,y=annual[n],name=NAMES[n],marker_color=COLORS[n],hovertemplate='%{x}: %{y:.2%}<extra>%{fullData.name}</extra>')
        fig.update_layout(barmode='group')
        ui.section_heading('Calendar-year performance across the full sample',full_sample_dates)
        show_chart(layout(fig,'Compounded net return',percent=True),'annual')
        st.caption('2007 and 2026 cover partial years and are not annualized.')
    with attribution_tab:
        ui.section_heading('Performance attribution by asset class (Brinson-Fachler)',
            f'Selected period: {path.index[0]:%d %b %Y} to {path.index[-1]:%d %b %Y}')
        bf=d.brinson(r,returns,path,benchmark); table(bf,{c:'{:.2%}' for c in bf})
        st.caption('Beginning-month equity and fixed-income weights; monthly allocation, selection and interaction effects, linked to the difference of compounded net returns. Explicit fees and initial funding effects are shown separately. Average weights are descriptive.')
        download(bf,'Download Brinson attribution','brinson_attribution.csv','brinson_csv')
        ui.section_heading('Contribution by position')
        contributions=d.position_contributions(r,returns,path).sort_values('P&L (USD)')
        vals=contributions['P&L (USD)']; fig=go.Figure(go.Bar(x=vals,y=vals.index,orientation='h',marker_color=[sign_color(x) for x in vals],customdata=contributions['Contribution (bps of opening NAV)'],hovertemplate='%{y}<br>$%{x:,.2f}<br>%{customdata:.2f} bps<extra></extra>'))
        show_chart(layout(fig,height=370),'position_contribution'); table(contributions,{'P&L (USD)':'${:,.2f}','Contribution (bps of opening NAV)':'{:+.2f}'})
        st.caption('Exact selected-period net P&L by ETF and fees. Basis points use opening portfolio NAV. The total equals the change in portfolio value.')
        download(contributions,'Download position contributions','position_contributions.csv','pos_csv')
        with st.expander('Full-sample active contribution vs. uncapped sectors'):
            ui.section_heading('What explains the difference vs. uncapped sectors?')
            st.caption(f'Full historical sample: {full_sample_dates} · {len(r["returns"])} monthly returns')
            attribution=a.attribution(r,returns); vals=attribution.drop(index='Total')['Active annualized contribution']*100
            fig=go.Figure(go.Waterfall(x=list(vals.index)+['Net impact'],y=list(vals)+[0],measure=['relative']*len(vals)+['total'],connector={'line':{'color':'#a3b4b7'}},increasing={'marker':{'color':'#345bd3'}},decreasing={'marker':{'color':'#bb655b'}},totals={'marker':{'color':'#446c99'}},hovertemplate='%{x}: %{y:.3f} pp<extra></extra>'))
            show_chart(layout(fig,'Annualized contribution (pp)',height=400),'attrib')
            attribution_display=attribution.copy(); attribution_display.iloc[:,:3]=100*attribution_display.iloc[:,:3]
            attribution_display=attribution_display.rename(columns={c:c+' (pp)' for c in attribution_display.columns[:3]})
            table(attribution_display,{c:'{:+.3f}' for c in attribution_display.columns[:3]}|{'Active cumulative P&L (USD)':'${:,.2f}'})
            st.write(f'XLK contributes {100*attribution.loc["XLK","Active annualized contribution"]:+.3f} pp/year; the total active contribution is {100*attribution.loc["Total","Active annualized contribution"]:+.3f} pp/year. Costs are included and the total reconciles to the return difference.')
            st.caption('Dollar contributions are path-dependent cumulative P&L differences, not separate compounded returns. This is an additive contribution analysis, not a Brinson attribution.')
            download(attribution,'Download return attribution','return_attribution.csv','attr_csv')

    with metrics_tab:
        ui.section_heading('Performance metrics across the full sample',full_sample_dates)
        st.caption(f'{len(r["returns"])} monthly returns · Current scenario and matched-cost benchmarks · Full sample independent of the period controls')
        table(metrics,metric_formats(metrics.columns))
        with st.expander('How to read the financial metrics',expanded=False):
            st.markdown('**Return:** arithmetic annualized mean vs. compounded CAGR. **Volatility:** annualized standard deviation of monthly returns. **Sharpe:** excess return per unit of excess-return risk. **Alpha and beta:** regression against SPY excess returns; beta is not annualized and positive alpha does not isolate bond exposure or prove skill. **Information ratio:** active return per unit of tracking error against matched passive 60/40; undefined for the benchmark itself. **Drawdown:** loss from a month-end peak. **Cost drag:** zero-explicit-cost CAGR minus net CAGR.')
        download(metrics,'Download full-sample performance metrics','performance_metrics.csv','metrics_csv')
        ui.section_heading('What the historical results show',f'Full historical sample: {full_sample_dates}')
        for title,body in research.historical_summary(r):
            st.markdown(f'**{title}.** {body}')

elif page=='History':
    portfolio=st.selectbox('Portfolio',list(NAMES),format_func=NAMES.get,key='hist_portfolio')
    kind=st.radio('History measure',['Monthly return (%)','Monthly P&L (USD)','Annual return (%)','Excess return (pp)'],horizontal=True,key='hist_kind')
    benchmark=st.selectbox('Comparison benchmark',[m.PRIMARY_BENCHMARK,m.SECONDARY_BENCHMARK],format_func=NAMES.get,key='hist_benchmark') if kind=='Excess return (pp)' else m.PRIMARY_BENCHMARK
    series=r['returns'][portfolio]; hq=metrics.loc[portfolio]
    cards([('Positive months',f'{(series>0).mean():.1%}',f'{int((series>0).sum())} of {len(series)} months','#172b4d'),('Best month',f'{series.max():+.2%}',series.idxmax().strftime('%b %Y'),sign_color(series.max())),('Worst month',f'{series.min():+.2%}',series.idxmin().strftime('%b %Y'),sign_color(series.min())),('Annualized return',f'{hq["Annualized average return"]:.2%}','Arithmetic average','#172b4d'),('Annualized volatility',f'{hq["Annualized volatility"]:.2%}','Monthly observations','#172b4d'),('Sharpe ratio',f'{hq["Sharpe ratio"]:.3f}','Net excess returns','#172b4d')])
    hist=d.history(r,portfolio,kind,benchmark)
    ui.section_heading(kind)
    # Diverging signed cells; scale monthly and annual columns separately.
    def shade_column(col):
        finite=col.dropna().abs(); scale=max(float(finite.max()),1e-12) if len(finite) else 1.
        return ['background-color: #ffffff' if pd.isna(v) else f'background-color: rgba({"33,118,84" if v>=0 else "180,73,73"},{.08+.48*abs(v)/scale:.3f});color:#173345' for v in col]
    fmt='{:,.2f}' if kind=='Monthly P&L (USD)' else '{:+.2f}'
    st.dataframe(hist.style.apply(shade_column,axis=0).format(fmt,na_rep=''),use_container_width=True,height=580)
    st.caption('Green indicates positive values, red negative values; blanks are unavailable months. Color intensity is relative within each column. The first and last years are partial. Annual returns compound monthly returns; annual excess return is the difference of compounded annual returns, not the sum of monthly differences.')
    download(hist,'Export history CSV','groupax_history.csv','history_csv')
    ui.section_heading('Month-end records'); records=r['backtests'][portfolio]['ledger'][['NAV','Net return','Cost USD','Rebalance']].iloc[1:].sort_index(ascending=False)
    table(records,{'NAV':'${:,.2f}','Net return':'{:+.2%}','Cost USD':'${:,.2f}'})
    download(records,'Download month-end records','month_end_records.csv','month_records_csv')

elif page=='Factsheet':
    st.caption('Official strategy · USD 10,000 reference investment')
    oq=official['metrics'].loc[m.STRATEGY]; onav=official['nav']
    st.markdown('**Investment objective:** control equity-sector concentration within a disciplined 60/40 portfolio for a moderately conservative retail investor with a five-year horizon.')
    cards([('Initial investment','$10,000','USD','#172b4d'),('Fixed income / equity','60% / 40%','IEI and nine sector ETFs','#172b4d'),('Technology cap','20%','Of equity at rebalancing','#172b4d'),('Annualized return',f'{oq["Annualized average return"]:.2%}','Arithmetic average','#172b4d'),('Net CAGR',f'{oq["CAGR (net)"]:.2%}','Compounded','#172b4d'),('Annualized volatility',f'{oq["Annualized volatility"]:.2%}','Monthly observations','#172b4d')])
    show_chart(line_chart(onav,'Normalized wealth (start = 1)',height=340),'facts_nav')
    fields=['Annualized average return','Annualized volatility','Sharpe ratio','Alpha (annualized, vs SPY)','Beta (vs SPY)','Information ratio (vs primary)','CAGR (net)','Maximum drawdown (monthly)','Final value (USD)']
    table(official['metrics'][fields],metric_formats(fields))
    af,aw=d.allocation(official,onav.index[-1]); allocation_panel(af)
    st.write('Quarterly rebalancing; 20% XLK and 25% other sector caps; 10 bps per dollar bought or sold. Caps apply at scheduled rebalance dates only. Historical outcomes do not guarantee future performance.')
    sheet=d.factsheet(official,data_id,retrieved_at)
    st.download_button('Download official factsheet (printable HTML)',sheet.encode('utf-8'),'GroupAX_factsheet.html','text/html',key='factsheet')
    st.caption('Open the downloaded factsheet in a browser and choose Print / Save as PDF.')

elif page=='Risk Analytics':
    risk_tab_ui,concentration_tab,stress_tab=st.tabs(['Risk overview','Concentration','Stress & recovery'])
    with risk_tab_ui:
        ui.section_heading('Historical value at risk and expected shortfall')
        confidence_col,window_col=st.columns(2)
        with confidence_col:
            conf=st.radio('Confidence level',[.95,.99],format_func=lambda x:f'{x:.0%}',horizontal=True,key='risk_conf')
        with window_col:
            window=st.radio('Rolling estimation window (months)',[60,120],horizontal=True,key='risk_window')
        estimates={n:d.risk_estimates(r['returns'][n],conf) for n in r['returns']}
        risk_tab=pd.DataFrame(estimates,index=['Monthly VaR','Monthly ES','Tail observations']).T
        vr,es,count=estimates[m.STRATEGY]
        cards([('Historical monthly VaR',f'{vr:.2%}',f'{conf:.0%} confidence','#172b4d'),('Historical monthly ES',f'{es:.2%}',f'Mean loss of {count} tail observations','#172b4d'),('VaR at ending NAV',f'${vr*q["Final value (USD)"]:,.2f}','Illustrative one-month loss in USD','#172b4d')])
        table(risk_tab,{'Monthly VaR':'{:.2%}','Monthly ES':'{:.2%}','Tail observations':'{:.0f}'})
        vhist,ehist=d.risk_history(r,conf,window)
        show_chart(line_chart(vhist,f'Rolling {conf:.0%} monthly VaR',True,height=320),'risk_var_hist')
        show_chart(line_chart(ehist,f'Rolling {conf:.0%} monthly ES',True,height=320),'risk_es_hist')
        st.caption('Empirical quantile of monthly losses; ES is the mean of observations at or beyond that quantile. Rolling estimates use only the trailing observations through each month-end. Positive values represent losses; these are not daily or annualized risk measures. The 99% estimate is especially unstable with few tail observations.')
        download(risk_tab,'Export risk estimates','historical_risk.csv','risk_csv')
        st.divider()
        ui.section_heading('Drawdowns from historical peaks'); show_chart(line_chart(-r['drawdowns'],'Drawdown from high-water mark',True),'risk_dd')
        st.caption('Month-end drawdowns shown as negative losses. Intramonth losses can be larger.')
    with concentration_tab:
        ui.section_heading('Sector concentration')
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
        ui.section_heading('End-of-sample sector allocation'); final_w=pd.DataFrame({NAMES[n]:ww.iloc[-1].rename(m.SECTOR_NAMES) for n,ww in w.items()}); table(final_w,{c:'{:.2%}' for c in final_w})
    with stress_tab:
        ui.section_heading('Historical stress and recovery'); episode=st.selectbox('Choose an episode',list(a.STRESS_PERIODS),index=2)
        path,stress=a.episode_detail(r,episode); show_chart(line_chart(path,'Episode wealth (start = 1)',height=320),'episode_path')
        table(stress,{c:'{:.2%}' for c in stress if 'months' not in c}|{'Recovery months from trough':'{:.0f}'})
        st.caption('Local drawdown from the preceding local peak. Recovery is measured from the trough and can extend past the episode; N/A means unrecovered by sample end. Fixed historical dates; no universal protection is implied.')


elif page=='Investor Journey':
    ui.section_heading('A five-year investor’s historical experience'); show_chart(line_chart(five,'60-month compounded return',True),'five_rolling')
    table(r['five_table'],{c:'{:.2%}' for c in r['five_table']})
    st.caption(f'{len(five)} overlapping observations of the continuing portfolio, not independent trials. Later windows do not add a new entry fee.')
    win=(five[m.STRATEGY]>five[m.PRIMARY_BENCHMARK]+1e-12).mean(); st.write(f'The selected strategy exceeded passive 60/40 in {win:.2%} of observed five-year windows. This is historical frequency, not a probability forecast.')
    entry=st.selectbox('Explore a five-year window start',list(nav.index[:-60]),format_func=lambda x:x.strftime('%b %Y'),index=len(nav.index[:-60])-1)
    path,end=a.five_year_entry(r,entry); st.caption(f'{entry:%b %Y} to {end:%b %Y} · normalized continuing-portfolio values scaled to ${capital:,.0f}; not a fresh account with new trading fees.')
    c=st.columns(3)
    for i,n in enumerate(nav): c[i].metric(NAMES[n],f'${capital*path[n].iloc[-1]:,.0f}',f'{path[n].iloc[-1]-1:.2%}',delta_color='off')
    show_chart(line_chart(path*capital,'Illustrative wealth (USD)',height=340),'five_entry')
    download(five,'Download all five-year returns','five_year_returns.csv','five_csv')
    ui.section_heading('Export your historical scenario report')
    report=a.investment_report(r,original,returns,cap,cost,capital,data_id,retrieved_at)
    st.download_button('Download report (printable HTML)',report.encode('utf-8'),'GroupAX_scenario_report.html','text/html',key='report')
    st.caption('Open the downloaded report in a browser and choose Print / Save as PDF.')

elif page=='Trade Calculator':
    ui.section_heading('Historical rebalancing calculator')
    st.caption('Illustrative scaling of an actual historical quarter-end position using the selected scenario. This is not a new trading signal, a brokerage connection or a live order.')
    dates=led.index[led['Rebalance']]
    trade_date=st.selectbox('Historical quarter-end',list(dates[::-1]),format_func=lambda x:x.strftime('%d %b %Y'),key='trade_calc_date')
    historical_value=float(led.loc[trade_date,'Post-trade value']+led.loc[trade_date,'Cost USD'])
    notional=st.number_input('Illustrative pre-trade portfolio value (USD)',min_value=100.0,max_value=100000000.0,value=float(round(historical_value,2)),step=100.0,key=f'trade_notional_{trade_date:%Y%m}')
    calc=d.trade_calculator(r,trade_date,notional,cost)
    buys=calc['Trade (USD)'].clip(lower=0).sum(); sells=-calc['Trade (USD)'].clip(upper=0).sum(); fee=calc['Cost (USD)'].sum()
    cards([('Buys',f'${buys:,.2f}','Positive trades','#172b4d'),('Sells',f'${sells:,.2f}','Absolute value','#172b4d'),('Trading fees',f'${fee:,.2f}',f'{cost} bps on both legs','#172b4d'),('Post-trade invested value',f'${calc["After (USD)"].sum():,.2f}','Pre-trade value less fees','#172b4d')])
    f=go.Figure(go.Bar(x=calc['Trade (USD)'],y=calc.index,orientation='h',marker_color=[sign_color(x) for x in calc['Trade (USD)']]))
    show_chart(layout(f,height=340),'calculator_trades')
    table(calc,{c:('{:.2%}' if 'weight' in c else '${:,.2f}') for c in calc})
    st.caption('Trading fees apply to both buys and sells. The post-trade allocation restores 60/40 and the selected sector caps.')
    download(calc,'Export illustrative trades','groupax_trade_calculator.csv','trade_calc_csv')

else:
    view='Trade log & costs' if page=='Blotter' else st.radio('Research documentation', ['Methodology & sources','Data coverage'],horizontal=True,key='transparency_view')
    if view=='Trade log & costs':
        ui.section_heading('Implementation costs')
        cols=['Total trading costs (USD)','Annual cost drag (bps)','Annual gross traded fraction (excl. entry)','Cap-binding rebalances']
        table(metrics[cols],metric_formats(cols))
        st.caption('Every buy and sell, including entry fees. Cost drag is measured relative to a matched zero-explicit-cost run. Fund expenses are embedded in adjusted prices. Gross traded fraction counts both legs and excludes entry.')
        portfolio_filter,year_filter,etf_filter,side_filter=st.columns([1.6,1,1,1])
        with portfolio_filter:
            chosen=st.selectbox('Portfolio',list(NAMES),format_func=NAMES.get)
        trades=r['trades'].loc[r['trades']['Portfolio']==chosen].copy()
        with year_filter:
            yr=st.selectbox('Year',['All years']+sorted(trades['Date'].dt.year.unique().tolist(),reverse=True))
        if yr!='All years': trades=trades.loc[trades['Date'].dt.year==yr]
        with etf_filter:
            ticker=st.selectbox('ETF',['All ETFs']+sorted(trades['ETF'].unique().tolist()),key='blotter_etf')
        with side_filter:
            side=st.selectbox('Side',['All trades','BUY','SELL'],key='blotter_side')
        if ticker!='All ETFs': trades=trades.loc[trades['ETF']==ticker]
        if side!='All trades': trades=trades.loc[trades['Side']==side]
        cards([('Trades',str(len(trades)),'Filtered ledger','#172b4d'),('Gross traded',f'${trades["Trade USD"].abs().sum():,.2f}','Both buy and sell legs','#172b4d'),('Fees',f'${trades["Cost USD"].sum():,.2f}','Filtered trades only','#172b4d')])
        cols=['Date','ETF','Side','Trade USD','Cost USD','Pre-trade weight','Target weight','Reason']
        table(trades.sort_values('Date',ascending=False)[cols],{'Trade USD':'${:,.2f}','Cost USD':'${:,.2f}','Pre-trade weight':'{:.2%}','Target weight':'{:.2%}'},True)
        download(trades,'Download trade log','trade_log.csv','trade_csv')
    elif view=='Data coverage':
        ui.section_heading('Historical data coverage','Monthly inputs used by the portfolio and benchmark calculations.')
        c1,c2,c3=st.columns(3)
        c1.metric('Monthly price observations',str(len(prices)))
        c2.metric('Return months',str(len(returns)))
        c3.metric('Source ETFs',str(len(prices.columns)))
        coverage=pd.DataFrame({
            'Data set':['Adjusted ETF prices','Portfolio return sample','Monthly risk-free proxy'],
            'Start':[prices.index[0].strftime('%d %b %Y'),returns.index[0].strftime('%d %b %Y'),rf.index[0].strftime('%d %b %Y')],
            'End':[prices.index[-1].strftime('%d %b %Y'),returns.index[-1].strftime('%d %b %Y'),rf.index[-1].strftime('%d %b %Y')],
            'Frequency':['Monthly','Monthly','Monthly']})
        table(coverage,hide_index=True)
        st.caption('Source ETFs include IEI, the nine sector ETFs and SPY, which is used by the passive benchmark.')
        st.caption('Prices: Yahoo Finance adjusted monthly close. Risk-free proxy: prior-month FRED DGS3MO yield divided by 100 and 12.')
        st.caption('Retrieved '+pd.Timestamp(retrieved_at).strftime('%d %b %Y at %H:%M UTC'))
        download(prices,'Download monthly prices','price_panel.csv','prices_csv')
        download(rf.to_frame('Monthly risk-free proxy'),'Download risk-free series','risk_free.csv','rf_csv')
    else:
        ui.section_heading('The official investment mandate')
        st.write('Beginning, moderately conservative retail investor; five-year investment horizon; $10,000 initial capital; 60% IEI and 40% nine sector ETFs. At each quarter-end, cap XLK at 20% of equity and every other sector at 25%; redistribute excess proportionally and iteratively. Restore 60/40, charge 10 bps per dollar bought or sold and let weights drift between rebalances. New weights earn subsequent returns. No leverage or short selling.')
        ui.section_heading('Opening sector weights'); table(pd.DataFrame({'Market cap (USD bn)':m.sector_market_caps,'Initial equity weight':m.initial_equity_weights}),{'Market cap (USD bn)':'{:,.3f}','Initial equity weight':'{:.2%}'})
        st.write(research.SOURCE_VERIFICATION)
        st.markdown(f'**Historical source:** [{research.SEC_LABEL}]({research.SEC_URL}).')
        st.markdown('**Benchmarks:** passive 60% IEI / 40% SPY; 60% IEI / 40% same nine ETFs without caps. Same calendar and transaction costs in every comparison.')
        st.markdown('**Data:** [Yahoo Finance](https://finance.yahoo.com/) via yfinance; adjusted monthly prices. [FRED DGS3MO](https://fred.stlouisfed.org/series/DGS3MO); prior-month annual yield divided by 100 and 12. Fractional holdings, reinvested distributions, entry costs, no taxes or terminal liquidation.')
        ui.section_heading('Limitations and interpretation')
        for title,body in research.LIMITATIONS:
            st.markdown(f'**{title}.** {body}')

st.markdown('<footer class="ax-footer"><span>GroupAX · Investment research</span><span>Historical analysis · USD</span></footer>',unsafe_allow_html=True)


