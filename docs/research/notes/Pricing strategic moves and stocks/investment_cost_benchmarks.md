# Pricing strategic moves: investment cost benchmarks, functional forms and anchors

Sim reference firm used for worked inferences: revenue EUR 28.8M/month = EUR 345.6M/year, gross margin 31.6%.
Labels: [PR] = peer-reviewed or NBER/IMF working paper version of a peer-reviewed article; [DATA] = practitioner dataset (Damodaran, US-listed firms); [GREY] = company disclosures, consulting or vendor surveys.

## 1. Investment adjustment costs: functional form and magnitudes

### Takeaway
The best-fitting plant-level model combines a small convex quadratic cost, a small fixed cost, and partial irreversibility (resale at about 97% of purchase price) [PR]. Firm-level q-literature convex parameters are much larger (phi about 6 to 30, annual). A sim can use C(I,K) = p*I + (phi/2)*(I/K - delta)^2*K + F*K*1[I != 0], with resale at p_s < 1. That form makes large or fast moves cost more per unit.

### Cited Findings
- Cooper & Haltiwanger (RES 2006, 73(3):611-633) [PR] use convex C = (gamma/2)(I/K)^2 K, a fixed cost F proportional to K paid whenever the plant invests, and irreversibility (sell price p_s < buy price 1). They estimate by indirect inference on US LRD manufacturing plants. A mixed convex + nonconvex + irreversibility model fits best. — [NBER w7925 PDF](https://nber.org/system/files/working_papers/w7925/w7925.pdf); [RePEc RES 2006](https://econpapers.repec.org/RePEc:oup:restud:v:73:y:2006:i:3:p:611-633)
- Table 5 estimates (annual): mixed model gamma = 0.043, F = 0.00039, p_s = 0.967. Convex-only gamma = 0.125. Nonconvex-only F = 0.0333. Irreversibility-only p_s = 0.93. — [NBER w7925 PDF](https://nber.org/system/files/working_papers/w7925/w7925.pdf)
- The estimated fixed cost is about 0.04% of average plant profits. That is small, but it still shapes investment timing. — [NBER w7925 PDF](https://nber.org/system/files/working_papers/w7925/w7925.pdf)
- Plant-level moments [PR]:
  - inaction (|I/K| < 1%) 8.1% of plant-years;
  - spikes (I/K > 20%) 18%;
  - negative investment about 10.4%;
  - serial correlation of I/K 0.007;
  - correlation with profitability 0.245.
  - A convex-only model generates 0 spikes and serial correlation 0.479, so pure convexity smooths investment far too much. — [NBER w7925 PDF](https://nber.org/system/files/working_papers/w7925/w7925.pdf)
- Gourio & Rudanko (RES 2014) use phi(i,k) = i + (phi_k/2)(i/k - delta_k)^2 k with phi_k = 10 (benchmark, annual) and delta_k = 0.10. They cite other estimates of phi_k: about 6 (Gilchrist-Himmelberg), about 20 (Erickson-Whited), and about 30 (direct investment-q regressions). [PR] — [NBER w17191](https://www.nber.org/papers/w17191.pdf)

### Inferences
- **Capex scale for the sim firm.** Damodaran's sales/invested capital for Machinery is 1.95 (section 2). Annual sales of EUR 345.6M therefore imply invested capital of about EUR 177M. +10% capacity costs about EUR 17.7M in capex before adjustment costs. This matches the sim's own capex parameter (about EUR 15M) and is roughly 350 times the EUR 50k that passed in the live run.
- **Convex premium for speed, with phi_k = 10 (annual units).** Doing the +10% within one year (I/K above replacement = 0.10) adds (10/2)(0.1)^2 K = 0.05K, about EUR 8.9M, or about 50% on top of the purchase price.
  - With the Cooper-Haltiwanger mixed gamma = 0.043, the premium is only about 0.2%.
  - Recommendation: use phi in the 6 to 20 range as the firm-level anchor (low/high scenario). Apply it to the annualised investment rate, so that compressing a move into a single month is penalised heavily.
- **Fixed cost per project.** A per-move fixed cost F times K (0.0004 to 0.033 of K, i.e. about EUR 0.07M to 5.9M for K = 177M) discourages trivially small moves. The nonconvex-only estimate is the upper bound.
- **Irreversibility.** Disinvestment (selling capacity) should recover only 93% to 97% of book value [PR]. For specialised machinery this is likely lower in reality, but I found no source for that.

### Gaps
- I did not fetch primary texts for Hayashi (1982), Abel & Eberly (1994) or Dixit & Pindyck (1994). Their functional forms (marginal q = average q under linear homogeneity; a range of inaction between buy and sell thresholds) are standard, but this session has no quoted numbers from them.
- Unit conversion of the annual parameters to a monthly sim is my own inference.

## 2. Benchmarks for specific move types (machinery / industrial)

### Takeaway
For machinery firms the typical anchors are:
- net capex about 4% of sales;
- sales per euro of invested capital about 2;
- R&D about 2% of sales (US-listed; EU pump makers are typically higher, but unverified);
- total marketing about 7.7% of revenue (cross-industry, large firms).

Restructuring programmes at Nordic industrials cost about 1.5 to 2 times one year of run-rate savings, so they pay back in about 1.5 to 2 years.

### Cited Findings
- **Damodaran capex by sector (US, Jan 2026)** [DATA]. — [Damodaran capex](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/capex.html)
  - Machinery (105 firms): capex/depreciation 67.9%, net capex/sales 4.14%, sales/invested capital 1.95.
  - Electrical Equipment (112 firms): net capex/sales 3.08%, sales/invested capital 2.03.
  - Total market: net capex/sales 4.23%, sales/invested capital 0.82.
- **Damodaran R&D/sales (US, Jan 2026)** [DATA]: Machinery 2.03%, Electrical Equipment 3.95%, total market 3.74%. — [Damodaran R&D](https://pages.stern.nyu.edu/%7eadamodar/New_Home_Page/datafile/R&D.html)
- **Marketing budgets [GREY].** Gartner's 2025 CMO Spend Survey reports marketing budgets of 7.7% of company revenue, flat versus 2024. The sample is 402 CMOs in North America, the UK and Europe, mostly at firms with revenue above $1B. Paid media is 30.6% of the budget (about 2.4% of revenue). No B2B or industrial split is published in the release. — [Gartner press release](https://www.gartner.com/en/newsroom/press-releases/2025-05-12-gartner-2025-cmo-spend-survey-reveals-marketing-budgets-have-flatlined-at-seven-percent-of-overall-company-revenue)
- **Selling expenses in Compustat [PR].** Gourio & Rudanko report median SG&A/sales of 16.0% for low-selling-expense industries and 26.8% for high ones. Advertising/sales is 1.7% and 3.1% respectively. — [NBER w17191](https://www.nber.org/papers/w17191.pdf)
- **Restructuring, Sandvik 2024 (Swedish industrial machinery)** [GREY]. — [MarketScreener summary of Sandvik release](https://in.marketscreener.com/quote/stock/SANDVIK-AB-6491091/news/Sandvik-AB-Implements-Restructuring-Program-to-Continue-to-Strengthen-Operational-Efficiency-45810011)
  - Charges were about SEK 2.4bn (SEK 1.7bn mainly redundancy cash, 0.7bn non-cash), for about 1,100 redundancies.
  - Expected annual savings are about SEK 1.2bn: 80% of run-rate by end-2024 and 100% by end-2025. That is a cost/savings ratio of about 2.0x.
- **Restructuring, Electrolux 2013 programme** [GREY]. The planned charge was SEK 3.4bn for SEK 1.8bn annual savings (1.9x). SEK 2.8bn was actually charged (1.56x). Charges came in 2013 (SEK 1.6bn) and 2014 (SEK 1.2bn). — [Electrolux AR 2014](https://www.electroluxgroup.com/annualreports/2014/en/financial-reporting/report-by-the-board-of-directors/structural-changes/)

### Inferences
- **Sim firm baselines.** At EUR 345.6M/year:
  - maintenance-level net capex is about EUR 14M/yr (EUR 1.2M/month);
  - R&D baseline is about EUR 7M/yr (EUR 0.58M/month) at the US machinery ratio;
  - marketing is about EUR 26.6M/yr at the Gartner 7.7% figure. That is likely too high for B2B industrial, where the Gourio-Rudanko advertising share of 1.7% to 3.1% may be a better "push" anchor.
- **"Invest 20M in R&D"** is about 2.9 years of baseline R&D (see section 6 for its implied effect).
- **Cost-cutting moves.** Price a cut of X EUR/yr in fixed or marginal cost at about 1.5 to 2.0 times X as a one-off charge, phased in over about 12 to 24 months. The anchors are only two Nordic industrial cases [GREY].

### Gaps
- I could not reach Eurostat SBS for NACE C28 (investment rate, gross operating rate); the site returned a "sorry" redirect.
- I found no EU-specific Damodaran figures; Damodaran also publishes Europe files, but they were not fetched.
- I found no sourced numbers for:
  - B2B industrial customer acquisition cost (CAC);
  - the cost of opening a foreign sales office or distributor;
  - M&A/partnership transaction costs (advisory fees, integration costs as % of deal value);
  - McKinsey/BCG restructuring benchmarks.
- Das, Roberts & Tybout (Econometrica 2007) say sunk export entry costs are "typically large, but vary greatly across producers" (Colombian chemicals). The abstract gives no figures and the monetary estimates were not retrieved. — [NBER w8629](https://nber.org/papers/w8629)

## 3. Customer capital and market penetration as priced stocks

### Takeaway
Two citable forms can price the "marketing push" and "enter a market" moves:
- **Arkolakis (2010):** the cost of reaching a share n of a market is convex and explodes as n approaches 1.
- **Gourio & Rudanko (2014):** customers are a stock that depreciates at about 15%/yr and is built by quadratic-cost sales effort.

### Cited Findings
- **Arkolakis (JPE 2010)** [PR]. The cost of reaching fraction n of consumers in a market of size L is f(n,L) = (L^alpha/psi) * [1 - (1-n)^(1-beta)]/(1-beta), with beta >= 0. For beta = 1 this becomes -(L^alpha/psi) ln(1-n). — [NBER w14214](https://www.nber.org/papers/w14214.pdf)
  - Marginal cost (L^alpha/psi)(1-n)^(-beta) rises without bound as n approaches 1.
  - beta = 0 reproduces the fixed-entry-cost (Melitz/Chaney) case.
  - The benchmark is beta = 1, because the data suggest "a beta closer to 1 rather than to 0."
  - The cost of reaching consumers falls with population at elasticity 0.56, which implies alpha of about 0.44 (inferred).
- **Gourio & Rudanko (RES 2014, 81(3):1102-1136)** [PR]. — [NBER w17191](https://www.nber.org/papers/w17191.pdf); [RePEc](https://econpapers.repec.org/RePEc:oup:restud:v:81:y:2014:i:3:p:1102-1136)
  - Customer stock law of motion: n' <= (1 - delta_n) y.
  - Matching function: m = xi l_b^gamma l_s^(1-gamma), with gamma = 0.11 and xi = 0.096.
  - Sales-force cost: w kappa(l_s) = w (kappa0/2) l_s^2, which is convex in sales effort. There is also an up-front discount to new customers.
  - Churn: delta_n = 0.15/yr, with cited ranges of 10% to 26%.
  - At the benchmark, selling expenses are about 5% of sales.
  - High-selling-expense industries have median Tobin's q of 1.648 versus 1.014, and markups of 1.605 versus 1.376.

### Inferences
- **Customer base stock.** Model the customer base B as a stock with 15%/yr (about 1.3%/month) decay. Marketing spend M buys gross additions with diminishing returns, for example additions = a*M^0.5 (from quadratic effort cost). Without maintenance, any "+appeal from marketing" fades.
- **Market access.** Use the Arkolakis form with beta = 1:
  - the cost to raise reach from n0 to n1 is (S/psi)*ln((1-n0)/(1-n1)), where S scales with market size^0.44;
  - going from 0% to 50% reach costs ln2 ≈ 0.69 units, and from 50% to 90% costs ln5 ≈ 1.61 units, about 2.3 times as much for less extra reach;
  - calibrate psi so that baseline marketing spend sustains the current reach.

### Gaps
- The absolute monetary scale of psi for European industrial-equipment markets was not found.

## 4. Real options, hurdle rates and screening rules

### Takeaway
Firms in practice require about 15% nominal hurdle rates, about twice their WACC. Option-to-wait proxies explain the premium much better than CAPM. A sim can screen moves with an NPV test at r = 15% (or WACC + about 7pp).

### Cited Findings
- **Jagannathan, Matsa, Meier & Tarhan (JFE 2016; NBER w16770)** [PR]. — [NBER w16770 PDF](https://www.nber.org/papers/w16770.pdf); [abstract](https://www.nber.org/papers/w16770)
  - Mean hurdle rate is 14.8% (119 respondents); the median is 15.0%.
  - WACC is "about half" of the average hurdle rate. Regression intercepts imply 6.3 to 7.7pp of the hurdle rate is unexplained by WACC.
  - 71.8% of firms say their hurdle rate represents WACC.
  - Proxies for the option to wait explain about 35% of cross-sectional variation; CAPM explains about 10%.
  - Capital rationing is not supported as an explanation; managerial or organisational constraints and the option to wait are.
  - The paper cites Graham & Harvey (2001): 74% of firms use the CAPM.

### Inferences
- **Screening rule.** Accept a proposed move only if the scenario LLM's cash-flow effects give NPV > 0 at 15%/yr (about 1.17%/month). Payback under this rule is about 4 to 5 years for perpetuity-like gains (inferred).
- **Price consistency check.** Compute the NPV of the claimed effect at 15%. If the move's price is far below that NPV, the move is underpriced (for example, a +10% capacity for EUR 50k).
- **Irreversible moves** (capacity, market entry) deserve the premium; reversible moves (marketing) could use WACC.

### Gaps
- Dixit & Pindyck's quantitative results (for example, that the trigger value multiple exceeds 1 by a factor depending on volatility) are not retrieved here. Graham & Harvey's payback-usage percentages were not retrieved either.

## 5. Time-to-build and gestation lags

### Takeaway
New plant capacity takes about 2 years to build, largely independent of project size or the business cycle. R&D effects arrive with roughly 1 to 3 year lags, and mean lags in some studies are 4 to 6 years.

### Cited Findings
- **Koeva (IMF WP 00/138, "The Facts About Time-to-Build")** [PR-working paper]. "Average construction lead time for new plants is around two years in most industries." Only 9% of firms delay or abandon projects, and lead times are not sensitive to the cycle or to project size. — [IDEAS](https://ideas.repec.org/p/imf/imfwpa/2000-138.html)
- **R&D lags, surveyed by Hall, Mairesse & Mohnen (2010)** [PR]. — [NBER w15622](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
  - Mansfield: median lag of about 3 years.
  - Pakes-Schankerman: gestation of about 1.2 to 2.5 years.
  - Ravenscraft-Scherer: mean of 4 to 6 years.

### Inferences
- **Capacity.** In a monthly sim, a capacity investment should pay out cash over about 12 to 24 months and deliver capacity at completion (or in tranches).
- **Expansion of existing lines.** Brownfield expansion of existing lines is likely shorter than 24 months, but I have no source for that.
- **R&D.** Deliver R&D-driven appeal or cost gains with a 12 to 36 month lag.

### Gaps
- No per-industry machinery figure from Koeva was retrieved.
- I did not retrieve sources for Kydland-Prescott's 4-quarter assumption.

## 6. Cost elasticities: money per 1% change in cost, appeal or access

### Takeaway
The R&D output elasticity is about 0.08 (range 0.01 to 0.25) on an R&D stock depreciating at about 15%/yr. A 1% gain therefore needs about a 12.5% increase in the R&D stock, which is very expensive. This directly refutes "EUR 20M buys +10% appeal" for a firm of this size.

### Cited Findings
- **Output elasticity of R&D capital:** typically 0.01 to 0.25, centred about 0.08. Within-firm estimates are lower or often insignificant. [PR] — [NBER w15622](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- **Private gross return to R&D:** "more likely to be in the 20% to 30% range"; dual cost-function estimates are about 10% to 20%. [PR] — [NBER w15622](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- **R&D depreciation:** 15% is conventional; estimates range from 10% to 36%. [PR] — [NBER w15622](https://nber.org/system/files/working_papers/w15622/w15622.pdf)

### Inferences
- **Steady-state R&D stock.** Baseline R&D of EUR 7M/yr with delta = 0.15 and growth of about 3% gives a stock of about 7/0.18 ≈ EUR 39M.
- **EUR 20M of extra R&D** raises the stock by about 51%. With elasticity 0.08, that is ln(1.51) × 0.08 ≈ +3.3% productivity/appeal, delivered after a 1 to 3 year lag and decaying at 15%/yr.
- **+10% appeal** would require the stock to rise about 3.3x, an extra roughly EUR 90M.
- **Return cross-check.** EUR 20M at a 20% to 30% gross return should yield EUR 4M to 6M/yr of extra profit. On the sim's gross-profit base of about EUR 109M/yr, that is about +4% to 5.5%, consistent with the estimate above.
- **Marginal cost.** A permanent 1% marginal-cost cut is worth about 0.68% of revenue/yr (1 − GM 31.6%) ≈ EUR 2.4M/yr. Priced as a restructuring move at 1.5 to 2x annual savings, it costs about EUR 3.5M to 4.7M one-off. Priced via R&D at elasticity 0.08, it needs a 12.5% stock increase (about EUR 5M) plus lags.
- **Capacity.** About EUR 1.77M of capex per 1% capacity, at sales/invested capital 1.95, plus the convex premium for speed (section 1).

### Gaps
- I found no sourced elasticity of B2B demand or "appeal" with respect to marketing spend for industrial goods; advertising elasticity meta-analyses were not retrieved.
- There is no direct literature on the cost of a pump/separator product generation.
