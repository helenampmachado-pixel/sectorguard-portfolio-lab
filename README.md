# GroupAX | Investment Workspace

This project was developed by Group AX for the Financial Modeling course at Nova SBE. We wanted to understand whether limiting exposure to individual equity sectors makes sense for a retail investor who is starting to invest, has a five-year investment horizon and prefers a relatively conservative portfolio.

Our app allows investors to explore the strategy, compare it with two benchmarks and see how changes in the assumptions affect the historical results.

[Open the Streamlit app](https://groupax.streamlit.app/)

## Investment strategy

We allocate 60% of the portfolio to US Treasury bonds through IEI and 40% to nine Select Sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV and XLY). Within the equity allocation, we cap technology at 20% and each other sector at 25%. Any excess weight is redistributed proportionally among the sectors that are still below their limits.

We rebalance at the end of each quarter. Between rebalancing dates, the weights move with market prices and may exceed their caps. Our base case starts with USD 10,000 and assumes a transaction cost of 10 basis points on the value of each purchase or sale.

We compare the strategy with two portfolios:

- A passive portfolio with 60% IEI and 40% SPY.
- A portfolio with the same nine sector ETFs and bond allocation as our strategy, without sector caps.

Both benchmarks use the same quarterly rebalancing schedule and transaction cost assumptions. The second benchmark helps us distinguish the effect of the caps from the effect of using nine sector ETFs instead of SPY.

## Interactive application

The simulator lets users change three assumptions while keeping the rest of the strategy fixed.

| Assumption | Base case | Available range |
| --- | ---: | ---: |
| Technology cap (share of equities) | 20% | 15% to 30% |
| Transaction cost per dollar traded | 10 bps | 0 to 20 bps |
| Initial investment | USD 10,000 | USD 1,000 to 1,000,000 |

The portfolio and benchmark results are recalculated when these inputs change. The historical period selector shows a portion of the existing portfolio history, rather than starting a new investment on the selected date. The factsheet always reports the base case.

| Page | Content |
| --- | --- |
| Portfolio | Portfolio value, asset weights and benchmark comparison |
| Performance | Returns, performance metrics and attribution |
| History | Monthly and annual returns, profit and loss, and month-end records |
| Factsheet | Base-case assumptions and results |
| Risk Analytics | Drawdowns, concentration, VaR, expected shortfall and stress periods |
| Strategy Lab | Rebalancing history and sensitivity to the caps and transaction costs |
| Investor Journey | Results across 178 rolling five-year windows |
| Trade Calculator | Historical rebalancing trades scaled to an investment amount |
| Blotter | Purchases, sales and transaction fees |
| Methodology | Portfolio rules, data sources and limitations |

## Repository structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit application |
| `model.py` | Data preparation, portfolio rules and backtesting functions |
| `analytics.py` | Attribution, rebalancing analysis and scenario reports |
| `dashboard.py` | Historical period analysis, risk measures and trade calculations |
| `research.py` | Methodology and interpretation of the results |
| `presentation.py` | Layout and chart formatting |
| `requirements.txt` | Python dependencies |
| `test_model.py`, `test_analytics.py`, `test_dashboard.py` | Tests using synthetic data |
| `verify_live.py` | Comparison with historical notebook checkpoints |
| `.streamlit/config.toml` | Streamlit theme |

## How to run the application

The app runs on Python 3.12. To run it locally, clone this repository and install its dependencies:

```bash
git clone https://github.com/helenampmachado-pixel/sectorguard-portfolio-lab.git
cd sectorguard-portfolio-lab
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On Windows, use `.venv\Scripts\activate` instead of `source .venv/bin/activate`. An internet connection is needed to retrieve the market data. No API key is required.

## Model validation

The app uses the same core backtesting functions as our Python notebook, including the sector caps, target weights, transaction cost calculation and performance metrics.

On 28 November 2026, the app and the notebook calculations were compared using the same set of historical prices, returns and risk-free rates. All 26 DataFrame comparisons passed, including portfolio weights, trades, net asset values, returns and performance measures. The [validation record](validation/2026-11-28/README.md) contains the data snapshot and the detailed evidence. Independently downloaded data produced final portfolio values that differed by one cent, even though the two implementations agreed exactly when given identical inputs.

The archived app results can be reproduced without downloading new data:

```bash
python validation/2026-11-28/reproduce.py
```

The following tests use synthetic data to check the model and the additional calculations. They do not require internet access:

```bash
python test_model.py
python test_analytics.py
python test_dashboard.py
```

The `python verify_live.py` command retrieves live API data and checks 45 rounded historical metrics against the notebook checkpoints. The reference values come from the saved historical runs and can differ slightly after data provider revisions.

The Monte Carlo analysis is part of the notebook. The Streamlit app focuses on the historical backtest and the sensitivity of its results to changes in the investment assumptions.

ChatGPT was used to assist with app development, testing and documentation. The validation above describes the checks performed on the implementation.

## Data sources and limitations

We use monthly adjusted ETF prices from Yahoo Finance (through `yfinance`) and US three-month Treasury yields from FRED (DGS3MO). The sample runs from January 2007 to October 2026, with 238 monthly price observations and 237 monthly returns. The initial equity weights use sector capitalisations as of 31 December 2006 from the [SEC filing published on 26 January 2007](https://www.sec.gov/Archives/edgar/data/1064641/000095013507000351/b63430rle485bpos.txt). The live app retrieves the data from the APIs; the archived validation snapshot is not used as a fallback.

The backtest assumes trading at month-end closing prices, with transaction costs included and taxes excluded. ETF expenses are reflected in the adjusted prices. We do not account for a final liquidation trade. The nine equity ETFs do not replicate the S&P 500 exactly, and the choice of sectors and caps was made retrospectively. Sector classifications have also changed over time.

Historical five-year windows overlap, and a single historical sample cannot establish how the strategy will perform in the future. The portfolio remains exposed to equity, interest-rate and currency risk. Limiting the technology weight can reduce concentration, but it can also reduce returns when technology outperforms.

This application is for academic purposes and does not provide personal investment advice.
