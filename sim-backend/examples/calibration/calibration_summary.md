# Calibration summary (2024-12 to 2025-11 fit, 2025-12 to 2026-11 test)

| Parameter | Estimate | SE | Note |
|---|---|---|---|
| sigma | 3.7134 | 0.0177 |  |
| utilisation | 0.7754 | 0.0022 |  |
| rival_cost_ratio | 0.9647 | 0.0017 |  |
| churn_base_yr | 0.0405 | 0.0229 | weakly identified |
| churn_price_slope | 0.0000 | n/a | at bound |

Condition number of the weighted Jacobian (free, interior parameters): 19.2

| Moment | Fit RMSE | Test RMSE | Test RMSE / noise | Naive test RMSE | Test bias |
|---|---|---|---|---|---|
| Non-US equipment gross margin (level) | 0.0025 | 0.0038 | 1.59 | 0.0043 | -0.0029 |
| US pump margin path (after duty and commission) | 0.0038 | 0.0077 | 2.57 | 0.0083 | +0.0063 |
| US pump list-price surcharge (response to duty) | 0.0038 | 0.0059 | 0.59 | 0.0133 | +0.0059 |
| US pump price vs local rivals | 0.0052 | 0.0074 | 1.35 | 0.0107 | +0.0055 |
| US service-contract renewal rate (quarterly) | 0.0236 | 0.0661 | 1.44 | 0.0567 | +0.0522 |

Separators at 15% duty, full_staffing: solver surcharge 12.1%, margin 22.0% vs 14.4% if list prices are held (base 31.3%)

Separators at 15% duty, brno_hours_nov_2026: solver surcharge 13.0%, margin 22.4% vs 14.4% if list prices are held (base 31.3%)

Cross-check, US pump units index (test): model mean 0.710, data mean 0.798, corr -0.36

| Sensitivity | sigma | utilisation | fit loss | worst test RMSE/noise |
|---|---|---|---|---|
| baseline | 3.713 | 0.775 | 3.994 | 2.57 |
| rho_5 | 3.825 | 0.631 | 4.376 | 2.50 |
| rho_20 | 3.687 | 0.877 | 4.644 | 2.81 |
| fx_exposure_1 | 3.781 | 0.785 | 7.209 | 3.56 |
| no_price_lag | 3.938 | 0.798 | 50.498 | 3.09 |
| rho_fitted | 3.742 | 0.725 | 3.850 | 2.47 |
