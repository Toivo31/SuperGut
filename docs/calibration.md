# Calibration mode: fitting the price layer to the Vireon case

## Brief

- **What it is.** An optional mode (`python calibrate.py`) that switches the strategy layer off, replays the price layer month by month on the case's real duty, FX, rival-price and Brno paths, fits 5 parameters by weighted least squares on Dec 2024 to Nov 2025, and predicts Dec 2025 to Nov 2026 without refitting. It is off by default. It does not touch the engine, the config defaults or any existing output, and the simulation never imports it.
- **Headline result.** Fitted without the test year, the Nash solver produces Vireon's US pump surcharge by itself: 7.2% after the 11.7% duty (Vireon actually charged 8%) and 12.2% after the 15% duty (actual 12%). In the test year the surcharge, the margin level and the price against local rivals stay within 1 to 3 noise units, and the model beats a "carry the last months forward" benchmark on every fitted moment except renewals.
- **What it can identify.** The elasticity (sigma 3.71), how steeply cost rises near capacity (utilisation 78% at the default curve), and Vireon's cost against US rivals. These come out tight because the 2025 pump tariff is a clean natural experiment.
- **What it can't.** Churn is only weakly identified. Whether higher prices drive churn up (the slope) is not identified at all, so the Q3 2026 drop in renewals to 84% is a miss. Fixed cost, R&D, FX exposure and the whole strategy layer can't be calibrated from this data. The volume cross-check also conflicts with the margins: they point to sigma near 3.7, US volume to about 2.
- **Read it honestly.** The data is generated, so "fit" means fit to the case world. The standard errors cover measurement noise only, not model error, so the test-year errors are the real measure of accuracy.

## How to run

```
cd sim-backend
python calibrate.py --data-dir /path/to/vireon-data            # ~1.5 min incl. sensitivity refits
python calibrate.py --data-dir ... --bootstrap 30               # + uncertainty bands (~5 min)
python calibrate.py --data-dir ... --fit-rho                    # also fit the capacity-curve steepness
python -m pytest tests/test_calibration.py                      # recovery and solver tests, no data needed
```

The CSVs are not in the repository. Pass `--data-dir`, set `VIREON_DATA_DIR`, or keep them in `/mnt/project-files/vireon-data`. Output goes to `runs/calibration/<timestamp>/`:

| File | Content |
| --- | --- |
| `calibration_summary.md` | Parameter table, fit and test error per moment, sensitivity, separator counterfactual |
| `calibration_report.json` | Everything, including the monthly model and data series, the correlation matrix and bootstrap bands |
| `calibrated_overlay.json` | Optional `run.py --config` overlay (sigma, utilisation). Never applied automatically (see the last section) |

Code: `sim-backend/sim/calibration/` (`data.py` loads moments and paths, `model.py` is the strategy-off replay, `fit.py` holds the fit, errors, bootstrap and report). It imports only `sim.market`.

## What the mode simulates

The strategy layer is off: there are no LLM moves, no scenarios and no decision model. Each month the code solves Bertrand-Nash prices with the same CES demand, outside option and soft capacity cap as `sim/market.py`. Vireon's own decisions that are in the data are handled in one of three ways. They are reproduced endogenously (the surcharge), fed in as exogenous paths (Brno), or reported as a counterfactual gap (holding separator prices).

| Market | Firms | Why it is separate |
| --- | --- | --- |
| Non-US equipment | 3 symmetric firms, 5% share each (config values), no tariff | No shock, so it pins the margin level only |
| US pumps (dosing and process) | Vireon (1.9% share, data) + 3 local rivals (Tallgrass, Keelson, Bramwell; 10% each, assumption) | The tariff is US-only and hits Vireon, not local rivals |
| US separators | Same structure | Test year only, as a counterfactual: Vireon held these prices by decision |

**The US wedge.** Vireon sells US equipment delivered duty paid at list price. Harbor Ridge keeps 23% of list, and duty is charged on list value. So per euro of list price Vireon keeps tau = 0.77 - duty, and its first-order condition is tau p (1 - 1/eps) = mc(q). This is why a 13.3-point duty rise is a 17% cut in what Vireon keeps per unit. It is also why the data says "a 10-point tariff costs 13 points of margin". With tau = 1 for every firm the solver equals `market.solve_market`, and a test checks this.

**Exogenous paths (all from the data):**

| Path | Source | How it enters |
| --- | --- | --- |
| US duty on pumps: 1.7% to 11.7% (May 2025) to 15% (Sep 2025) | `us_equipment_margin_monthly` | Cuts Vireon's wedge. Vireon prices on last month's duty (`price_lag_months = 1`, from the data: May duty then June surcharge, Sep duty then Oct surcharge) |
| US duty on separators: 2% to 5% (Aug 2026) to 15% (Nov 2026) | same, `tariff_schedule` | Separator counterfactual |
| Local rivals' list-price index (+1.5% Jul 2025, +2% Mar 2026) | `price_position_monthly` | The rival cost shift is backed out so that rival Nash prices move by exactly the observed index (rivals pass costs through by less than 1 too) |
| FX USD/EUR (real ECB) | `fx_usd_eur_ecb` | Rival EUR cost scales with (fx0/fx)^e, with e = 0 by default. A sensitivity run uses e = 1 |
| Brno hours on US separators (480 down to about 370 a week) | `brno_assembly_hours_weekly` | Separator capacity is multiplied by hours/480 from Sep 2026 |
| Market growth (US 5.4%, Europe 2.8% a year) | `dosing_pump_market_annual` | Volume only. Capacity is assumed to grow with the market, so growth does not move prices |

**Brno is a capacity change, not a cost change.** The plan was to feed Brno in as a dated cost change. The data shows no cost change: separator cost of goods stays at about 0.48 of list before and after the September 2026 move. What changes is the hours available (480 to about 370 a week after two fitters left), so Brno enters through the soft capacity cap. Its cost effect is the rise in marginal cost as utilisation climbs.

## What is fitted, what is fixed, and why

A parameter is fitted only if a moment in the fit window moves when it moves (identification), and that moment is not dominated by noise.

| Parameter | Status | Identified by | Estimate (SE) |
| --- | --- | --- | --- |
| sigma, CES elasticity | **fitted** | Margin level in two markets with different wedges (non-US 33%, US 31% after commission) | 3.71 (0.02) |
| utilisation at base | **fitted** | Size of the surcharge and margin dip after the duty steps (curvature of marginal cost) | 0.775 (0.002) |
| rival_cost_ratio | **fitted** | Pre-tariff price against local rivals (about 101) | 0.965 (0.002) |
| churn_base_yr | **fitted, weak** | Service renewal rate level (4 quarters in the fit window, about 18 contracts each) | 0.04 (0.02) |
| churn_price_slope | **fitted, not identified** | Renewals against the price gap. The fit window has only one quarter with a gap, and renewals did not fall | 0 (at bound) |
| rho, capacity-curve steepness | fixed at 10 (config); free with `--fit-rho` | On a ridge with utilisation: the data pins the slope of marginal cost, not both. Freed: rho 7.7 (1.6), utilisation 0.72 (0.04), slightly better fit and test | - |
| kappa | fixed at 1 (config) | Scales with rho/utilisation, not separately identified | - |
| Commission 23%, Vireon US share 1.9%, growth | measured directly | Read from the data, not fitted | - |
| Rival share 10% each, number of rivals 3 | set parameter | Only moves rival markups, which rival_cost_ratio absorbs | - |
| FX exposure | fixed at 0 | The generated data has no FX signal: setting it to 1 nearly doubles the loss (4.0 to 7.2) | - |
| Fixed cost, R&D settings, capex price, depreciation | literature values, unchanged | No opex, R&D or investment series in the data | - |
| Strategy layer (odds, overruns, effect sizes) | not calibrated | No outcome data on LLM moves. See the ideation doc's forecast-scoring plan | - |

The correlation between sigma and utilisation is 0.89. Both raise the margin, and only the duty response separates them. That is the main identification risk, and it is why the test year matters more than the standard errors.

## Moments and weights

| Group | Series (fit window) | Obs | Noise sd (how estimated) |
| --- | --- | --- | --- |
| Non-US margin level | Monthly gross margin, non-US equipment | 12 | 0.0024 (std over the fit window) |
| US pump margin path | Net-revenue-weighted dosing + process margin after duty and commission | 12 | 0.0030 (std, pre-tariff months) |
| Surcharge response | US pump list-price surcharge (0, 8%, 12%) | 12 | 0.01 (list prices are exact; one point is Vireon's step) |
| Price vs local rivals | US dosing-pump `price_vs_local_competitors` | 12 | 0.0055 (std, pre-tariff months) |
| Renewal rate | Complete quarters ending in the window | 4 | 0.05 (binomial, about 18 contracts) |
| US volume | Pump units, index to pre-tariff months | - | Cross-check only, never in the loss |

Loss = sum over groups of (1/n_g) times the sum of ((model - data)/sd_g)^2. Each group counts once, whatever its length, and residuals are in noise units. This is diagonal weighting, not the "optimal" GMM weighting matrix. With 12 months the optimal matrix is poorly estimated and biases the estimates (Altonji and Segal 1996). Standard errors use the sandwich formula for this weighting, and cover measurement noise only. The optimiser is `scipy.optimize.least_squares` from three starting points. Bayesian optimisation is not needed for 5 smooth parameters, and one fit takes about 10 seconds.

**Volume is a cross-check, not a target.** Unit volume is seasonal (January and July dips), has a pre-tariff pull-forward (April 2025 +12%), and the November months are partial. It still carries information, and it disagrees: the model predicts US pump units at 0.71 of the pre-tariff level in the test year, while the data shows 0.80. That is about what sigma = 2 would give. Margins say 3.7, volume says about 2, and this price layer cannot fit both. We weight the margins, which are much less noisy, and report the tension.

## Results

Fit Dec 2024 to Nov 2025, test Dec 2025 to Nov 2026, no refit. Errors are in data units (margin and price as fractions). "Noise units" divides by the sd above. "Naive" carries the mean of the last 3 fit months forward.

| Moment | Fit RMSE | Test RMSE | Test, noise units | Naive test RMSE | Test bias |
| --- | --- | --- | --- | --- | --- |
| Non-US margin level | 0.0025 | 0.0038 | 1.6 | 0.0043 | -0.3 pt |
| US pump margin path | 0.0038 | 0.0077 | 2.6 | 0.0083 | +0.6 pt |
| US pump surcharge | 0.0038 | 0.0059 | 0.6 | 0.0133 | +0.6 pt |
| US price vs local rivals | 0.0052 | 0.0074 | 1.3 | 0.0107 | +0.6 pt |
| US renewal rate | 0.024 | 0.066 | 1.4 | 0.057 | +5.2 pt |

**The surcharge test (pre-registered in `tests/test_calibration.py`).** The fitted solver sets Vireon's US pump list price 7.2% above base after the 11.7% duty and 12.2% after the 15% duty. Vireon actually set 8% and 12%. Measured the way the earlier hand calibration measured it, the price rise per point of duty is 12.2 / 13.3, or about 0.9. Pass-through is not a constant in this model, though. A small 10% cost shock at 78% utilisation passes about 39%. The real shock is large, so it moves the firm down its marginal-cost curve (utilisation falls), and the large step passes through more than the small one.

**Where it misses.**
- *Renewals.* The model holds renewals at 96%. The data falls to 90.5% in Q4 2025 and 84% in Q3 2026, while the pump price gap is flat. The fitted price slope is zero, so these drops come from something the price layer does not have (the separator tariff news, the US service hiring freeze, discount requests). The naive benchmark does slightly better.
- *US margin.* The model is 0.6 points too high in the test year. Part of this is November 2026 being a flash estimate, and part is the mix between dosing and process pumps, which is a fixed share in the model.

**Separator counterfactual.** At the 15% separator duty from November 2026, the solver would add a 12.1% surcharge (13.0% at November's Brno hours), keeping the separator margin at about 22% instead of 14% if list prices are held. The model's base separator margin is 31% against the data's 35%, because sigma is shared across lines, so read the change, not the level. At the 5% duty from August 2026 the solver would add only about 2%, so holding prices then cost little. At 15% it costs about 8 margin points. The Brno shortfall alone adds about one point of surcharge: at 370 hours, utilisation at the solver's price is still below the steep part of the curve.

**Sensitivity (refit on the fit window, test errors in noise units):**

| Variant | sigma | utilisation | Fit loss | Worst test moment |
| --- | --- | --- | --- | --- |
| Baseline (rho 10, lag 1, FX 0) | 3.71 | 0.775 | 4.0 | 2.6 |
| rho 5 | 3.83 | 0.63 | 4.4 | 2.5 |
| rho 20 | 3.69 | 0.88 | 4.6 | 2.8 |
| rho fitted (7.7) | 3.74 | 0.72 | 3.85 | 2.5 |
| FX exposure 1 | 3.78 | 0.79 | 7.2 | 3.6 |
| No price lag | 3.94 | 0.80 | 50.5 | 3.1 |

The utilisation that fits depends on rho. Sigma barely moves, so the elasticity is robust and "utilisation" should be read as "the point on the cost curve with this slope". The one-month price lag is strongly supported: without it the May 2025 and September 2025 margin dips can't be fitted.

**Uncertainty (parametric bootstrap, 30 draws, `--bootstrap 30`).** The fit-window moments are redrawn as the fitted model plus noise at the sd above, the model is refitted, and the test year is predicted again. The 90% bands are: sigma 3.69 to 3.74, utilisation 0.772 to 0.779, rival cost ratio 0.963 to 0.967, base churn 0 to 6.6%/yr, and churn price slope 0 to 1.5 (unidentified, as expected). Test-year bands: November 2026 surcharge 12.3% to 12.9%, US pump margin 21.8% to 22.1%. The bands are narrow and slightly off-centre, so they measure noise and nothing else. The realised test errors are 2 to 3 times wider than these bands. That gap is the model error, and it is the number to quote.

## What can and cannot be calibrated

**Can, with this data:**
- **The elasticity**, from two margin levels under different wedges, separated from utilisation by the tariff experiment.
- **The slope of the capacity cost curve**, from the size of the price response to the 2025 duty steps. Either utilisation or steepness can be fitted, but not both tightly.
- **Vireon's US cost position against local rivals**, from the pre-tariff relative price.
- **The price-setting lag**, about one month, from when the surcharges were set.
- **A one-year out-of-sample test** of all of the above against the 2026 data.

**Only weakly:**
- **Base churn.** Four quarters of about 18 contracts give an SE of half the estimate. The fit says about 4%/yr service-contract churn. The main sim uses 17%/yr for its broader customer stock, and these are not the same thing, so the overlay leaves churn alone.

**Cannot, with this data:**
- **The churn response to price.** The fit window has almost no variation in renewals.
- **Fixed cost and operating margin.** There is no opex series. It stays a set parameter (10% operating margin).
- **R&D lag, elasticity and depreciation.** Nothing to identify them in 24 months without an R&D series. They stay at literature values (Hall, Mairesse and Mohnen 2010).
- **Capex price and capacity depreciation.** There is no investment series.
- **FX exposure.** The generated data has no FX effect, so a real-world value can't be inferred from it.
- **Rival shares and costs separately.** Only their ratio to Vireon's is identified.
- **The strategy layer.** There is no data on what LLM-proposed moves would have done. The only historical decisions are 4 rows, and one of them (hold separator prices) is the counterfactual above. Calibrating odds and overruns needs outside base rates; the plan is in `research/ideation/Gaming, calibration, borrowing and RL.md`.

**Caveats that apply to everything:**
- **The data is generated** (seeded mock data around demo values), so the fit is to the case world, not to a real firm.
- **Twelve fitted months, one natural experiment.** Several parameter sets fit almost equally well (see the rho ridge), which is why the frozen test year is the honest result.
- **The standard errors assume the model is right.** They are tiny because the series are smooth. Misspecification shows up only in the test-year errors and the volume tension.

## Relation to the main simulation

Nothing changes by default. `calibrated_overlay.json` holds sigma and utilisation for `run.py --config`, and it is not applied automatically for one reason. The main sim models a tariff as a cost add-on on marginal cost, without the 23% commission wedge, and its pre-registered shock test tuned utilisation to 60% so that a 10% cost shock passes through about 0.9. With the data's actual duty structure, the surcharge fits at 78% utilisation. Applied as-is in the main sim, that would drop its 10% cost-shock pass-through to about 0.4. The consistent fix is to model the US tariff in the engine as duty on list value with a commission wedge (as `sim/calibration/model.py` does) before adopting the overlay. That is an engine change, so it is left to the backend thread.

## Literature

- **Calibration versus estimation, and validating out of sample.** Kydland and Prescott (1996), "The computational experiment", *JEP*. Hansen and Heckman (1996), "The empirical foundations of calibration", *JEP*. Fagiolo, Guerini, Lamperti, Moneta and Roventini (2019), "Validation of agent-based models in economics and finance".
- **Simulated moments and weighting.** McFadden (1989) and Pakes and Pollard (1989) on method of simulated moments. Altonji and Segal (1996), "Small-sample bias in GMM estimation of covariance structures", *JBES* (why diagonal weights). Grazzini and Richiardi (2015), "Estimation of ergodic agent-based models by simulated minimum distance", *JEDC*.
- **Weak identification and ridges.** Canova and Sala (2009), "Back to square one: identification issues in DSGE models", *JME*.
- **Markups from first-order conditions, CES elasticities.** Berry, Levinsohn and Pakes (1995). Broda and Weinstein (2006), "Globalization and the gains from variety", *QJE* (median elasticities around 3 for differentiated goods).
- **Tariff and cost pass-through.** Weyl and Fabinger (2013), "Pass-through as an economic tool", *JPE* (pass-through depends on demand and cost curvature). Amiti, Redding and Weinstein (2019) and Fajgelbaum et al. (2020) on the 2018 US tariffs (near-complete pass-through to duty-inclusive prices). Cavallo, Gopinath, Neiman and Tang (2021) on partial pass-through further down the chain.
- **Bootstrap.** Efron and Tibshirani (1993), *An Introduction to the Bootstrap* (parametric bootstrap).
- **Retention.** Gupta, Lehmann and Stuart (2004), "Valuing customers", *JMR* (retention rates and customer value).
