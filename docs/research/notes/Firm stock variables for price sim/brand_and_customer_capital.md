# Brand goodwill capital and customer-base capital as carried-over firm state variables in dynamic price-competition models

Scope: how goodwill and customer base are modelled, empirical decay rates (converted to month/quarter/year), and functional forms mapping them into a demand shifter ("product appeal") and/or "market access". Context: round-based Bertrand-Nash differentiated-products sim for B2B industrial equipment (pumps, separators); stocks evolve as stock' = (1-δ)·stock + investment.

Verification status key: **[verified]** = checked against the paper's text, abstract or a direct secondary description fetched this session; **[secondary]** = checked only via a citing paper; **[unverified]** = not found or not checked, kept in Gaps.

Decay-rate conversion convention used throughout: with geometric carryover (retention) λ per period, the stock keeps λ^n after n periods. A "90% duration interval" of N months means λ_month^N = 0.1, so λ_month = 0.1^(1/N). Per-period decay δ = 1 − λ. Conversions are my arithmetic, not numbers from the sources.

---

## 1. Nerlove & Arrow (1962) goodwill model: law of motion and how goodwill enters demand

### Takeaway
Nerlove–Arrow treat advertising as investment in a goodwill stock that depreciates at a constant proportional rate (dG/dt = a − δG; discrete form G_t = a_t + (1−δ)G_{t−1}). Demand is q = f(p, G, z), with goodwill as a demand shifter, not advertising directly. This matches the project's stock' = (1−δ)·stock + investment rule exactly.

### Cited Findings
- **[secondary]** Grabowski (1977, NBER *Explorations in Economic Research*) describes the N-A model as the basis for his empirical work. Goodwill "depreciates at a rate which is proportional to the value of the stock at any moment of time". Discrete form: C_t = A_t + (1−λ)C_{t−1}, where A is advertising and λ the depreciation rate. Demand is Q(t) = f[P(t), G(t), Z(t)], where G(t) is "the goodwill capital stock at time t produced by current and past advertising outlays" — [Grabowski 1977, NBER chapter c9107](https://www.nber.org/system/files/chapters/c9107/c9107.pdf)
- **[secondary]** The N-A optimality result, as Grabowski states it: the optimal advertising-to-sales ratio is directly proportional to the advertising elasticity of demand and to the markup. It is inversely related to the discount rate and the depreciation rate. Grabowski finds predicted optimal ratios within about 20% of actual ratios for cigarettes, soft drinks and cereals, while beer advertises at about double the predicted optimum — [Grabowski 1977](https://www.nber.org/system/files/chapters/c9107/c9107.pdf)

### Inferences
- The project's stock-accumulation equation *is* the N-A discrete law of motion. Citing N-A (1962, *Economica* 29(114):129–142) for it is appropriate.
- N-A leave f(p, G, z) general. Any specific mapping such as appeal = α0 + β·ln(1+G) is a **modelling choice**, not part of N-A.
- The N-A steady state is G* = a/δ (from dG/dt = 0). A firm that spends a constant a per round converges to a/δ. With δ near 0.5–0.6 per year this happens within a few rounds of annual length.

### Gaps
- I did not fetch the original 1962 *Economica* text. The equation and demand form are confirmed only through Grabowski's description, and the notation differs (λ, C vs. δ, G or A).

---

## 2. Empirical advertising carryover/decay and elasticities

### Takeaway
Classic meta-analyses put the average advertising carryover at about 0.5 per data period (mixed intervals). For frequently purchased consumer goods, 90% of the effect is gone within about 3–9 months (Clarke 1976), or 6–9 months after correcting for aggregation (Leone 1995). That implies monthly retention of about 0.68–0.77, i.e. almost total decay within a year. Mean brand advertising elasticities are 0.12 short-run and 0.24 long-run (Sethuraman, Tellis & Briesch 2011). These numbers come from B2C consumer goods. B2B studies were explicitly excluded from the 2011 meta-analysis.

### Cited Findings
- **[verified, via citing paper]** Clarke, Darral G. (1976), "Econometric Measurement of the Duration of Advertising Effect on Sales," *JMR* 13 (Nov), 345–357. Assmus, Farley & Lehmann (1984) cite Clarke for the finding that 90% of the cumulative effect of advertising for **mature, frequently purchased, low-priced products** occurs within **three to nine months**. The brief's "3–15 months" is **not** what this source reports — [Assmus, Farley & Lehmann 1984, JMR](https://www.Gwern.net/doc/economics/advertising/1984-assmus.pdf)
- **[verified]** Assmus, Farley & Lehmann (1984) report a mean carryover coefficient (on the lagged dependent variable) of **0.468** (SD 0.306, n = 114) and suggest "about .5" as a prior. Carryover coefficients look "relatively invariant in relation to measurement period" (citing Weinberg & Weiss 1982), even though the implied duration interval varies — [Assmus et al. 1984](https://www.Gwern.net/doc/economics/advertising/1984-assmus.pdf)
- **[verified, abstract]** Leone (1995, *Marketing Science* 14(3) G141, "Generalizing what is known about temporal aggregation and advertising carryover") explains the inconsistent carryover estimates from aggregated data as an aggregation artefact. It supports the generalization that "the average advertising duration interval is of brief duration—typically between six and nine months" — [Leone 1995, Marketing Science](https://pubsonline.informs.org/doi/fpi/10.1287/mksc.14.3.G141)
- **[verified]** Sethuraman, Tellis & Briesch (2011, *JMR*), 56 studies from 1960–2008:
  - Short-term: 751 estimates, mean **0.12**, median 0.05.
  - Long-term: 402 estimates, mean **0.24**, median 0.10.
  - Long-term elasticity = short-term / (1 − carryover).
  - Elasticities are higher for **durables** than nondurables (durables stay significant in the long-term model).
  - Elasticities have declined over time: short-term mean 0.13 before 1980 and 0.10 after.
  - The paper **excludes B2B advertising** because B2B studies are few and mostly concern journal advertising to physicians.

  [Sethuraman, Tellis & Briesch 2011](https://www.Gwern.net/doc/economics/advertising/2011-sethuraman.pdf)
- **[verified]** Sethuraman et al. (2011) report no new pooled carryover mean. They cite only Assmus et al.'s 0.468 — [Sethuraman et al. 2011](https://www.Gwern.net/doc/economics/advertising/2011-sethuraman.pdf)
- **[verified, abstract]** Dubé, Hitsch & Manchanda (2005, *QME* 3(2):107–144, "An Empirical Model of Advertising Dynamics"):
  - The model is estimated on the frozen-entrée category.
  - It finds a **threshold effect** in the goodwill-to-demand response, qualitatively similar to an S-shape, robust across functional forms.
  - The threshold implies firms should **pulse** advertising in equilibrium.
  - The abstract and summary page I fetched report **no numerical decay rate**.

  [Dubé, Hitsch & Manchanda 2005, Springer](https://link.springer.com/article/10.1007/s11129-005-0334-2)
- **[verified, abstract]** Bronnenberg, Dubé & Gentzkow (2012, *AER* 102(6):2472–2508):
  - Brand preferences are formed by consumers' life histories and are "highly persistent once formed".
  - Experiences "50 years in the past" still significantly affect current consumption.
  - Preference heterogeneity explains 40% of geographic variation in market shares.

  [BDG 2012, NBER w16267](https://www.nber.org/papers/W16267)

### Conversions (my arithmetic)
| Source / assumption | Monthly retention | Monthly decay | Quarterly decay | Annual decay |
|---|---|---|---|---|
| 90% gone in 3 months (Clarke, lower end) | 0.464 | 54% | 90% | ~100% |
| 90% gone in 6 months (Leone, lower end) | 0.681 | 32% | 68% | 99% |
| 90% gone in 9 months (Clarke/Leone, upper end) | 0.774 | 23% | 54% | 95% |
| 90% gone in 15 months (brief's figure, unverified) | 0.858 | 14% | 37% | 84% |
| CHS 60%/yr (Section 6) | 0.927 | 7.4% | 20.5% | 60% |

### Inferences
- There is a **large gap** between short-lived *advertising carryover* (about 90%+ per year for consumer packaged goods (CPG)) and very persistent *brand capital* (BDG: decades). One way to reconcile them: sales-response carryover from a single campaign decays fast, while an accumulated brand preference stock (formed by experience and use) decays slowly. This argues against one stock with one δ standing for both.
- For annual rounds, a goodwill stock driven purely by advertising would carry almost nothing over between rounds at the Clarke/Leone rates. Unless the stock represents something more durable, it is effectively a flow. For quarterly rounds, δ ≈ 0.5–0.7 per quarter is consistent with Clarke/Leone.
- All of these estimates are from B2C, mostly frequently purchased goods. Transferring them to industrial pumps or separators is a **judgement call**. There is no empirical basis in these sources for B2B equipment.

### Gaps
- I could not verify the "3–15 months" range attributed to Clarke. The source I checked says 3–9 months for mature, frequently purchased, low-priced products. Clarke's full paper (which may report a wider range across all studies) was not fetched.
- Leone's corrected carryover coefficient and data-interval specifics were not visible in the fetched abstract.
- No numeric goodwill decay rate was extracted from Dubé, Hitsch & Manchanda (2005). The full paper is needed.
- No figure on how fast BDG migrants' shares converge (e.g., share of gap closed on arrival) was verified. The abstract gives only the 50-year persistence and the 40% figures.
- No B2B or industrial advertising-carryover estimates were found.

---

## 3. Dynamic oligopoly with goodwill plus price competition (Doraszelski & Markovich 2007; Roberts & Samuelson 1988)

### Takeaway
Doraszelski & Markovich (2007, *RAND*) is a direct template for the project's design: firms play a static **Bertrand–Nash price game with logit demand** each period, and goodwill is a discrete, stochastically depreciating state chosen by investment. They compare two mappings: goodwill as an **additive utility shifter** (≈ "appeal"), and **awareness** as the fraction of consumers whose choice set contains the firm (≈ "market access"). The two mappings produce qualitatively different industry dynamics.

### Cited Findings (all [verified] from the RAND PDF)
- **Product market:** "firms compete in the product market by setting prices (p1, p2)". The static Nash-in-prices equilibrium is computed from first-order conditions. Profit is M·D·p with zero marginal cost — [Doraszelski & Markovich 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- **Goodwill model:**
  - Utility is u = v_i − p + ε with type-1 extreme-value errors (logit), plus an outside good.
  - Share: D1 = exp(v_i − p1) / (1 + exp(v_i − p1) + exp(v_j − p2)).
  - **Goodwill enters linearly in utility (identity mapping)** on a grid v_i = 0.5·i, i = 0…20.

  [D&M 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- **Awareness model:**
  - All firms share the same quality v, and s_i is the share of consumers aware of firm i.
  - D1 = s_i(1−s_j)·exp(v−p1)/(1+exp(v−p1)) + s_i·s_j·exp(v−p1)/(1+exp(v−p1)+exp(v−p2)).
  - Consumers aware only of firm 1 see a monopoly choice set; consumers aware of both see a duopoly choice set.

  [D&M 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- **Law of motion (stochastic, Ericson–Pakes style):**
  - Advertising x costs k·x and succeeds with probability x/(1+x), so returns diminish.
  - The stock is "forgotten" (drops one level) with probability δ, baseline **δ = 0.3**.
  - Interior transitions: Pr(up) = (1−δ)x/(1+x), Pr(down) = δ/(1+x).
  - The period is a quarter (β = 1/1.02 per quarter).

  [D&M 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- **Results:**
  - Goodwill model: industry structure depends on M/k. At M/k = 2 it is extremely asymmetric (one large, one small firm); at M/k = 10 it is symmetric with two large firms.
  - Awareness model: structure depends on v. At v = 4 it is symmetric; at v = 8 a preemption race gives a large and a medium firm.
  - Under goodwill, advantage comes from cost/benefit considerations. Under awareness, it comes from product-market competition ("more is less").

  [D&M 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- **[verified, abstract]** Roberts & Samuelson (1988, *RAND J. Econ.* 19(2):200–220) build a dynamic model of **nonprice** (advertising) competition in U.S. cigarettes. Advertising durability creates intertemporal links. Advertising can affect both market shares and total market size. Their estimates show firm advertising "primarily affects the level of market demand", with effects on rivals' shares arising through the number of brands. Firms behave as if their advertising alters rivals' future advertising — [Roberts & Samuelson 1988, IDEAS](https://ideas.repec.org/a/rje/randje/v19y1988isummerp200-220.html)

### Inferences
- D&M's goodwill model gives the natural **appeal mapping**: appeal_i = (scale)·G_i added to logit utility. Their linear-in-grid form gets diminishing returns from the *investment technology* (x/(1+x)) and from logit saturation, not from a concave G→utility map. If the project's investment is deterministic and linear (stock' = (1−δ)stock + I), concavity has to go somewhere else: in the G→appeal map (e.g., β·ln(1+G)), in a convex investment cost, or simply in logit saturation.
- D&M's awareness model is a direct literature precedent for a **market-access** mapping: the stock sets the share of buyers whose consideration set includes the firm. In B2B this is a natural interpretation of vendor-list or approved-supplier status.
- D&M's δ = 0.3 is a per-quarter *probability of dropping one grid step*, not a proportional decay rate. It is a calibration choice, not an estimate.
- Roberts & Samuelson suggest advertising may mainly expand category demand rather than steal share. In a fixed-market-size sim, that channel is absent unless the outside good's utility responds to aggregate goodwill.

### Gaps
- I did not verify whether D&M report sensitivity to δ, or what grid-to-utility scale they treat as realistic.
- The Roberts & Samuelson full text (depreciation estimate for advertising stock) was not fetched.

---

## 4. Customer base / switching costs (Klemperer; Farrell & Klemperer; Phelps & Winter; Gourio & Rudanko; Gilchrist et al.) and B2B churn

### Takeaway
In switching-cost and customer-market models, the customer base is a slowly moving state, and **lagged market share or a habit stock** enters current demand or value. This creates an invest (price low to build share) versus harvest (price high on locked-in customers) trade-off. Calibrated customer-base decay rates in macro models are far lower than advertising decay: **about 15%/yr churn** (Gourio–Rudanko) and **5%/quarter habit depreciation** (Gilchrist et al.). Durable-equipment aftermarkets (parts, service) are the textbook installed-base lock-in case.

### Cited Findings
- **[verified, abstract]** Klemperer (1995, *REStud* 62(4):515–539) surveys competition with consumer switching costs:
  - "a firm's current market share is an important determinant of its future profitability".
  - It describes the trade-off between low prices that build share and "setting a high price to harvest profits by exploiting its current locked-in customers".
  - It also covers introductory offers, price wars, and multi-product firms.

  [Klemperer 1995, IDEAS](https://ideas.repec.org/a/oup/restud/v62y1995i4p515-539..html)
- **[verified]** Farrell & Klemperer, "Coordination and Lock-In: Competition with Switching Costs and Network Effects" (Handbook of IO vol. 3, 2007; Berkeley-hosted draft):
  - **Two-period model:** "bargains-then-ripoffs" pricing, where the lifecycle price is set by lifecycle costs.
  - **Value dependence:** in several two-firm models, next-period value "depends only on current-period market share".
  - **Price dynamics:** in Beggs–Klemperer, price rises with the previous-period share, so large firms act as "fat cats" and early markets see penetration pricing.
  - **Interest rates:** higher rates push prices up, because they lower the value of future share.
  - **Aftermarkets:** they discuss "follow-on" goods such as spare parts and repair services for a capital good, the Kodak/ITS aftermarket case, and the warning that high service prices alone do not prove a competitive problem.
  - **B2B evidence:**
    - Greenstein (1993): switching costs were an important source of incumbent advantage in federal procurement of mainframes.
    - Kim et al. (2003): switching costs in Norwegian bank loans of about 4.12% of the loan.

  [Farrell & Klemperer draft](https://eml.berkeley.edu/~farrell/ftp/lockin2.pdf)
- **[verified]** Gourio & Rudanko (2014, *REStud* 81(3):1102–1136, "Customer Capital"):
  - Product markets have search frictions, so firms spend resources (selling expenses) to acquire customers, and long-term relationships make the **customer base a slowly adjusting state variable**. This affects investment, sales, markups, responses to shocks, and the investment–q relation.
  - Law of motion: n' ≤ (1−δn)·y. New customers = l_s·η(θ) with η(θ) = ξθ^γ (γ = 0.11, ξ = 0.096). Each customer buys one unit, so sales are capped by customers: y ≤ n + l_s·η(θ).
  - Calibration: **δn = 0.15 per year** (model solved monthly), justified with cell-phone churn of 1–2.5% monthly, online banking 10–20%/yr and supermarket switching 10–25%/yr.
  - Data: median SGA/sales is 0.160 (low-selling-expense industries) vs 0.268 (high); advertising/sales is 0.017 vs 0.031.

  [NBER w17191 abstract](https://www.nber.org/papers/W17191); [NBER w17191 PDF](https://www.nber.org/system/files/working_papers/w17191/w17191.pdf)
- **[verified]** Gilchrist, Schoenle, Sim & Zakrajšek (2017, *AER* 107(3):785–823, "Inflation Dynamics During the Financial Crisis"):
  - **Customer base:** modelled as good-specific external **deep habits**, s_it = ρ·s_{i,t−1} + (1−ρ)·c_it.
  - **Demand:** c_jit = (p_it/p̃_t)^(−η) · s_{i,t−1}^(θ(1−η)) · x_t, so the lagged customer-base stock is a **multiplicative demand shifter**.
  - **Calibration (quarterly):** ρ = **0.95** ("only 5 percent of the habit stock is depreciated in a quarter"), θ = −0.8, η = 2, β = 0.99.
  - **Evidence:** liquidity-constrained firms *raised* prices in late 2008 (more than 25 pp annualized industry-adjusted inflation relative to unconstrained firms). The effect was stronger for high-SG&A firms. Interpretation: firms harvest the customer base when internal funds are costly.

  [GSSZ NBER w22827](https://www.nber.org/papers/w22827.pdf)
- **Industrial aftermarket / installed base (consultancy; not peer-reviewed):**
  - McKinsey: across 30 industries, aftermarket services average about **25% EBIT margin vs 10%** for new equipment. Attach rates are 70–100% for direct-selling OEMs vs 30–50% via distributors. Aftermarket lifetime value is about 30% of sales price for heavy trucks vs **75% for gas turbines**. No renewal or retention rate is given — [McKinsey, Industrial aftermarket services](https://www.mckinsey.com/~/media/McKinsey/Industries/Advanced%20Electronics/Our%20Insights/Industrial%20aftermarket%20services%20Growing%20the%20core/Industrial-aftermarket-services-Growing-the-core-final.pdf)
  - BCG (2025): service-focused industrial firms earn a third or more of income from services. Services gross margins are about double the 15–25% typical for equipment, and spare parts/consumables average about 50% gross margin. Equipment makers with direct customer access earn about 33% of revenue from services vs 17% for component makers — [BCG 2025](https://www.bcg.com/publications/2025/aftermarket-services-drive-growth-for-industrial-manufacturers)
- **B2B retention benchmarks (low reliability):** CustomerGauge reports median retention of 65% for manufacturing, **83% for "B2B industry services"**, 60% for logistics, 44% for wholesale, and about 72.5% across B2B overall. It gives **no methodology, sample size or period**, and the page has internal inconsistencies (median vs. average; wholesale churn mislabelled) — [CustomerGauge](https://customergauge.com/blog/average-customer-retention-rate-by-industry)

### Conversions (my arithmetic)
- Gourio–Rudanko δn = 0.15/yr: quarterly retention 0.960 (4.0% decay per quarter), monthly retention 0.987 (1.35% per month).
- GSSZ ρ = 0.95/quarter: annual retention 0.815 (18.5% decay per year).
- The two macro calibrations agree on about **15–19% annual customer-base decay**, roughly 3–4x more persistent than the CHS brand rate (60%/yr) and far more persistent than CPG advertising carryover.

### Inferences
- The two papers map the customer base into demand differently. GSSZ use lagged stock^(power) as a multiplicative demand shifter, i.e. log-linear: ln demand gains θ(1−η)·ln s, which is equivalent to an additive ln(s) term in a logit-style index. G–R use customers as a **capacity on sales** (y ≤ n + new matches), which is closer to "market access". Both are modelling choices.
- In switching-cost models the customer base is built by **past sales** (low prices), not by a separate investment. For the sim, the natural law of motion is CB' = (1−δ_churn)·CB + (sales this round). That differs from goodwill, which is built by spending. This is the strongest argument for keeping two stocks.
- For pumps and separators, the installed base produces aftermarket parts and service revenue with high margins (McKinsey/BCG). A per-unit service annuity on the installed base could be routed through the "wildcard money" input, separately from any demand-shifter role. That is a modelling choice, not drawn from the academic sources.
- The suggested 85–95% B2B contract renewal range is **not verified** by any source found. The only figure found is CustomerGauge's 83% for B2B industry services, which has weak methodology. The G–R calibration of 85% annual retention for consumer relationships is a defensible, citable anchor at the low end of the brief's range.

### Gaps
- Phelps & Winter (1970) "customer markets" was not fetched or verified this session.
- Klemperer (1987) original papers (QJE "Markets with consumer switching costs"; RAND "The competitiveness of markets with switching costs") were not fetched. Only the 1995 survey abstract was.
- No peer-reviewed estimate of industrial-equipment customer churn or service-contract renewal rates was found.
- No empirical lagged-share/state-dependence coefficient specifically for B2B equipment was found.

---

## 5. One stock or two? Which input should each map to, and with what functional form?

### Takeaway
The literature supports **two stocks with very different decay rates and different accumulation drivers**:
- **Goodwill/brand** is built by marketing spend, decays fast (consumer goods: about 50–60%+/yr or more), and maps naturally to **appeal** (an additive logit-utility shifter, as in D&M's goodwill model).
- **Customer base/installed base** is built by past sales, decays slowly (about 15–19%/yr in macro calibrations), and maps naturally to **market access** (consideration/awareness share as in D&M's awareness model, or a sales cap as in G–R). It can alternatively map to a log appeal shifter as in GSSZ.

The specific functional forms are modelling choices.

### Cited Findings
- D&M (2007) show that the *same* advertising stock gives qualitatively different equilibrium industry structures depending on whether it enters as a utility shifter (goodwill) or as a consideration-set share (awareness). The mapping choice therefore matters for outcomes — [D&M 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- Measured decay differs by an order of magnitude:
  - CPG ad carryover: about 90% gone in 3–9 months — [Assmus et al. 1984](https://www.Gwern.net/doc/economics/advertising/1984-assmus.pdf); [Leone 1995](https://pubsonline.informs.org/doi/fpi/10.1287/mksc.14.3.G141)
  - CHS brand equity: 60%/yr — [CHS](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/Intangible%20Capital%20and%20U.S%20Economic%20Growth.pdf)
  - Customer base: 15%/yr — [Gourio–Rudanko](https://www.nber.org/system/files/working_papers/w17191/w17191.pdf); 5%/qtr — [GSSZ](https://www.nber.org/papers/w22827.pdf)
- The customer base is accumulated through sales or habit (GSSZ: s' = ρs + (1−ρ)c; G–R: n' = (1−δ)y), not through a separate spending line — [GSSZ](https://www.nber.org/papers/w22827.pdf); [G–R](https://www.nber.org/system/files/working_papers/w17191/w17191.pdf)
- Threshold/S-shaped response of demand to goodwill is found empirically in Dubé, Hitsch & Manchanda (2005). This argues that concave-everywhere forms like ln(1+G) may miss low-level thresholds — [DHM 2005](https://link.springer.com/article/10.1007/s11129-005-0334-2)
- Diminishing returns can enter through the investment technology (D&M: success probability x/(1+x)) rather than through the stock→demand map — [D&M 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)

### Inferences (modelling choices; not empirical findings)
- **Goodwill G → appeal:** appeal_i = α0 + β·G_i (D&M identity form, relying on logit saturation for diminishing returns) or β·ln(1+G_i) (adds concavity, which suits a deterministic linear accumulation rule). An S-shaped option, β·G^k/(G0^k + G^k), would capture the DHM threshold. Law of motion: G' = (1−δ_G)·G + spend, with δ_G ≈ 0.6/yr (CHS) for annual rounds, or ≈ 0.2/quarter.
- **Customer base CB → market access:** access_i = CB_i/(CB_i + κ), or the share of buyers considering i, as in D&M awareness. Alternatively ln(CB) as an additive appeal term (GSSZ-style). Law of motion: CB' = (1−δ_CB)·CB + units sold, with δ_CB ≈ 0.15/yr (G–R), i.e. about 0.04/quarter.
- For B2B pumps and separators, the installed base matters on three channels, all modelling choices:
  - **Repeat/replacement purchase preference** (→ access or appeal).
  - **Aftermarket service margin** (→ wildcard money per unit of installed base). McKinsey/BCG margins suggest this can be large.
  - **Switching cost** (→ incumbent advantage). Farrell & Klemperer's harvesting/investing logic implies firms with large customer bases price higher, which emerges naturally if CB raises appeal or access.
- If only one stock is affordable, the evidence favours a **customer-base/relationship stock** over pure advertising goodwill for B2B industrial equipment. Advertising carryover evidence is almost entirely B2C, and it decays too fast to matter across annual rounds.

### Gaps
- No source gives an empirically estimated B2B mapping from customer base or goodwill into utility or consideration. All forms above are choices to calibrate.

---

## 6. Intangible capital measurement: Corrado, Hulten & Sichel (2009) depreciation rates

### Takeaway
CHS use **60%/yr depreciation for brand equity (advertising)** and **40%/yr for firm-specific resources** (organizational capital). The brief's "~55%" figure for brand equity is incorrect: CHS use 60%. These are the authors' readings of the literature, i.e. calibration assumptions, not new estimates.

### Cited Findings
- **[verified]** CHS (2009, *Review of Income and Wealth*, "Intangible Capital and U.S. Economic Growth") annual depreciation rates:

  | Category | Annual depreciation | Basis |
  |---|---|---|
  | Brand equity (advertising) | **60%** | "our interpretation of this literature is that advertising capital depreciates by 60 percent per year", implying a service life under three years |
  | Firm-specific resources (training, management time, organizational change) | **40%** | Average of the brand and R&D rates; training lasts long, while reorganization has an "organizational forgetting" component |
  | R&D | 20% | Middle of the 11–26% literature range |
  | Computerized information/software | 33% | — |

  [CHS 2009, UMD PDF](https://www.econ.umd.edu/sites/www.econ.umd.edu/files/pubs/Intangible%20Capital%20and%20U.S%20Economic%20Growth.pdf)

### Conversions (my arithmetic)
- 60%/yr → quarterly retention 0.795 (20.5% per quarter), monthly retention 0.927 (7.4% per month).
- 40%/yr → quarterly retention 0.880 (12.0% per quarter), monthly retention 0.958 (4.2% per month).

### Inferences
- The CHS 60%/yr brand rate is far *slower* than the Clarke/Leone sales-response carryover (95–99%/yr). CHS measure the accumulated *capital* value, not the short-run sales response. For a stock that should persist across annual rounds, 60%/yr is the more usable, citable anchor.
- The CHS 40% organizational-capital rate sits between brand (60%) and customer base (15–19%). It could anchor a B2B "relationship/sales-organization" stock if the sim wants one stock between the two.

### Gaps
- I did not check later revisions (e.g., Corrado et al. INTAN-Invest, or BEA-style estimates) for updated brand depreciation rates.
