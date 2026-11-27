# SectorGuard | Portfolio Lab

Interactive investor prospectus for 2270 Financial Modeling. The app is an educational historical backtest, not personal investment advice.

## What the app does

The official strategy is permanently identified in the sidebar: 60% IEI / 40% nine Select Sector SPDR ETFs, 20% XLK cap, 25% other-sector caps, quarter-end rebalancing, 10 bps per dollar traded, $10,000 initial capital, five-year investor horizon. The original notebook is unchanged.

Only in the app, users may explore a 15%, 20%, 25% or 30% XLK cap, 0, 10 or 20 bps explicit trading costs, and their entered investment amount. These are clearly labelled what-if scenarios. The asset allocation, ETF universe, other-sector caps, quarterly rebalancing and historical sample remain fixed. The official reference is retained and the reset button restores the original parameters. Both benchmarks use the same trading costs as the scenario. The separate sensitivity dashboard varies one parameter at a time at $10,000, as in the group draft.

| Page | Functions |
|---|---|
| Overview | Investor-friendly KPIs, benchmark wealth, concentration and five-year summary, official rule comparison |
| Strategy Lab | Actual historical quarter-end pre/post allocations and trades, base vs selected scenario, four cap / three fee sensitivities and risk and return chart |
| Performance | Required metrics, annual returns, additive return attribution waterfall, dollar P&L reconciliation |
| Risk & Diversification | Drawdown, XLK exposure, HHI, effective sectors, stress episode selector and recovery table |
| Investor Journey | All 178 rolling five-year windows, actual historical entry-date selector, printable HTML report |
| Transparency | Trade log and fees, 45 rounded Colab checkpoint comparisons, data fingerprint, methodology, references and AI disclosure |

The live app downloads monthly adjusted prices from Yahoo Finance and rates from FRED for the original fixed sample (Jan 2007 to Oct 2026; 238 price observations, 237 returns). Missing/invalid data cause a clear error, with no fabricated fallback. The audit always runs the original $10,000 base case; scenario comparisons show the official rule at the same entered capital to isolate the effect of other parameters. A report can be saved as PDF by opening the downloaded HTML and choosing Print. No credentials or private documents are included.

## Files

| File | Purpose |
|---|---|
| `app.py` | Six-page Streamlit interface |
| `analytics.py` | App-only attribution, rebalancing detail, scenario summaries, fingerprint, checkpoint audit and HTML reports |
| `model.py` | Data preparation, verbatim core functions extracted from the validated notebook, scenario wrapper |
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
python verify_live.py
streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\activate` instead. The tests use synthetic data only and do not require network access. `python verify_live.py` requires live API access and checks 45 rounded saved historical base-case metric checkpoints. The app itself always uses the real API data, not the test inputs or checkpoints.

## Publish on Streamlit Community Cloud

1. Create a GitHub repository (suggested name `sectorguard-portfolio-lab`). The graders must be able to access the source; a public repository is the simplest option if the group agrees. Do not commit credentials, personal documents or unpublished class materials.
2. Upload the contents of this directory to the repository root, including `.streamlit/config.toml`. The repository must contain `app.py`, `model.py`, `analytics.py`, `requirements.txt` and this README.
3. Sign into [Streamlit Community Cloud](https://share.streamlit.io/) using GitHub. Create a new app from your existing repository. Select the repository, its `main` branch (or actual branch name) and `app.py` as entrypoint. In advanced settings select Python 3.12. Authorize the repository if prompted.
4. Deploy. Open the deployed URL; check for data errors. Verify that the default scenario matches a fresh execution of the notebook, and change the technology cap and fee slider to check that the curves and metrics recalculate. Try the reset button, all six pages, both Strategy Lab subviews and sensitivity, all three Transparency subviews, the historical date selectors and exports. Check mobile layout. Verify the deployed app and repository URLs in a signed-out browser or with the graders' intended access.
5. Put the actual deployed URL and GitHub repository URL in both the prospectus and the notebook. Do not submit placeholders. See the [official deployment documentation](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## Verification and caveats

The five core functions `apply_sector_caps`, `target_weights`, `execute_trade`, `run_backtest`, and `performance_metrics` were copied directly from the validated Colab notebook. `episode_statistics` is also reused. The app's wrapper uses the same annualization, monthly net returns, matched-cost benchmarks and rolling NAV ratios. The tests cover complete data, missing data, 15% inception cap, fee ordering, fixed benchmark paths when only the cap changes, and combined scenarios. No strategy optimization is performed.

Historical checkpoint from the saved Colab run (rounded, default inputs): capped / passive / uncapped net CAGR 6.15% / 6.35% / 6.47%, final value $32,523.22 / $33,717.99 / $34,505.27. These are checks, not replacement data. Live provider revisions may change the exact values. If the check fails, reconcile the notebook and app on the same downloaded data before submission. Version 2 validation: the six financial functions were compared via Python AST against the actual notebook and are identical. Offline deterministic tests passed for the core engine and new analytics, including all 79 scheduled rebalances and 178 five-year entry dates in three synthetic scenarios. All ten page/subpage paths ran against a minimal Streamlit test double; 16 Plotly figures serialized and 11 download payloads were produced. This is not a test of actual Streamlit rendering, widget lifecycle, mobile layout or live API access. The pinned Streamlit/yfinance dependencies could not be installed in the development environment. Run the real app, verify the live checkpoints and confirm both publication links before submission. No changes were made to the original notebook or strategy.

All backtest limitations remain: month-end sampling, assumed same-close execution, overlapping rolling windows, hindsight in choosing the historical universe and rationale, omission of newer sectors, interest-rate and currency risk, no taxes and no terminal liquidation. Opening weights use the SEC filing dated 26 Jan 2007 (31 Dec 2006 sector capitalizations); the technology capitalization is still awaiting independent source verification. ETF expenses remain embedded in adjusted prices.

AI disclosure: ChatGPT assisted with adapting the group's existing Python implementation into a Streamlit app, designing the user interface, implementing scenario wrappers, analytics, reports, tests and deployment instructions. The group must understand the code, independently review the inputs, verify live results and disclose the actual tools and checks in the final prospectus. The instructor's assignment requires prior consultation for strategy generation or complete solutions. The base strategy was specified by the group and is unchanged.
