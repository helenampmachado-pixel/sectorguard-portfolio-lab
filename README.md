# GroupAX | Investment Workspace

Interactive investor prospectus for 2270 Financial Modeling. The app is an educational historical backtest, not personal investment advice.

## Professional interface, version 4.0

The presentation uses a navy sidebar, a light workspace, consistent chart colors, and responsive investment panels. The portfolio overview places the portfolio value and four core indicators above a growth chart and an allocation panel. Its period selector changes the visible portion of the continuing portfolio; it does not rerun or reset the investment strategy. Month-end holdings can be inspected and exported as CSV.

Performance is organized into Returns, Attribution, and Full analytics. Risk is organized into Risk overview, Concentration, and Stress & recovery. Existing scenarios, historical trade tools, reports, source disclosures, and data validation remain available. The official factsheet always identifies the official case, including when a what-if scenario is selected elsewhere.

This release changes presentation only. The financial engine, analytical helpers, market-data sources, historical sample, and official investment rules are unchanged. The original Google Colab notebook is not edited by this release.

## Interface copy

Public pages and downloadable reports use investor-facing copy. Developer checkpoint comparisons, submission reminders, AI authoring notes and raw exception details are not shown in the interface. The offline `verify_live.py` script, underlying model assertions, source limitations and developer documentation remain available. Loading failures show a concise message and retry control, while diagnostic details are written to server logs.

## What the app does

The official strategy is permanently identified in the sidebar: 60% IEI / 40% nine Select Sector SPDR ETFs, 20% XLK cap, 25% other-sector caps, quarter-end rebalancing, 10 bps per dollar traded, $10,000 initial capital, five-year investor horizon. The original notebook is unchanged.

The open What-if simulator appears below the page header. Users can type an XLK cap from 15% to 30% and explicit trading costs from 0 to 20 bps, both to two decimal places, plus an investment amount from $1,000 to $1,000,000. Results update automatically and custom inputs are labelled as a simulation. The asset allocation, ETF universe, other-sector caps, quarterly rebalancing and historical sample remain fixed. The official reference is retained and Reset to official inputs restores 20%, 10 bps and $10,000. Both benchmarks use the same trading costs as the scenario. The separate sensitivity dashboard retains its original preset grid and varies one parameter at a time at $10,000. The factsheet always uses official inputs, with a direct Open Overview button to return to the simulator. Trade descriptions retain decimal precision for custom caps; the backtest calculations are unchanged.

| Page | Functions |
|---|---|
| Portfolio | Responsive KPIs, actual allocation vs target, ETF holdings and benchmark curves |
| Performance | Historical period selector, Brinson-Fachler, position contribution, full-sample metrics and attribution |
| History | Monthly return, dollar P&L, annual return and active-return heatmaps, month-end records |
| Factsheet | Official mandate, key metrics and printable factsheet |
| Risk Analytics | Monthly VaR / ES, rolling risk, drawdown, concentration and stress episodes |
| Strategy Lab | Historical rebalancing, official vs scenario, cap and cost sensitivities |
| Investor Journey | All 178 rolling five-year windows and printable scenario report |
| Trade Calculator | Historical quarter-end trades scaled to an entered notional |
| Blotter | Trade log, fees and filters by year, ETF and trade side |
| Methodology | Investment mandate, sources, limitations and monthly data coverage |

The live app downloads monthly adjusted prices from Yahoo Finance and rates from FRED for the original fixed sample (Jan 2007 to Oct 2026; 238 price observations, 237 returns). Missing/invalid data cause a clear error, with no fabricated fallback. The separate developer validation script checks the original $10,000 base case; scenario comparisons in the app show the official rule at the same entered capital to isolate the effect of other parameters. A report can be saved as PDF by opening the downloaded HTML and choosing Print. No credentials or private documents are included.

## Files

| File | Purpose |
|---|---|
| `app.py` | Ten-page Streamlit interface |
| `presentation.py` | Shared visual system, page headers, KPI cards and chart styling; no investment logic |
| `dashboard.py` | App-only historical periods, risk, Brinson, positions, trade calculator and factsheet |
| `test_dashboard.py` | Offline validation of v3 supplementary calculations |
| `analytics.py` | App-only attribution, rebalancing detail, scenario summaries, fingerprint, checkpoint audit and HTML reports |
| `model.py` | Data preparation, core backtest functions from the validated notebook, scenario wrapper |
| `requirements.txt` | Python dependencies (target Python 3.12) |
| `test_model.py` | Offline deterministic synthetic-data validation |
| `test_analytics.py` | Offline rebalancing, attribution, stress, rolling window and report checks |
| `verify_live.py` | Live API review of 45 rounded Colab metric checkpoints |
| `.streamlit/config.toml` | Theme configuration |

## Run locally

Use Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
python -m pip install -r requirements.txt
python test_model.py
python test_analytics.py
python test_dashboard.py
python verify_live.py
streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead. The tests use synthetic data only and do not require network access. `python verify_live.py` requires live API access and checks 45 rounded saved historical base-case metric checkpoints. The app itself always uses the real API data, not the test inputs or checkpoints.

## Publish on Streamlit Community Cloud

1. Create a GitHub repository (suggested name `sectorguard-portfolio-lab`). The graders must be able to access the source; a public repository is the simplest option if the group agrees. Do not commit credentials, personal documents or unpublished class materials.
2. Upload the contents of this directory to the repository root, including `.streamlit/config.toml`. The repository must contain `app.py`, `model.py`, `analytics.py`, `dashboard.py`, `requirements.txt` and this README.
3. Sign into [Streamlit Community Cloud](https://share.streamlit.io/) using GitHub. Create a new app from your existing repository. Select the repository, its `main` branch (or actual branch name) and `app.py` as entrypoint. In advanced settings select Python 3.12. Authorize the repository if prompted.
4. Deploy. Open the deployed URL; check for data errors. Verify that the default scenario matches a fresh execution of the notebook, and change the technology cap and trading cost inputs to check that the curves and metrics recalculate. Try the reset button, all ten pages, the three Strategy Lab subviews and both Methodology subviews, the historical date selectors and exports. Check mobile layout. Verify the deployed app and repository URLs in a signed-out browser or with the graders' intended access.
5. Put the actual deployed URL and GitHub repository URL in both the prospectus and the notebook. Do not submit placeholders. See the [official deployment documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## Verification and caveats

The five core functions `apply_sector_caps`, `target_weights`, `execute_trade`, `run_backtest`, and `performance_metrics` were copied directly from the validated Colab notebook. `episode_statistics` is also reused. The app's wrapper uses the same annualization, monthly net returns, matched-cost benchmarks and rolling NAV ratios. The tests cover complete data, missing data, 15% inception cap, fee ordering, fixed benchmark paths when only the cap changes, and combined scenarios. No strategy optimization is performed.

Historical checkpoint from the saved Colab run (rounded, default inputs): capped / passive / uncapped net CAGR 6.15% / 6.35% / 6.47%, final value $32,523.22 / $33,717.99 / $34,505.27. These are checks, not replacement data. Live provider revisions may change the exact values. If the check fails, reconcile the notebook and app on the same downloaded data before submission. Version 2 validation (previous release): the six financial functions were compared via Python AST against the actual notebook and are identical. Offline deterministic tests passed for the core engine and new analytics, including all 79 scheduled rebalances and 178 five-year entry dates in three synthetic scenarios. All ten page/subpage paths ran against a minimal Streamlit test double; 16 Plotly figures serialized and 11 download payloads were produced. This is not a test of actual Streamlit rendering, widget lifecycle, mobile layout or live API access. The pinned Streamlit/yfinance dependencies could not be installed in the development environment. Run the real app, verify the live checkpoints and confirm both publication links before submission. No changes were made to the original notebook or strategy.

All backtest limitations remain: month-end sampling, assumed same-close execution, overlapping rolling windows, hindsight in choosing the historical universe and rationale, omission of newer sectors, interest-rate and currency risk, no taxes and no terminal liquidation. Opening weights use the SEC filing dated 26 Jan 2007 (31 Dec 2006 sector capitalizations); the technology capitalization is still awaiting independent source verification. ETF expenses remain embedded in adjusted prices.

AI disclosure: ChatGPT assisted with adapting the group's existing Python implementation into a Streamlit app, designing the user interface, implementing scenario wrappers, analytics, reports, tests and deployment instructions. The group must understand the code, independently review the inputs, verify live results and disclose the actual tools and checks in the final prospectus. The instructor's assignment requires prior consultation for strategy generation or complete solutions. The base strategy was specified by the group and is unchanged.


## GroupAX v3.0 interface and additional analytics

The underlying `model.py` is byte-identical to the preceding published app. The official strategy, original notebook, data window and benchmarks remain unchanged. New functionality is limited to the Streamlit app.

- Portfolio: responsive summary cards, selected historical month-end weights versus 60/40 target and ETF holdings.
- Performance: 1M, YTD, 1Y, 3Y, 5Y and inception, optional historical end month, normalized wealth from 1, exact position P&L and linked monthly two-sleeve Brinson-Fachler effects. Full-sample analytics from v2 are retained.
- History: monthly returns, dollar P&L, annual returns, active return heatmap and closing records. Partial years are not annualized.
- Factsheet: official strategy only, downloadable print-ready HTML.
- Risk Analytics: empirical monthly VaR and expected shortfall at 95% / 99%, rolling 60/120 month estimates; few tail observations at 99%, no assumed daily horizon or new risk limits.
- Strategy Lab and Investor Journey: all existing scenario and historical five-year analysis retained.
- Trade Calculator: scales actual historical pre-trade weights and targets at quarter-end through the unchanged fee solver. Not live trading.
- Blotter: filters by year, ETF and side, exportable ledger.
- Methodology: investment rules, sources, limitations and monthly data coverage.

### Supplementary calculation conventions

`dashboard.py` adds presentation calculations only. Brinson-Fachler uses beginning-month weights, allocation = (wp - wb) * (rb - gross benchmark return), selection = wb * (rp - rb), interaction = (wp - wb) * (rp - rb). Fees and initial funding effects are the difference of net-minus-gross portfolio and benchmark returns. Monthly active effects are linked with prior portfolio wealth times subsequent benchmark wealth so their sum exactly matches the compounded net active return. Position P&L is based on actual beginning positions and explicit fees, divided by opening NAV for bps. The history heatmap uses observed monthly returns and P&L, not placeholder data; missing observations are blank. The factsheet always uses the original $10,000 case. The visual design is inspired by an investment dashboard, not a representation of live fund holdings.

Run `python test_dashboard.py` in addition to `python test_model.py` and `python test_analytics.py`. These offline tests use synthetic data solely for verification. A fresh Streamlit session with actual API inputs and visual mobile review are required for deployment validation.

Version 3 offline verification: three deterministic scenarios, 714 allocation checks, 72 period and position contribution checks, 144 linked Brinson reconciliations, 36 history grids, full and rolling VaR/ES and 237 trade-calculator checks. A minimal Streamlit test double exercised 20 page/control combinations, generated 33 Plotly figures, 43 tables and 30 download payloads. This does not establish actual Streamlit rendering, mobile appearance, or real-data reconciliation.

