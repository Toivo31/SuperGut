# Demand specification and exogenous drivers for a partial-equilibrium simulation of a US industrial capital-goods market (pumps, dosing pumps, separators)

Scope: choosing the demand function, its exogenous shifters, elasticities, tariff/FX treatment, order dynamics and noise for a monthly Cournot simulation with N identical EU entrants, calibrated to 24 months. Notation used throughout: t = month, Q_t = market quantity (units or orders), P_t = US buyer price (delivered duty paid, USD), c_t = marginal cost in USD, tau_t = ad valorem US tariff, e_t = USD per EUR, n = number of firms, epsilon = price elasticity of demand (positive number).

## 1. Is demand fixed or driven by exogenous variables? Drivers of capital-equipment demand

### Takeaway
Demand for capital equipment should not be fixed. Investment theory and the evidence point to two main shifters: output or activity (the accelerator, proxied by industrial production or customer-sector output) and the user cost of capital (interest rates plus tax treatment). The user cost has a long-run capital elasticity of roughly one, but it acts slowly and only when changes are large and persistent. For a 24-month calibration, the practical choice is a demand level that scales with an activity index and a lagged interest-rate term, plus a slow trend for replacement.

### Cited Findings
- Caballero's survey of aggregate investment concludes that the cost of capital matters in the long run, "with an elasticity not very far from one" (citing Caballero 1994). It also says responsiveness to cost of capital shows up only "at least when the latter are persistent and large enough". — [Caballero, Aggregate Investment (Handbook of Macroeconomics survey, NBER WP 6264)](https://economics.mit.edu/sites/default/files/publications/Aggregate%20Investment.pdf); [NBER abstract](https://www.nber.org/papers/w6264)
- The same survey says sunk costs and irreversibility are central to modern investment theory and can produce "first order inefficiencies" together with informational and contractual frictions. This implies lumpy, delayed responses rather than smooth adjustment. — [Caballero, NBER WP 6264](https://www.nber.org/papers/w6264)
- Zwick and Mahon (AER 2017): bonus depreciation, a cut in the user cost via tax, raised eligible investment by an average of 10.4% a year in 2001–2004 and 16.9% a year in 2008–2010. Small firms respond much more strongly. Firms respond only when the incentive generates immediate cash flow, and financially constrained firms are 1.5–2.6 times more likely to respond. — [NBER Digest summary of Zwick & Mahon, w21876](https://www.nber.org/digest/mar16/when-temporary-tax-incentives-work-and-which-firms)
- Edgerton (Fed FEDS 2011-03) estimates machinery supply elasticities of about 5 (pooled) using output-price booms in housing, farm and oil as demand shocks, against about 1 in Goolsbee (1998). Large demand shifts therefore move machinery quantities much more than machinery prices. The paper also notes that earlier studies found investment quantities responded weakly to tax policy and user cost. — [Edgerton, "Estimating Machinery Supply Elasticities Using Output Price Booms"](https://www.federalreserve.gov/pubs/feds/2011/201103/index.html)
- Edgerton's identification strategy uses sector output-price booms as demand shocks for sector-specific machinery (construction, farm, mining). This supports modelling equipment demand as driven by the customer industry's activity and profitability, which is the accelerator logic. — [Edgerton FEDS 2011-03](https://www.federalreserve.gov/pubs/feds/2011/201103/index.html)
- Census M3 publishes monthly new orders, shipments and unfilled orders for nondefense capital goods. These are the natural public US demand-side indicators to calibrate against or to use as an activity shifter. — [FRED UNDENO: Manufacturers' New Orders, Nondefense Capital Goods](https://fred.stlouisfed.org/series/UNDENO); [FRED UNDEUO: Unfilled Orders, Nondefense Capital Goods](https://fred.stlouisfed.org/series/UNDEUO)

### Inferences
- The textbook neoclassical (Jorgenson 1963) desired capital stock is K*_t = alpha · Y_t / UC_t, with user cost UC_t = p^K_t (r_t + delta − expected capital-gain term) adjusted for taxes. Investment is then I_t = delta·K_{t−1} + sum_j beta_j ΔK*_{t−j}, which is replacement plus distributed-lag adjustment. For the simulation this reduces to a demand-level shifter:
  `A_t = A_0 · (IP_t / IP_0)^{eta_Y} · (UC_t / UC_0)^{−eta_r} · exp(u_t)`
  Here IP_t is an activity index (US industrial production, or a customer-sector index such as food-manufacturing IP or water/sewer construction spending). eta_Y ≈ 1 is a reasonable accelerator prior, and eta_r ≈ 0.5–1 applied with a 6–12-month lag reflects Caballero's "elasticity near one, slow and only for persistent changes". With 24 months of data, eta_r will be poorly identified. It is better to fix it from the literature than to estimate it.
- Replacement demand: with a service life of L years, the base replacement flow is roughly K/L per year, and it is very stable. A practical decomposition is A_t = replacement share (fixed, roughly 50–70% of base is a placeholder, not sourced) plus an expansion share that loads on activity and user cost. This keeps demand from collapsing in a downturn.
- Water utilities are a public, budget-driven segment, so their demand is less sensitive to industrial production and interest rates. One option is a separate segment with its own shifter (municipal water/sewer construction spending, or a constant with a policy step). Food processors and industrial plants follow IP.
- The prediction-market probability that tariffs end, pi_t, belongs in expectations and timing, not in the static demand curve. Buyers facing a high pi_t may defer orders (option value of waiting under irreversibility, per Caballero) and pull them forward when pi_t falls before a tariff increase. Fajgelbaum et al. found front-loading before the January 2019 escalation (see section 4).

### Gaps
- I found no sourced price or activity elasticity specific to pumps, dosing pumps or separators.
- I found no sourced data on replacement cycles or service lives for industrial pumps and separators. The 15–25 year type figures commonly quoted were not verified.
- I did not verify a public US water-utility capex series (for example, Census Value of Construction Put in Place, water supply / sewage and waste disposal). It is a plausible shifter, but the series was not checked.

## 2. Functional forms: linear, constant elasticity, logit/nested logit — Cournot stability and markups

### Takeaway
For N identical Cournot firms, linear inverse demand is the most robust choice. It always has a unique, stable equilibrium, gives closed forms, and gives pass-through n/(n+1) < 1. Constant-elasticity demand is the easiest to calibrate to an elasticity but needs n·epsilon > 1, gives pass-through above 1, and its markups do not respond to demand shifters. Logit is a differentiated-products (Bertrand) model. It is useful if firms set list prices rather than quantities, but it adds parameters that a 24-month series cannot identify.

### Cited Findings
- Weyl and Fabinger give a general pass-through formula for symmetric oligopoly with conduct parameter theta: rho = 1 / [1 + (D − theta)/S + theta/ms]. D is the demand elasticity, S the supply elasticity, and ms the elasticity of inverse marginal surplus (demand curvature), with 1/ms = 1 + p''q/p'. Symmetric Cournot corresponds to theta = 1/n. — [Weyl & Fabinger, "Pass-through as an Economic Tool" (FTC seminar version)](https://www.ftc.gov/system/files/attachments/bureau-economics-seminar-series-calendar-archive/1209pass-through.pdf)
- In that framework, linear demand has 1/ms = 1, so with constant marginal cost pass-through is 1/2 under monopoly and n/(n+1) under Cournot. Log-concave demand has 1/ms > 0, and concave demand has 1/ms > 1. The paper assumes excess supply declines in price, which guarantees a unique equilibrium, and concave profits. — [Weyl & Fabinger](https://www.ftc.gov/system/files/attachments/bureau-economics-seminar-series-calendar-archive/1209pass-through.pdf)
- Berry (1994) introduced the inversion that turns logit and nested-logit market shares into linear regressions: ln(s_j) − ln(s_0) = x_j·beta − alpha·p_j + xi_j. This is the base for BLP (1995) random coefficients. — [Berry 1994, RAND Journal of Economics 25(2):242–262 (IDEAS)](https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html); [Nevo's BLP practitioner's guide](https://pages.stern.nyu.edu/~wgreene/Econometrics/Nevo-BLP.pdf)

### Inferences (equations; standard derivations)
**A. Linear inverse demand (recommended default)**
- `P_t = a_t − b·Q_t`, with Q_t = sum_i q_it and a_t = the exogenous shifter from section 1 (for example a_t = a_0 · (IP_t/IP_0)^{eta_Y}).
- Symmetric Cournot with marginal cost c_t: q* = (a_t − c_t)/((n+1)b), P* = (a_t + n·c_t)/(n+1), markup P* − c = (a_t − c_t)/(n+1), and Lerner index L = 1/(n·epsilon_at_eq).
- Pass-through of a common cost shock (tariff or FX): dP/dc = n/(n+1). That is 0.67 for n = 2, 0.8 for n = 4 and 0.91 for n = 10. This is incomplete but approaches 1 as n grows, consistent with the near-full pass-through measured in 2018 (section 4) when the market is competitive.
- Calibration: choose (a, b) so that at observed (P_0, Q_0) the point elasticity epsilon_0 = P_0/(b·Q_0) matches a target, for example 1.5–2.5 (section 3). Then b = P_0/(epsilon_0·Q_0) and a = P_0 + b·Q_0. Cournot consistency requires epsilon_0 > 1/n at the equilibrium.
- Stability: the best response q_i = (a − c − b·Q_{−i})/(2b) has slope −1/2. The equilibrium is unique, and it is stable under simultaneous best-response dynamics for n ≤ 2 (Theocharis). For n ≥ 3, naive simultaneous best-reply can oscillate. In an LLM-agent loop, adding inertia (partial adjustment q_it = (1−lambda)q_{i,t−1} + lambda·BR) avoids divergence.

**B. Constant elasticity (isoelastic)**
- `Q_t = A_t · P_t^{−epsilon}`, or inverse `P = (Q/A)^{−1/epsilon}`.
- Cournot FOC: P·(1 − 1/(n·epsilon)) = c, so P* = c · n·epsilon/(n·epsilon − 1). This requires n·epsilon > 1, and in practice well above 1, or markups explode.
- The markup is constant in demand shifters. Shifts in A_t change quantity only, never price. Pass-through is n·epsilon/(n·epsilon − 1) > 1, for example 1.25 for n = 2 and epsilon = 2.5.
- Calibration is one line: A_0 = Q_0·P_0^{epsilon}. Elasticity estimates from trade papers (CES) plug in directly.
- Drawback: when epsilon is low (machinery epsilon may be near 1), with small n the implied markups are absurd. For example, n = 2 and epsilon = 1 gives P = 2c.

**C. Logit / nested logit (Berry 1994)**
- Share of firm j: s_jt = exp(delta_j − alpha·p_jt) / (1 + sum_k exp(delta_k − alpha·p_kt)). Market size M_t is the shifter (for example M_t ∝ IP_t), and the outside good is "buy from a domestic or other-foreign supplier, or defer".
- Single-product Bertrand FOC: p_j − c_j = 1/(alpha·(1 − s_j)). Own-price elasticity: epsilon_j = alpha·p_j·(1 − s_j).
- Nested logit (nest = EU suppliers vs others, with nesting parameter sigma) lets the EU clones be closer substitutes for each other than for US-made pumps. This mirrors the Armington "micro > macro" elasticity pattern in section 3.
- Trade-off: logit is natural if agents choose prices (list price), handles shares bounded in [0,1] and an outside option, and has bounded markups. It needs a market size and an outside share s_0, which are hard to observe. It is a Bertrand model rather than Cournot.
- Recommendation: use linear Cournot as the core. Offer logit-Bertrand only as a robustness variant if agents set list prices.

### Gaps
- I did not fetch the Berry (1994) full text. The logit markup formula above is the standard derivation, not quoted from the paper.
- I did not retrieve a sourced statement of the Theocharis n ≥ 3 instability result. It is stated from standard IO theory and should be verified if relied on.

## 3. Typical price elasticities: capital goods and import (Armington) demand

### Takeaway
Use a market-level (macro) elasticity of about 1–1.5 between imported and domestic machinery, and about 2.5 between foreign sources. These come from the 2018 tariff estimates, and the Armington literature finds macro elasticities lower than micro ones. Investment's long-run elasticity to user cost is about 1. For a firm-level (residual) elasticity in a market with other suppliers, a higher value of about 2.5–4 is defensible.

### Cited Findings
- Fajgelbaum, Goldberg, Kennedy & Khandelwal (2020), estimated on 2018 US tariff changes:
  - Elasticity across import varieties (origins) within a product: sigma = 2.53 (SE 0.26; 90% CI 1.75–3.02).
  - Elasticity across products: eta = 1.53 (SE 0.27).
  - Elasticity between imports and domestic goods within a sector: kappa = 1.19 (SE 0.49; CI 0.89–1.71).
  - Foreign export supply elasticity: omega* = −0.002 (SE 0.05), so a horizontal foreign supply curve cannot be rejected and foreign exporters did not cut prices.
  — [Fajgelbaum et al., "The Return to Protectionism," NBER WP 25638 (QJE 2020)](https://www.nber.org/papers/w25638.pdf)
- Feenstra, Luck, Obstfeld & Russ (REStat 2018): the macro elasticity (home vs imports) is usually lower than the micro elasticity (between foreign sources). For up to half of goods they do not differ significantly. For the other half, the macro elasticity is significantly lower. — [Feenstra et al., "In Search of the Armington Elasticity," NBER WP 20063](https://www.nber.org/papers/w20063)
- A USITC meta-comparison of sectoral Armington estimates finds more differentiated sectors, such as electrical equipment (NAICS 335), tend to have lower elasticity estimates across studies. I could not extract machinery-specific numbers from its figures. — [Ahmad, Montgomery & Schreiber, "A Comparison of Sectoral Armington Elasticity Estimates in the Trade Literature," JICE 2021](https://usitc.gov/publications/332/journals/jice_armington_elasticity.pdf)
- Long-run elasticity of capital with respect to user cost is "not very far from one". — [Caballero survey](https://economics.mit.edu/sites/default/files/publications/Aggregate%20Investment.pdf)
- Machinery supply is elastic (about 5), so demand shocks mostly move quantities. — [Edgerton FEDS 2011-03](https://www.federalreserve.gov/pubs/feds/2011/201103/index.html)

### Inferences
- Map the estimates onto the model's nests:
  - Market demand for pumps and separators as a whole: epsilon_mkt ≈ 0.5–1.2. Equipment is a small share of plant cost, demand is derived, and the user-cost elasticity is about 1.
  - Substitution between the EU clones and US or other suppliers: kappa ≈ 1.2.
  - Between foreign sources: sigma ≈ 2.5.
- Because Cournot needs n·epsilon > 1, and constant-elasticity markups are 1/(n·epsilon), an elasticity of 1 is only sensible with large n or linear demand. With n = 3–5 and linear demand calibrated to epsilon_0 ≈ 1.5–2.5 at the observed point, Lerner indices are about 0.08–0.22, a plausible industrial-equipment gross margin range.
- If the simulated market is only the "EU-made" segment (the clones vs an outside option), the relevant elasticity is closer to sigma ≈ 2.5 than to kappa.

### Gaps
- I found no published Armington or price elasticity specifically for HS 8413 (pumps) or HS 8421 (centrifuges/separators). The Broda–Weinstein HS-level US import elasticities and the Soderbery estimates would have these, but I did not retrieve them.

## 4. Modelling tariffs and FX: pass-through evidence and its dependence on demand curvature

### Takeaway
The 2018–19 US tariffs were passed through almost fully to duty-inclusive US import prices. Foreign exporters did not absorb them. Exchange-rate pass-through into US import prices is much lower, about 25% short run for dollar-invoiced goods and about 95% for non-dollar-invoiced goods. Because the firm sells delivered-duty-paid in USD at list price, both tariffs and FX should enter as marginal-cost shifters in USD. The model's demand curvature (n/(n+1) for linear, above 1 for CES) then determines how much reaches the buyer price.

### Cited Findings
- Amiti, Redding & Weinstein (JEP 2019): complete pass-through of the 2018 tariffs into domestic prices of imported goods. Costs fell on US consumers and importers. Imported varieties declined and supply chains were reorganised. The US real-income loss was about $1.4bn per month by end-2018. — [Amiti, Redding & Weinstein, JEP 33(4):187–210](https://www.aeaweb.org/doi/10.1257/jep.33.4.187)
- Fajgelbaum et al.: "complete pass-through of tariffs to duty-inclusive prices". Import values fell about 20% and quantities about 23% in the event month, so the response was immediate. Anticipation effects before implementation were small. There was a temporary import rise in event month +2, attributed to front-loading before the January 2019 escalation. — [Fajgelbaum et al., NBER WP 25638](https://www.nber.org/papers/w25638.pdf)
- Cavallo, Gopinath, Neiman & Tang (AER: Insights 2021): tariffs were "almost fully passed through to total prices paid by importers". Exchange-rate pass-through is much smaller than tariff pass-through. Pass-through to retail prices was muted, with retailers absorbing part in margins. Importers front-ran tariffs by importing between announcement and implementation. — [Cavallo et al., NBER WP 26396](https://www.nber.org/papers/w26396)
- Gopinath, Itskhoki & Rigobon (AER 2010): conditional on a price change, ERPT into US import prices is about 25% for dollar-priced goods vs about 95% for non-dollar-priced goods. Long-run dollar pass-through rises above 50%. Invoicing currency is endogenous. — [Gopinath, Itskhoki & Rigobon, NBER WP 13432](https://www.nber.org/papers/w13432)
- Theory: with constant marginal cost, pass-through equals 1/(1 + theta/ms). Linear demand gives n/(n+1) under Cournot, and more convex demand gives higher pass-through. — [Weyl & Fabinger](https://www.ftc.gov/system/files/attachments/bureau-economics-seminar-series-calendar-archive/1209pass-through.pdf)

### Inferences (equations)
- The firm's marginal cost in USD per unit, delivered duty paid:
  `c_t = [ c^EUR · e_t ] · (1 + tau_t) + f_t`
  c^EUR is the ex-works EUR cost, e_t is USD/EUR (ECB), tau_t is the ad valorem tariff on the customs value, and f_t is freight. Strictly, tariffs apply to the customs value, roughly the transaction value at the border.
- Distributor commission: if the distributor keeps 23% of the list price P, the firm's net revenue is (1 − 0.23)·P. The Cournot FOC becomes (1 − kappa_d)·[P(Q) + q_i·P'(Q)] = c_t. Equivalently, the effective cost is c_t/(1 − kappa_d) = c_t/0.77, a 30% gross-up. Tariff and FX shocks are therefore amplified by 1/0.77 in price-equivalent terms.
- Buyer price response under linear Cournot: ΔP = n/(n+1) · Δc_t/(1 − kappa_d). With tau moving 1.7% → 15% on pumps (a 13.1% cost increase on the customs value) and n = 4, the list price rises about 0.8 × 13.1% × (cost share of price), and firm margins absorb the remaining 20%. This is a model outcome. The empirical benchmark (full pass-through) argues for large n, or for a pass-through target used to discipline the curvature choice.
- FX: an EUR appreciation raises c_t in USD one-for-one in the model. If the firm keeps USD list prices sticky (dollar pricing, as for most US imports), observed short-run ERPT should be about 25%. Implement this either by having agents revise list prices only periodically (Calvo probability per month, for example 1/6–1/12, a placeholder) or by letting the LLM agent decide, which the GIR evidence suggests will look like low short-run ERPT.
- Tariff-end probability pi_t: buyers' expected future price is E[P_{t+k}] = pi_t·P^{no tariff} + (1 − pi_t)·P^{tariff}. A timing term lets demand shift intertemporally: Q_t = Q^static_t · (1 + gamma·(E[P_{t+k}] − P_t)/P_t). gamma > 0 captures front-loading before increases and deferral when an end to tariffs is likely. Fajgelbaum and Cavallo both document front-loading, but neither gives a gamma for capital goods.

### Gaps
- I found no tariff or FX pass-through estimates specific to machinery or capital goods (HS 84) in the fetched sources. The cited results cover all tariffed goods. ARW, FGKK and CGNT report some sectoral splits that were not extracted.
- 2025-era EU tariff episodes (the 15% deal rate) were not researched here.

## 5. Lags and order dynamics: orders vs shipments, backlogs, lead times

### Takeaway
For capital goods, the decision variable that responds to price and shifters is new orders. Shipments and revenue follow with a delivery lag set by the backlog (unfilled orders / shipments, measured in months). Orders are more volatile than shipments. A simple order-backlog-shipment block with a target delivery lag is well supported and adds only one or two parameters.

### Cited Findings
- Nalewaik & Pinto (Fed FEDS 2012-30):
  - Orders are more volatile than shipments. They run above shipments in expansions and below in recessions.
  - The ratio of unfilled orders to shipments is measured in time units and represents the average production-and-delivery time.
  - With a three-month backlog, shipments need to change only about a quarter as much as orders to keep the ratio constant.
  - Shipments respond more strongly to orders when orders are low: about −0.6% after one quarter per 1% drop in orders below a threshold, vs under 0.1% above it.
  - Order declines in weak periods are persistent.
  - They interpret the data with a production-smoothing model with a target delivery lag.
  — [Nalewaik & Pinto, "The Response of Capital Goods Shipments to Demand over the Business Cycle," FEDS 2012-30](https://www.federalreserve.gov/pubs/feds/2012/201230/index.html)
- Census M3 publishes monthly new orders, shipments and unfilled orders for nondefense capital goods. — [FRED UNDENO](https://fred.stlouisfed.org/series/UNDENO); [FRED UNDEUO](https://fred.stlouisfed.org/series/UNDEUO)
- In the 2018 tariff episode, import quantities responded in the month of implementation, and there was front-loading ahead of announced escalations. — [Fajgelbaum et al.](https://www.nber.org/papers/w25638.pdf); [Cavallo et al.](https://www.nber.org/papers/w26396)

### Inferences (equations)
- New orders O_t = demand function evaluated at the price quoted at order time, P_t. The Cournot "quantity" is the firm's order intake capacity, or quota.
- Backlog: B_t = B_{t−1} + O_t − S_t.
- Shipments: S_t = min(capacity, B_{t−1}/L*) with target delivery lag L* months, or S_t = O_{t−L} for a fixed lead time L.
- Revenue and cost recognition at shipment, tariff assessed at import: price is locked at order, but the tariff and FX are paid at shipment/import. This creates realistic tariff-timing risk. An order taken at tau = 11.7% can ship at 15%.
- Lead time L for engineered pumps and separators is plausibly 2–6 months (placeholder, unsourced). With 24 monthly observations, L can be fixed or calibrated so the simulated order series matches the observed one.

### Gaps
- I found no sourced lead times or backlog ratios for pumps, dosing pumps or separators specifically. Industry reports or Census M3 component series would be needed.

## 6. Demand uncertainty and noise terms

### Takeaway
Use a multiplicative, persistent (AR(1) in logs) demand shock on the intercept or scale, plus i.i.d. lumpiness at the order level. This matches the evidence that orders are volatile and persistent, especially in downturns, and that investment is lumpy because of irreversibility.

### Cited Findings
- Orders growth is highly persistent when orders are weak. A sharp one-quarter decline usually signals further declines. — [Nalewaik & Pinto FEDS 2012-30](https://www.federalreserve.gov/pubs/feds/2012/201230/index.html)
- Sunk and irreversible investment costs are central to modern investment theory and imply lumpy adjustment. — [Caballero NBER WP 6264](https://www.nber.org/papers/w6264)
- Small or constrained firms respond much more strongly to cash-flow-relevant incentives. This is heterogeneity that a single representative buyer misses. — [NBER Digest on Zwick & Mahon](https://www.nber.org/digest/mar16/when-temporary-tax-incentives-work-and-which-firms)

### Inferences (equations)
- Persistent shock: u_t = rho_u·u_{t−1} + sigma_u·eps_t, with eps_t ~ N(0,1). Apply it as a_t = ā_t·exp(u_t) for linear demand, or A_t = Ā_t·exp(u_t) for CES. Calibrate rho_u and sigma_u to the residuals of log orders after removing the shifters in the 24-month data. Priors (placeholders): rho_u ≈ 0.6–0.8 monthly, sigma_u ≈ 5–15%.
- Lumpiness: realised orders O_t ~ Poisson(lambda_t · m) units, or a compound Poisson in project size, with lambda_t from the deterministic demand. This suits low-volume, project-based separator sales.
- Information structure for LLM agents: reveal shifters (tau, e_t, pi_t, IP) publicly and the shock u_t only ex post. Agents then face genuine demand uncertainty when setting quantity or capacity, which is the Cournot-under-uncertainty setup.
- Keep the shock mean-zero in levels: use exp(u_t − sigma²/(2(1−rho²))) so the expected demand equals the calibrated level.

### Gaps
- I found no sourced volatility parameters for pump or separator order series. They must be estimated from the 24 months of project data or from the Census M3 component series.

## Summary specification (inference, for implementation)
- Demand (linear, per segment s): P_t = a_{s,t} − b_s·Q_t, with a_{s,t} = a_{s,0} · (IP_t/IP_0)^{eta_Y} · (UC_{t−6}/UC_0)^{−eta_r} · exp(u_t).
  - Priors: eta_Y ≈ 1; eta_r ≈ 0.5–1 (Caballero); water segment with eta_Y ≈ 0 and a public-spending shifter.
- Calibration: b from target epsilon_0 ≈ 1.5–2.5 at the observed point (Fajgelbaum sigma = 2.53 for foreign-source substitution; kappa = 1.19 for import vs domestic).
- Cost: c_t = c^EUR · e_t · (1 + tau_t) + f. Effective cost c_t/0.77 for the 23% distributor commission.
- Equilibrium: q* = (a − c/0.77)/((n+1)b), pass-through n/(n+1). Compare with near-complete empirical tariff pass-through (ARW 2019; FGKK 2020; CGNT 2021) and about 25% short-run ERPT for USD-priced goods (GIR 2010).
- Dynamics: orders → backlog → shipments with lag L*. Tariff and FX charged at shipment.
- Timing: pi_t enters a front-loading/deferral term.
- Noise: AR(1) log shock on the intercept plus Poisson lumpiness.
