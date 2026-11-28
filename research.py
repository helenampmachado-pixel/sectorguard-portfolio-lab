"""Shared methodology and interpretation for the app and its exported reports."""
from html import escape
import model as m

SEC_URL = 'https://www.sec.gov/Archives/edgar/data/1064641/000095013507000351/b63430rle485bpos.txt'
SEC_LABEL = 'Select Sector SPDR Trust, Form 485BPOS, filed 26 January 2007, SAI pp. 5 to 11'
SOURCE_VERIFICATION = (
    'Opening equity proportions use the 31 December 2006 sector capitalizations, '
    'published on 26 January 2007 before the 31 January 2007 allocation. '
    'Source verification completed on 28 November 2026 includes the Technology index '
    'capitalization of USD 2,374,095,224,190 on SAI p. 10, rounded to 2,374.095 billion '
    'in the model. These are capitalization-based proxies, not exact float-adjusted '
    'S&P 500 sector weights at inception.'
)

LIMITATIONS = (
    ('Look-ahead and retrospective selection',
     'Opening inputs were publicly available before allocation. New weights earn subsequent '
     'monthly returns. The strategy and ETF universe were chosen retrospectively, however; '
     'the present-day technology-concentration rationale was not a documented 2007 decision. '
     'This is a historical evaluation, not an out-of-sample validation. Sensitivity results '
     'describe fixed scenarios and do not select the best historical parameters.'),
    ('Survivorship bias',
     'Historical ETF returns reflect the funds and their changing holdings over time; the '
     'backtest does not reconstruct past stock portfolios using today\'s constituents. '
     'Nevertheless, the selected ETFs are funds that survived to the end of the sample. '
     'Their historical availability alone does not eliminate selection or survivorship bias. '
     'The size of any resulting bias has not been estimated.'),
    ('Sample representativeness',
     'January 2007 to October 2026 is one common-data sample of US assets in USD, with '
     '237 monthly returns from February 2007. It excludes earlier regimes such as the '
     'dot-com decline and cannot represent every future combination of rates, inflation '
     'and equity valuations. Sector classifications changed, so the nine ETFs do not '
     'perfectly replicate SPY. The uncapped-sector benchmark is the closer comparison '
     'for the effect of the caps.'),
    ('Execution and implementation',
     'Quarter-end targets are filled at the observed close, an execution approximation. '
     'Caps and the 60/40 target apply at rebalancing; weights drift between trades. '
     'Monthly observations can miss deeper intramonth losses. The fixed 10 bps official '
     'cost covers each dollar bought or sold, including entry, but does not model varying '
     'spreads, market impact or liquidity. Fractional holdings and reinvested distributions '
     'are assumed. Fund expenses are embedded in adjusted prices; taxes and a terminal '
     'sale are excluded.'),
    ('Interpretation and investor risk',
     'Overlapping five-year windows share observations and are not independent forecasts. '
     'Positive historical windows do not imply capital protection or zero future loss risk. '
     'Lower sector concentration does not guarantee lower drawdown or better returns. '
     'Values are nominal USD; inflation and EUR/USD changes can alter purchasing power. '
     'Equity and Treasury interest-rate risks remain, and data providers may revise '
     'historical series.'),
)

COMPACT_LIMITATIONS = (
    'Historical inputs and lagged accounting control data look-ahead. The rules and '
    'surviving ETF universe were selected retrospectively, so hindsight, selection '
    'and survivorship concerns remain. '
    'The 2007 to 2026 US/USD sample is a single historical path and excludes earlier '
    'regimes. Changing sector classifications prevent exact SPY replication. Same-close '
    'execution, fixed trading costs and monthly risk measures are approximations. Caps '
    'apply only at rebalancing. No taxes or terminal sale are modeled. Overlapping '
    'five-year windows are not independent forecasts. Equity, interest-rate, inflation '
    'and currency risks remain; lower concentration does not guarantee higher returns '
    'or capital protection.'
)


def limitations_html():
    return ''.join(f'<p><strong>{escape(title)}.</strong> {escape(body)}</p>'
                   for title, body in LIMITATIONS)


def historical_summary(result):
    """Describe the actual selected result, without assuming which portfolio wins."""
    metrics = result['metrics']
    s = metrics.loc[m.STRATEGY]
    b = metrics.loc[m.PRIMARY_BENCHMARK]
    u = metrics.loc[m.SECONDARY_BENCHMARK]
    nav = result['nav']
    dates = f'{nav.index[0]:%d %b %Y} to {nav.index[-1]:%d %b %Y}'
    performance = (
        f'Across the full historical sample ({dates}), GroupAX has a net CAGR of '
        f'{s["CAGR (net)"]:.2%}, versus {b["CAGR (net)"]:.2%} for passive 60/40 '
        f'and {u["CAGR (net)"]:.2%} for uncapped sectors. The corresponding Sharpe '
        f'ratios are {s["Sharpe ratio"]:.3f}, {b["Sharpe ratio"]:.3f} and '
        f'{u["Sharpe ratio"]:.3f}. These describe the growth and excess-return '
        'efficiency of the same net return series.'
    )
    risk = (
        f'Annualized volatility is {s["Annualized volatility"]:.2%} for GroupAX, '
        f'{b["Annualized volatility"]:.2%} for passive 60/40 and '
        f'{u["Annualized volatility"]:.2%} for uncapped sectors. Maximum month-end '
        f'drawdowns are {s["Maximum drawdown (monthly)"]:.2%}, '
        f'{b["Maximum drawdown (monthly)"]:.2%} and '
        f'{u["Maximum drawdown (monthly)"]:.2%}, respectively. Concentration '
        'control should therefore be assessed separately from realized loss protection.'
    )
    hhi = result['hhi']
    lower = (hhi[m.STRATEGY] < hhi[m.SECONDARY_BENCHMARK] - 1e-12).mean()
    concentration = (
        f'Mean equity-sector HHI is {hhi[m.STRATEGY].mean():.4f} for GroupAX '
        f'and {hhi[m.SECONDARY_BENCHMARK].mean():.4f} for uncapped sectors. '
        f'GroupAX has strictly lower HHI at {lower:.2%} of observed month-ends. '
        'HHI measures allocation concentration, not correlations or individual-stock '
        'concentration. The uncapped portfolio shares the same sector universe; '
        'differences against SPY also reflect the equity implementation.'
    )
    p_cagr, p_sharpe = s['CAGR (net)'], s['Sharpe ratio']
    if p_cagr < min(b['CAGR (net)'], u['CAGR (net)']) and p_sharpe < min(b['Sharpe ratio'], u['Sharpe ratio']):
        outcome = ('In this sample, GroupAX has lower compounded growth and a lower Sharpe '
                   'ratio than both benchmarks. Its case rests on the stated concentration '
                   'constraint and the investor\'s preferences, rather than a claim of '
                   'superior historical performance.')
    else:
        outcome = ('The results quantify the selected concentration rule\'s trade-offs '
                   'against the two benchmarks. The ordering can change across periods '
                   'and assumptions; it does not establish persistent outperformance.')
    investor = (outcome + ' A five-year investor remains exposed to losses. Historical '
                'window frequencies are descriptions of this sample, not probabilities '
                'of future outcomes or a capital guarantee.')
    return (('Growth and efficiency', performance), ('Risk and loss experience', risk),
            ('Concentration', concentration), ('Investor interpretation', investor))


def summary_html(result):
    return ''.join(f'<p><strong>{escape(title)}.</strong> {escape(body)}</p>'
                   for title, body in historical_summary(result))
