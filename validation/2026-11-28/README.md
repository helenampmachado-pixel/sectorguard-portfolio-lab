# Numerical validation snapshot, 28 November 2026

This snapshot records the real market inputs used for the common-input comparison between the GroupAX application and calculations extracted from the executed Colab. The same prices, monthly returns and risk-free series were supplied to both implementations. All 26 exact DataFrame comparisons passed; the detailed list is in `reconciliation.json`.

The live application continues to retrieve Yahoo Finance and FRED data normally. These archived files provide a fixed reference for reproducing the validation. They are not synthetic data or fallback inputs.

## Contents

| File | Purpose |
|---|---|
| `prices.csv` | 238 monthly adjusted price observations for 11 ETFs |
| `returns.csv` | 237 monthly simple returns, in the model's asset order |
| `risk_free.csv` | Aligned previous-month DGS3MO yield divided by 100 and 12 |
| `fresh_metrics.csv` | Full official-case performance metrics from this snapshot |
| `manifest.json` | Dates, package versions, source references, code commit and input checksums |
| `reconciliation.json` | The 26 comparisons and separately downloaded Colab differences |
| `reproduce.py` | Reproduce the app's metrics and input fingerprint without a new download |

## Reproduce the archived app result

Install the repository's normal requirements, then run from the repository root:

```bash
python validation/2026-11-28/reproduce.py
```

CSV inputs are read with round-trip floating-point parsing to preserve their stored precision. The script verifies the input fingerprint and exact metrics, including dtypes. It does not contact the market-data APIs or modify portfolio rules. The original 26-comparison review also executed the relevant notebook calculation cells on these same inputs. Repeating that broader comparison requires the corresponding executed notebook; this script alone does not re-establish all 26 checks.

## Interpretation of the saved results

The group's Colab run saved at 12:46 UTC has final wealth of USD 32,523.23, USD 33,717.99 and USD 34,505.28 for the capped, passive 60/40 and uncapped portfolios. This independent download gives USD 32,523.22, USD 33,717.98 and USD 34,505.27. All other displayed prospectus metrics match. Historical provider downloads can differ in their final decimal places.

Exact agreement between implementations on one common snapshot is different from byte identity between independently downloaded datasets. The original Colab runtime's full input arrays were not embedded in its saved notebook. No code, strategy parameter or validation tolerance was changed to force agreement. The helper's historical checkpoints retain their separately identified 27 November reference values.
