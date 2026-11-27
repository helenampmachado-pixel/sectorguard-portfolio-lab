"""SectorGuard financial engine, extracted from the validated group Colab notebook.
Core functions are reproduced verbatim from notebook sections 3.2 to 3.4 and 4.2.
Source: 2270 Financial Modeling, Lecture 3 (weights/metrics), Lecture 4 (backtest/costs).
"""
import numpy as np
import pandas as pd

# Historical data window (end date is exclusive in yfinance)
DATA_START = '2007-01-01'
DATA_END = '2026-11-01'
FREQUENCY = '1mo'
PERIODS_PER_YEAR = 12

# Strategy parameters (from the group's prospectus draft)
INITIAL_CAPITAL = 10_000
BOND_WEIGHT = 0.60
EQUITY_WEIGHT = 0.40
TECH_CAP = 0.20
OTHER_CAP = 0.25
TRANSACTION_COST = 0.001  # 10 bps per dollar traded, one way
REBALANCE_MONTHS = (3, 6, 9, 12)

BOND = 'IEI'
EQUITY_BENCHMARK = 'SPY'
SECTORS = ['XLB', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLU', 'XLV', 'XLY']
TICKERS = [BOND] + SECTORS + [EQUITY_BENCHMARK]

# Historical Select Sector Index capitalizations (USD billions, rounded to 3 decimals).
# Source: Select Sector SPDR Trust, SEC Form 485BPOS, filed 26 Jan 2007,
# Statement of Additional Information, pp. 5 to 11; data as of 31 Dec 2006.
WEIGHT_REFERENCE_DATE = pd.Timestamp('2006-12-31')
WEIGHT_PUBLICATION_DATE = pd.Timestamp('2007-01-26')
INITIAL_WEIGHT_DATE = pd.Timestamp('2007-01-31')  # allocation date, not source date

sector_market_caps = pd.Series({
    'XLB': 377.283,
    'XLE': 1249.930,
    'XLF': 2834.594,
    'XLI': 1379.987,
    'XLK': 2374.095,
    'XLP': 1178.002,
    'XLU': 452.348,
    'XLV': 1530.702,
    'XLY': 1352.161
}, name='Market capitalization (USD bn)').reindex(SECTORS)

initial_equity_weights = sector_market_caps / sector_market_caps.sum()
PRIMARY_BENCHMARK = '60/40 SPY benchmark'
SECONDARY_BENCHMARK = 'Uncapped sector benchmark'
STRATEGY = 'Capped strategy'
TECH_CAP_OPTIONS = (15, 20, 25, 30)
COST_OPTIONS = (0, 10, 20)
SECTOR_NAMES = {'XLB':'Materials','XLE':'Energy','XLF':'Financials','XLI':'Industrials',
                'XLK':'Technology','XLP':'Consumer Staples','XLU':'Utilities',
                'XLV':'Health Care','XLY':'Consumer Discretionary'}

def apply_sector_caps(equity_weights, caps):
    """Return proportional, capped equity-sleeve weights summing to 1."""
    w = equity_weights.astype(float).copy()
    caps = caps.reindex(w.index).astype(float)
    if (not np.isfinite(w).all() or (w < 0).any() or w.sum() <= 0
            or not np.isfinite(caps).all() or (caps <= 0).any()
            or (caps > 1).any() or caps.sum() < 1 - 1e-12):
        raise ValueError('Invalid weights or infeasible sector caps.')
    w = w / w.sum()
    # Keep capped sectors frozen while reallocating the excess.
    frozen = pd.Series(False, index=w.index)
    for _ in range(len(w)):
        breached = (w > caps + 1e-12) & ~frozen
        if not breached.any():
            break
        excess = (w[breached] - caps[breached]).sum()
        w.loc[breached] = caps[breached]
        frozen.loc[breached] = True
        eligible = ~frozen & (w < caps - 1e-12)
        if not eligible.any() or w.loc[eligible].sum() <= 0:
            raise ValueError('No positive eligible weights for proportional redistribution.')
        w.loc[eligible] += excess * w.loc[eligible] / w.loc[eligible].sum()
    assert np.isclose(w.sum(), 1) and (w >= 0).all()
    assert (w <= caps + 1e-10).all()
    return w

def target_weights(weights, equity_assets, bond_weight, caps=None):
    """Calculate new full-portfolio weights from current equity proportions."""
    equity = weights.loc[equity_assets]
    equity = equity / equity.sum()
    if caps is not None:
        equity = apply_sector_caps(equity, caps)
    target = pd.Series(0.0, index=weights.index)
    target.loc[BOND] = bond_weight
    target.loc[equity_assets] = (1 - bond_weight) * equity
    return target

def execute_trade(holdings, target, cost_rate, pre_trade_value=None):
    """Fully funded rebalance (or opening purchase), net of proportional fees."""
    value = holdings.sum() if pre_trade_value is None else float(pre_trade_value)
    if not 0 <= cost_rate < 0.1 or not np.isfinite(value) or value <= 0:
        raise ValueError('Invalid cost rate or portfolio value.')
    assert np.isclose(target.sum(), 1) and (target >= 0).all()
    net_value = value
    for _ in range(100):
        trades = target * net_value - holdings
        fee = cost_rate * trades.abs().sum()
        updated_value = value - fee
        if abs(updated_value - net_value) <= 1e-12 * value:
            net_value = updated_value
            break
        net_value = updated_value
    else:
        raise RuntimeError('Transaction cost calculation did not converge.')
    new_holdings = target * net_value
    trades = new_holdings - holdings
    fees = cost_rate * trades.abs()
    assert np.isclose(new_holdings.sum() + fees.sum(), value, rtol=1e-10, atol=1e-8)
    return new_holdings, trades, fees

def run_backtest(asset_returns, opening_weights, equity_assets, caps=None,
                 cost_rate=TRANSACTION_COST, bond_weight=BOND_WEIGHT,
                 rebalance_months=REBALANCE_MONTHS, start_date=INITIAL_WEIGHT_DATE,
                 initial_capital=INITIAL_CAPITAL):
    """Monthly, long-only portfolio backtest with price drift and scheduled trades."""
    asset_returns = asset_returns.loc[:, opening_weights.index].copy()
    start_date = pd.Timestamp(start_date)
    expected = pd.period_range(start_date.to_period('M') + 1,
                               periods=len(asset_returns), freq='M')
    if (len(asset_returns) == 0 or not asset_returns.index.to_period('M').equals(expected)
            or not np.isfinite(asset_returns.to_numpy()).all()
            or (asset_returns <= -1).any().any()):
        raise ValueError('Returns must be complete consecutive monthly observations after inception.')
    if not 0 <= bond_weight < 1 or initial_capital <= 0:
        raise ValueError('Invalid capital or bond weight.')
    assert np.isclose(opening_weights.sum(), 1) and (opening_weights >= 0).all()
    dates = pd.DatetimeIndex([start_date, *asset_returns.index], name='Date')
    weights = pd.DataFrame(index=dates, columns=opening_weights.index, dtype=float)
    pre_weights = weights.copy()
    records, trade_log = [], []

    # Record buys/sells and fees at actual trade dates, including entry.
    def record_trades(date, trades, fees, before, target, reason):
        equity_before = before.loc[equity_assets].sum()
        for ticker in trades.index:
            if abs(trades[ticker]) > 1e-8:
                trade_log.append({
                    'Date': date, 'ETF': ticker,
                    'Side': 'BUY' if trades[ticker] > 0 else 'SELL',
                    'Trade USD': trades[ticker], 'Cost USD': fees[ticker],
                    'Pre-trade weight': before[ticker], 'Target weight': target[ticker],
                    'Pre-trade equity weight': (before[ticker] / equity_before
                        if ticker in equity_assets and equity_before > 0 else np.nan),
                    'Target equity weight': (target[ticker] / (1 - bond_weight)
                        if ticker in equity_assets else np.nan),
                    'Reason': reason})

    # Opening purchases are paid for out of the initial capital.
    target = target_weights(opening_weights, equity_assets, bond_weight, caps)
    zero = pd.Series(0.0, index=opening_weights.index)
    holdings, trades, fees = execute_trade(zero, target, cost_rate, initial_capital)
    weights.loc[start_date] = holdings / holdings.sum()
    pre_weights.loc[start_date] = zero
    record_trades(start_date, trades, fees, zero, target, 'Initial allocation')
    records.append({'Date': start_date, 'NAV': initial_capital,
                    'Post-trade value': holdings.sum(), 'Gross return': np.nan,
                    'Net return': np.nan, 'Cost USD': fees.sum(),
                    'Traded USD': trades.abs().sum(), 'Trade fraction': trades.abs().sum()/initial_capital,
                    'Rebalance': False, 'Cap binding': False, 'Capped sectors': ''})
    previous_nav = initial_capital

    for date in asset_returns.index:
        # Lecture 3 §3.2: portfolio return = weights × returns.
        # Only positions already held before this month's return are used.
        beginning_weights = holdings / holdings.sum()
        gross_return = float(np.dot(beginning_weights, asset_returns.loc[date]))
        beginning_value = holdings.sum()
        holdings = holdings * (1 + asset_returns.loc[date])
        pre_trade_value = holdings.sum()
        assert np.isclose(pre_trade_value, beginning_value * (1 + gross_return))
        before = holdings / pre_trade_value
        pre_weights.loc[date] = before
        rebalancing = date.month in rebalance_months
        capped_sectors = []
        trades = fees = zero.copy()
        if rebalancing:
            target = target_weights(before, equity_assets, bond_weight, caps)
            reason = 'Quarter-end bond/equity reset'
            if caps is not None:
                drifted_equity = before.loc[equity_assets] / before.loc[equity_assets].sum()
                new_equity = target.loc[equity_assets] / (1 - bond_weight)
                capped_sectors = [s for s in equity_assets
                    if np.isclose(new_equity[s], caps[s], rtol=0, atol=1e-10)
                    and (drifted_equity[s] > caps[s] + 1e-10
                         or new_equity[s] > drifted_equity[s] + 1e-10)]
                if capped_sectors:
                    details = ', '.join(f'{s}: {drifted_equity[s]:.2%} → {new_equity[s]:.2%} '
                                        f'(cap {caps[s]*100:g}%)' for s in capped_sectors)
                    reason += '; sector cap/redistribution: ' + details
            holdings, trades, fees = execute_trade(holdings, target, cost_rate)
            record_trades(date, trades, fees, before, target, reason)
        value = holdings.sum()
        weights.loc[date] = holdings / value
        records.append({'Date': date, 'NAV': value, 'Post-trade value': value,
                        'Gross return': gross_return, 'Net return': value/previous_nav - 1,
                        'Cost USD': fees.sum(), 'Traded USD': trades.abs().sum(),
                        'Trade fraction': trades.abs().sum()/pre_trade_value,
                        'Rebalance': rebalancing, 'Cap binding': bool(capped_sectors),
                        'Capped sectors': ', '.join(capped_sectors)})
        previous_nav = value
    ledger = pd.DataFrame(records).set_index('Date')
    ledger['Cumulative performance'] = ledger['NAV'] / initial_capital
    trades = pd.DataFrame(trade_log)
    return {'ledger': ledger, 'weights': weights, 'pre_weights': pre_weights, 'trades': trades}

def performance_metrics(p, s, b, rf, periods=12):
    """Full-sample return/risk and mandate-based active metrics (decimal units)."""
    # Refuse silent index alignment or missing observations.
    for series in (p, s, b, rf):
        if (not series.index.equals(p.index) or not series.index.is_unique
                or not series.index.is_monotonic_increasing
                or not np.isfinite(series.to_numpy()).all()):
            raise ValueError('All return series must be finite and share the same ordered dates.')
    if len(p) < 2 or periods <= 0:
        raise ValueError('At least two returns and a positive annualization factor required.')

    # Lecture 3 §3.3: use excess returns rather than assuming rf = 0.
    p_ex = p - rf
    s_ex = s - rf
    beta = p_ex.cov(s_ex) / s_ex.var() if s_ex.std() > 1e-12 else np.nan
    alpha = p_ex.mean() - beta * s_ex.mean()

    # Lecture 3 §3.4: means × 12; volatility × sqrt(12).
    SR_monthly = p_ex.mean() / p_ex.std() if p_ex.std() > 1e-12 else np.nan
    SR_annualized = np.sqrt(periods) * SR_monthly
    tracking_error = p - b  # active return series, following lecture notation
    IR_monthly = (tracking_error.mean() / tracking_error.std()
                  if tracking_error.std() > 1e-12 else np.nan)
    IR_annualized = np.sqrt(periods) * IR_monthly

    return pd.Series({
        'Annualized average return': periods * p.mean(),
        'Annualized volatility': np.sqrt(periods) * p.std(),
        'Sharpe ratio': SR_annualized,
        'Alpha (annualized, vs SPY)': periods * alpha,
        'Beta (vs SPY)': beta,
        'Information ratio (vs primary)': IR_annualized,
        'Tracking error (annualized, vs primary)': np.sqrt(periods) * tracking_error.std()
    })

def episode_statistics(nav, start, end):
    # Include opening value before the first return month; use local running maximum.
    months = nav.index.to_period('M')
    mask = (months >= pd.Period(start, 'M') - 1) & (months <= pd.Period(end, 'M'))
    path = nav.loc[mask]
    assert len(path) == pd.Period(end, 'M').ordinal - pd.Period(start, 'M').ordinal + 2
    local = path / path.iloc[0]
    hwm = local.cummax()
    dd = (hwm - local) / hwm
    trough = dd.idxmax()
    peak = path.loc[:trough].max()
    if dd.max() <= 1e-12:
        recovery = 0
    else:
        recovered = nav.loc[trough:][nav.loc[trough:] >= peak * (1 - 1e-12)]
        recovery = (recovered.index[0].to_period('M').ordinal - trough.to_period('M').ordinal
                    if not recovered.empty else np.nan)
    return local.iloc[-1] - 1, dd.max(), recovery

# Data preparation: same request, calendar alignment and lagged FRED proxy as notebook §1.
def prepare_data(prices_raw, rf_daily):
    prices = prices_raw.copy()
    prices.index = pd.to_datetime(prices.index).tz_localize(None).to_period('M').to_timestamp(how='end').normalize()
    prices = prices.sort_index()
    expected = pd.period_range(pd.Timestamp(DATA_START).to_period('M'),
        (pd.Timestamp(DATA_END)-pd.Timedelta(days=1)).to_period('M'),freq='M').to_timestamp(how='end').normalize()
    if prices.index.has_duplicates or prices.columns.has_duplicates:
        raise ValueError('Duplicate months or tickers in the Yahoo Finance response.')
    if not set(TICKERS).issubset(prices.columns) or len(prices.index.difference(expected)):
        raise ValueError('Unexpected price data. Expected the complete 11-ETF universe and fixed dates.')
    prices = prices.reindex(index=expected, columns=TICKERS)
    prices.index.name = 'Date'
    if prices.isna().any().any() or not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError('Incomplete or invalid ETF prices; no observations were silently dropped.')
    returns = prices.pct_change(fill_method=None).iloc[1:]
    if not np.isfinite(returns.to_numpy()).all() or (returns <= -1).any().any():
        raise ValueError('Invalid monthly returns.')
    rf_daily = rf_daily.copy().sort_index()
    rf_daily.index = pd.to_datetime(rf_daily.index).tz_localize(None)
    if rf_daily.index.has_duplicates:
        raise ValueError('Duplicate FRED dates.')
    rf_yield = pd.to_numeric(rf_daily['DGS3MO'], errors='raise').dropna()
    rf_yield = rf_yield.groupby(rf_yield.index.to_period('M')).last()
    rf_yield.index = rf_yield.index.to_timestamp(how='end').normalize()
    rf_yield = rf_yield.reindex(prices.index)
    if rf_yield.isna().any() or not np.isfinite(rf_yield.to_numpy()).all():
        raise ValueError('Missing or invalid monthly Treasury yields.')
    risk_free = (rf_yield.shift(1) / 100 / PERIODS_PER_YEAR).reindex(returns.index)
    risk_free.name = 'RF'
    assert len(prices) == 238 and len(returns) == 237
    assert risk_free.index.equals(returns.index) and risk_free.notna().all()
    return prices, returns, risk_free


def load_market_data():
    import yfinance as yf
    raw = yf.download(TICKERS, start=DATA_START, end=DATA_END,
                      interval=FREQUENCY, auto_adjust=True, progress=False)
    if raw.empty or 'Close' not in raw.columns.get_level_values(0):
        raise RuntimeError('Yahoo Finance returned no usable adjusted closing prices.')
    fred_end = (pd.Timestamp(DATA_END)-pd.Timedelta(days=1)).strftime('%Y-%m-%d')
    url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd={DATA_START}&coed={fred_end}'
    rf_daily = pd.read_csv(url, index_col=0, parse_dates=True, na_values=['.'])
    return prepare_data(raw['Close'], rf_daily)


def portfolio_specs(tech_cap):
    caps = pd.Series(OTHER_CAP, index=SECTORS, dtype=float)
    caps.loc['XLK'] = tech_cap
    opening = pd.Series(0.0, index=TICKERS)
    opening.loc[BOND] = BOND_WEIGHT
    opening.loc[SECTORS] = EQUITY_WEIGHT * initial_equity_weights
    benchmark = pd.Series(0.0, index=TICKERS)
    benchmark.loc[BOND] = BOND_WEIGHT
    benchmark.loc[EQUITY_BENCHMARK] = EQUITY_WEIGHT
    return {STRATEGY: (opening, SECTORS, caps),
            PRIMARY_BENCHMARK: (benchmark, [EQUITY_BENCHMARK], None),
            SECONDARY_BENCHMARK: (opening.copy(), SECTORS, None)}


def run_scenario(returns, risk_free, cap_percent=20, cost_bps=10, capital=INITIAL_CAPITAL):
    """Recompute all three portfolios at selected cap and identical trading costs.
    Only presentation controls differ from the notebook; underlying engine is identical.
    """
    if not np.isfinite(cap_percent) or not min(TECH_CAP_OPTIONS) <= cap_percent <= max(TECH_CAP_OPTIONS):
        raise ValueError('Technology cap must be between 15% and 30% of equity.')
    if not np.isfinite(cost_bps) or not min(COST_OPTIONS) <= cost_bps <= max(COST_OPTIONS):
        raise ValueError('Trading cost must be between 0 and 20 bps per dollar traded.')
    if not np.isfinite(capital) or capital <= 0:
        raise ValueError('Initial investment must be positive.')
    if list(returns.columns) != TICKERS or not returns.index.equals(risk_free.index):
        raise ValueError('Returns and risk-free rate must match the notebook universe and dates.')
    if len(returns) != 237:
        raise ValueError('The app uses the same 237-month fixed sample as the notebook.')
    specs = portfolio_specs(cap_percent / 100)
    backtests = {}; gross_backtests = {}
    for name, (opening, assets, caps) in specs.items():
        backtests[name] = run_backtest(returns, opening, assets, caps,
                    cost_rate=cost_bps/10_000, initial_capital=capital)
        gross_backtests[name] = backtests[name] if cost_bps == 0 else run_backtest(
                    returns, opening, assets, caps, cost_rate=0, initial_capital=capital)
    p = pd.DataFrame({name: bt['ledger']['Net return'].iloc[1:] for name,bt in backtests.items()})
    nav = pd.DataFrame({name: bt['ledger']['Cumulative performance'] for name,bt in backtests.items()})
    gross_nav = pd.DataFrame({name: bt['ledger']['Cumulative performance'] for name,bt in gross_backtests.items()})
    dd = (nav.cummax() - nav) / nav.cummax()
    years = len(p)/PERIODS_PER_YEAR
    metrics = pd.DataFrame({name: performance_metrics(p[name], returns[EQUITY_BENCHMARK],
                    p[PRIMARY_BENCHMARK], risk_free, PERIODS_PER_YEAR) for name in p}).T
    metrics['CAGR (net)'] = nav.iloc[-1]**(1/years)-1
    metrics['Maximum drawdown (monthly)'] = dd.max()
    metrics['Final value (USD)'] = capital*nav.iloc[-1]
    metrics['CAGR (zero explicit trading costs)'] = gross_nav.iloc[-1]**(1/years)-1
    metrics['Annual cost drag (bps)'] = 10_000*(metrics['CAGR (zero explicit trading costs)']-metrics['CAGR (net)'])
    metrics['Total trading costs (USD)'] = pd.Series({n:b['ledger']['Cost USD'].sum() for n,b in backtests.items()})
    metrics['Annual gross traded fraction (excl. entry)'] = pd.Series({n:b['ledger']['Trade fraction'].iloc[1:].sum()/years for n,b in backtests.items()})
    metrics['Cap-binding rebalances'] = pd.Series({n:int(b['ledger']['Cap binding'].sum()) for n,b in backtests.items()})
    five = (nav/nav.shift(60)-1).dropna()
    five_table = pd.DataFrame({'Worst five-year return':five.min(),'Median five-year return':five.median(),
          'Best five-year return':five.max(),'Negative five-year windows':(five<0).mean(),
          'Worst annualized five-year return':((1+five)**.2-1).min()})
    annual = (1+p).groupby(p.index.year).prod()-1
    weights = {n:b['weights'][SECTORS].div(b['weights'][SECTORS].sum(axis=1),axis=0)
                   for n,b in backtests.items() if n != PRIMARY_BENCHMARK}
    hhi = pd.DataFrame({n:(w**2).sum(axis=1) for n,w in weights.items()})
    effective = 1/hhi
    trades = pd.concat([b['trades'].assign(Portfolio=n) for n,b in backtests.items()],ignore_index=True)
    trades = trades.sort_values(['Date','Portfolio','ETF']).reset_index(drop=True)
    episodes = {'GFC (Nov 2007 to Mar 2009)':('2007-11','2009-03'),
                'COVID shock (Feb to Mar 2020)':('2020-02','2020-03'),
                'Rate shock (2022)':('2022-01','2022-12'),
                'Tech-led rally (2023 to 2025)':('2023-01','2025-12')}
    stress = pd.DataFrame({n:{e:episode_statistics(nav[n],*period)[0] for e,period in episodes.items()} for n in nav})
    # Assertions from the notebook, run for every user-selected scenario.
    assert np.allclose(nav.iloc[0],1) and len(five)==178
    for name,bt in backtests.items():
        w,l = bt['weights'],bt['ledger']
        assert np.allclose(w.sum(axis=1),1) and (w>=-1e-12).all().all()
        assert np.allclose(l['Cost USD'],cost_bps/10_000*l['Traded USD'])
        assert np.allclose((1+p[name]).cumprod(),nav[name].iloc[1:])
        assert np.allclose((w.shift(1).loc[returns.index]*returns).sum(axis=1),l['Gross return'].iloc[1:])
        dates = l.index[l['Rebalance']].insert(0,INITIAL_WEIGHT_DATE)
        assert np.allclose(w.loc[dates,BOND], BOND_WEIGHT)
        if name == STRATEGY:
            assert (w.loc[dates,SECTORS].div(EQUITY_WEIGHT) <= specs[name][2]+1e-10).all().all()
    return dict(backtests=backtests, metrics=metrics, nav=nav, gross_nav=gross_nav, drawdowns=dd,
                returns=p,five=five,five_table=five_table,annual=annual,weights=weights,hhi=hhi,
                effective=effective,trades=trades,stress=stress)

