# Physical capital / production capacity as a carried-over firm state in dynamic oligopoly with price competition

Scope note: 19 tool calls. Primary texts I read: Besanko & Doraszelski (2004) full text (Wharton-hosted PDF), Besanko, Doraszelski, Lu & Satterthwaite (2010) full text (two copies), Ryan's 2005 MIT working-paper version of the cement paper (not the 2012 Econometrica text, which is paywalled), the Econometrica 2012 abstract page, the Cooper & Haltiwanger NBER abstract, the BLS Monthly Labor Review (2022) article on depreciation rates, and the BEA Fixed Assets methodology. I could NOT retrieve BEA's asset-by-asset depreciation table (apps.bea.gov blocked the fetch), so per-asset BEA equipment rates are a gap. I did not open Doraszelski & Pakes (2007) or Kreps-Scheinkman beyond index pages.

## 1. How the literature models capacity as a state variable next to a price or quantity stage

### Takeaway
The standard setup in the Ericson-Pakes tradition goes like this. Capacity is a discrete per-firm state. Investment adds to it, sometimes stochastically and sometimes in lumps. Depreciation is a probabilistic shock that knocks off one unit. Each period a static price or quantity game is solved given the capacities. With price competition, capacity enters either as a hard Bertrand-Edgeworth constraint or as a "soft" constraint where marginal cost explodes near the cap. Price versus quantity competition, and the depreciation rate, change the long-run industry structure in important ways.

### Cited Findings
**Kreps & Scheinkman (1983)**
- "Quantity Precommitment and Bertrand Competition Yield Cournot Outcomes," *Bell Journal of Economics* 14(2), Autumn 1983, pp. 326-337 — [RePEc](https://econpapers.repec.org/RePEc:rje:bellje:v:14:y:1983:i:autumn:p:326-337); [Stanford GSB](https://www.gsb.stanford.edu/faculty-research/publications/quantity-pre-commitment-bertrand-competition-yield-cournot-outcomes). This is a two-stage game: capacities are chosen first, then a price game is played under those capacities. Besanko & Doraszelski (2004) use it as the basis for their capacity-constrained Bertrand-Edgeworth stage with efficient rationing (cited alongside Deneckere & Kovenock 1996) — [B&D 2004 PDF](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf). I verified the citation only from index pages, not the paper text.

**Besanko & Doraszelski (2004)**, "Capacity dynamics and endogenous asymmetries in firm size," *RAND Journal of Economics* 35(1), 23-49 — [PDF](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf); [RePEc](https://econpapers.repec.org/RePEc:rje:randje:v:35:y:2004:1:p:23-49). All points below come from the PDF:
- Duopoly. Capacity is lumpy, with M = 10 levels q_k = 5k. The industry state is (i, j).
- Investment is stochastic. Spending x_1 succeeds with probability αx_1/(1+αx_1), and the paper describes this as a time-to-build specification. The per-period cash flow is π_1(i,j) − x_1, so a dollar invested costs a dollar.
- Depreciation: with probability δ the firm is hit by a shock that removes one capacity block. The paper interprets these as machine breakdowns, fires and accidents. δ = 0 means investment is irreversible, and higher δ means investment is more "reversible." The paper notes δ could instead depend on the capacity level (number of machines).
- Values used: δ ∈ {0, 0.01, 0.1, 0.3}. α is calibrated by α = θ̄/((1−δ−θ̄)x̄) with x̄ = 20 and θ̄ = 0.5. β = 1/1.05.
- Product market: linear demand Q = a − bP with a = 40, b = 10, and marginal cost normalised to 0. Two variants:
  - Quantity: capacity-constrained Cournot.
  - Price: capacity-constrained Bertrand-Edgeworth with efficient rationing. Mixed-strategy pricing equilibria arise in some regions.
- Extension: differentiated products with soft capacity constraints, where a firm can produce any quantity at exploding cost.
- Results:
  - Quantity competition leads to symmetric firms of about Cournot size. Higher δ leads to more precautionary idle capacity.
  - Price competition gives a preemption race. Equal-sized firms over-invest, the laggard shrinks, and the industry ends up with one dominant firm and one small firm. The asymmetry grows with δ.
  - With differentiated products, asymmetry persists only if products are not too differentiated.

**Besanko, Doraszelski, Lu & Satterthwaite (2010)**, "Lumpy Capacity Investment and Disinvestment Dynamics," *Operations Research* 58(4-part-2), 1178-1193 — [PDF](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf); [CORE copy](https://core.ac.uk/download/132270309.pdf); [RePEc](https://ideas.repec.org/a/inm/oropre/v58y2010i4-part-2p1178-1193.html):
- This is the closest analogue to the planned simulation: differentiated-product price competition with soft capacity constraints.
- Demand comes from Bowley (1924) quadratic utility: q_1 = [a(1−γ) − b p_1 + bγ p_2]/(1−γ²), with a = 40, b = 10, and γ ∈ {0.1, 0.7, 0.99}. The denominator was garbled in the extracted text, so (1−γ²) is a reading of it.
- Cost function: C(q, q̄) = (1/(1+ζ))·(q/q̄)^ζ·q. This implies marginal cost (q/q̄)^ζ, which goes to 0 below capacity and explodes above it as ζ grows. They use ζ = 10.
- There is a common-carrier requirement: firms must serve all demand. This is what gives a pure-strategy price equilibrium.
- Capacity grid: 0, Δ, …, (M−1)Δ with M = 10 and Δ = 5.
- Each period a firm chooses to invest (+Δ, certain once paid), disinvest (−Δ), or do nothing.
  - Cost of adding capacity: φ_e + σ_e·η, with η a private Beta(3,3) shock rescaled to mean zero; φ_e = 72, σ_e = 36.
  - Scrap value from disinvesting: φ_w + σ_w·η, with φ_w = 24 (partially sunk) or −1000 (fully sunk), and σ_w = 12.
- Depreciation: with probability δ the firm loses Δ, with δ ∈ {0, 0.1, 0.2}. β = 0.9524.
- Results: low product differentiation, low sunkness and high depreciation favour preemption races. Low differentiation and low sunkness favour capacity coordination. There are multiple equilibria for some parameter values.

**Ryan (2012)**, "The Costs of Environmental Regulation in a Concentrated Industry," *Econometrica* 80(3), 1019-1061 — [Econometrica page](https://econometricsociety.org/publications/econometrica/2012/05/01/costs-environmental-regulation-concentrated-industry); [RePEc](https://ideas.repec.org/a/ecm/emetrp/v80y2012i3p1019-1061.html):
- The abstract says this is an Ericson-Pakes dynamic oligopoly estimated with the Bajari-Benkard-Levin two-step method. It recovers capacity adjustment costs and sunk entry costs.
- Main finding: the 1990 Clean Air Act Amendments raised sunk entry costs. This implies a $810M-$3.2B loss in product-market surplus.

Model details below come from the 2005 MIT working-paper version — [MIT WP 2005-010](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf). They may differ from the published version.
- State: each plant's capacity. Product market: homogeneous goods with quantity competition (Cournot-type, not price-setting). Demand is constant elasticity, with an estimated elasticity of about −2.95.
- Profit: Q_i(P − MC + shock_i) minus a utilisation penalty CAPCOST·(UTIL − ν)², which applies only above a threshold ν. The paper's explanation is that firms "have to cut into maintenance down time." The estimated threshold is reported as roughly 87% utilisation. Treat this as uncertain: the raw coefficient shown was 1.896, and its scaling is unclear to me. CAPCOST is very imprecisely estimated (0.829, SE 6.0).
- Investment cost: a fixed component plus linear and quadratic terms, estimated separately for expansion (ADJPOS + INVPOS·x + INVPOS2·x²) and contraction. The fixed cost produces (S,s)-type lumpy adjustment.
- Next-period capacity = current capacity + investment. The paper "abstracts away from depreciation," saying it is not significant in the data. Annual data cover 1981-1999, with β = 0.9.

**Collard-Wexler, Goettler, Gowrisankaran**
- I found no single joint paper by these three authors on capacity with a price stage, and did not verify one. The citation as written in the brief may be a conflation. See Gaps.

### Inferences
- The "soft capacity" input planned for the simulation (marginal cost rising steeply near the cap) matches the BDLS (2010) cost function. That makes the planned per-round Bertrand-Nash game with soft capacity directly comparable to the literature.
- Ryan's utilisation penalty, quadratic above a threshold, is an empirically motivated alternative.
- In both B&D papers, capacity is exactly the carried-over stock, with law of motion stock' = stock + successful investment − depreciation shocks.
- The literature's results are a warning for the simulation design. With price competition plus depreciation, the dynamics can produce preemption races and one dominant firm. Model behaviour will be sensitive to δ and to how sunk investment is.

### Gaps
- I did not read the published Ryan (2012) text. Its functional forms may differ from the 2005 working paper.
- I did not verify Doraszelski & Pakes (2007, Handbook of IO vol. 3) text.
- I did not find a Collard-Wexler/Goettler/Gowrisankaran joint capacity paper.
  - From memory and unverified: Collard-Wexler (2013, *Econometrica*, ready-mix concrete) models plant counts and demand fluctuations.
  - Also from memory and unverified: Goettler & Gordon (2011, *JPE*) model durable-good quality innovation, not capacity.
  - The brief's citation should be checked.

## 2. Empirical depreciation rates (structures, equipment), with per-quarter and per-month conversions

### Takeaway
BEA and BLS use geometric depreciation based on Hulten-Wykoff. The geometric rate equals the declining-balance rate R divided by service life, with R = 1.65 for equipment and 0.91 for nonresidential structures. Structures depreciate at roughly 2-4% per year, averaging about 3.7% in Hulten-Wykoff. Equipment depreciates much faster: autos are 21.65% per year in BLS data. I could not retrieve BEA's per-asset machinery rates.

### Cited Findings
- BEA bases most depreciation on geometric patterns, "supported by empirical studies of the prices of used equipment and structures in resale markets." The rate is the declining-balance rate divided by average service life. Declining-balance rates come from Hulten & Wykoff, and the methodology is documented in Fraumeni (1997, *Survey of Current Business* 77, July) — [BEA Fixed Assets methodology](https://www.bea.gov/sites/default/files/methodologies/Fixed-Assets-1925-97.pdf).
- Hulten-Wykoff R = 1.65 for equipment and 0.91 for nonresidential structures. Double-declining balance (R = 2) is an accounting convention, not an estimate — [BLS MLR 2022](https://www.bls.gov/opub/mlr/2022/article/alternative-capital-asset-depreciation-rates-for-us-capital-and-total-factor-productivity-measures.htm).
- Structures:
  - Hulten-Wykoff average is about 3.7% per year, with a range of 1.9-5.6%. Many building types are about 2-3%.
  - Statistics Canada rates are about 6-8%.
  - Bokhari & Geltner find net depreciation of 3.1% for nonresidential buildings and 3.9% for apartments. Gross depreciation including capital improvements is about 6.6% and 7.3% — [BLS MLR 2022](https://www.bls.gov/opub/mlr/2022/article/alternative-capital-asset-depreciation-rates-for-us-capital-and-total-factor-productivity-measures.htm).
- Equipment examples: autos are 21.65% per year (BLS) versus 29.90% for Canadian passenger cars. Statistics Canada equipment rates are generally higher than US ones — [BLS MLR 2022](https://www.bls.gov/opub/mlr/2022/article/alternative-capital-asset-depreciation-rates-for-us-capital-and-total-factor-productivity-measures.htm).
- For comparison, the modelling papers use the following, and these values are modelling choices, not estimates:
  - B&D 2004: δ ∈ {0, 0.01, 0.1, 0.3} per period, read as the probability of losing one block.
  - BDLS 2010: δ ∈ {0, 0.1, 0.2} per period.
  - Ryan's working paper sets depreciation to 0, on the grounds that it is insignificant in cement data — [B&D 2004](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf); [BDLS 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf); [Ryan WP](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf).

### Inferences
- Conversion rule (my arithmetic): δ_q = 1 − (1−δ_a)^(1/4) and δ_m = 1 − (1−δ_a)^(1/12).

| Annual δ | Per quarter | Per month | Note |
|---|---|---|---|
| 0.019 | 0.48% | 0.16% | Low end, structures (Hulten-Wykoff) |
| 0.037 | 0.94% | 0.31% | Average, structures (Hulten-Wykoff) |
| 0.056 | 1.43% | 0.48% | High end, structures |
| 0.10 | 2.60% | 0.87% | Illustrative machinery-type rate, not sourced here |
| 0.15 | 3.98% | 1.35% | Illustrative, not sourced here |
| 0.2165 | 5.92% | 2.01% | Autos (BLS) |
| 0.30 | 8.53% | 2.93% | B&D 2004's highest δ (a modelling value) |

- In the B&D papers, δ is a probability of losing a whole block. That is not the same as a deterministic fractional decay (1−δ)·K. Both give the same expected decay rate, but the stochastic version adds lumpiness and risk.

### Gaps
- I could not retrieve the BEA per-asset rate table: the fetch was blocked by robots.txt and curl failed. So I have no verified figures for metalworking or general industrial machinery, computers or trucks.
- From memory and unverified: machinery rates are commonly in the 10-20% range, and computers are around 30% or more. Verify these against https://apps.bea.gov/national/pdf/BEA_depreciation_rates.pdf before use.
- I did not check OECD or EU KLEMS rates.

## 3. Functional forms: capital to capacity, capacity to marginal cost, time-to-build, adjustment costs

### Takeaway
The literature maps capacity to costs through (a) a hard cap with Bertrand-Edgeworth rationing, (b) a smooth power penalty with marginal cost (q/q̄)^ζ, or (c) a quadratic penalty above a utilisation threshold (Ryan). Capital and capacity are treated as the same thing, capacity = K, in all three papers. Investment is lagged one period and is either stochastic (B&D 2004) or lumpy and certain (BDLS 2010). Adjustment costs are fixed plus convex, and they are asymmetric because of irreversibility (Ryan; Cooper-Haltiwanger).

### Cited Findings
- Capacity is the state itself. None of the three papers has a separate "capital → capacity" map with a coefficient; effectively capacity = K, measured in output units — [B&D 2004](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf); [BDLS 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf); [Ryan WP](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf).
- Soft capacity: C(q, q̄) = (1/(1+ζ))(q/q̄)^ζ q, so marginal cost is (q/q̄)^ζ, with ζ = 10 to approximate a hard constraint. Combined with a common-carrier requirement, it guarantees a pure-strategy price equilibrium — [BDLS 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf).
- Threshold penalty: CAPCOST·(util − ν)², applied above ν, which is reported as about 87% utilisation — [Ryan WP 2005](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf).
- Time-to-build: investment made in t raises capacity in t+1 (Ryan). In B&D 2004 the success probability αx/(1+αx) is described as a time-to-build specification — [Ryan WP](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf); [B&D 2004](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf).
- Adjustment costs and lumpiness:
  - Ryan: fixed + linear + quadratic costs, separate for expansion and contraction, which produce (S,s) behaviour.
  - BDLS: lumpy blocks with random setup cost and scrap value. Sunkness is set by the scrap value — [Ryan WP](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf); [BDLS 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf).
- Cooper & Haltiwanger (2006, *REStud* 73(3), 611-633): plant-level investment is best fit by a model that "mixes both convex and nonconvex adjustment costs with irreversibility," estimated by indirect inference on the nonlinear investment-profitability relationship — [NBER w7925](https://www.nber.org/papers/w7925); [RePEc](https://econpapers.repec.org/RePEc:oup:restud:v:73:y:2006:i:3:p:611-633). I only read the abstract, so the specific shares of inaction and spikes are not verified here.

### Inferences
- A literature-consistent form for the simulation: cap_t = K_t, or k·K_t if capital units are kept separate from output units. The scale k is a modelling choice.
- Two literature options for marginal cost:
  - c(q) = c0 + (q/K)^ζ, following BDLS. The additive c0 is my adaptation, since BDLS normalise base cost to 0.
  - c0 plus a quadratic penalty above a utilisation threshold, following Ryan.
- Reasonable law of motion: K' = (1−δ)K + I_{t−1} or + I_t, with a one-round lag.
- Investment cost: F·1[I≠0] + c1·I + c2·I², with a lower resale price for I < 0.

### Gaps
- I found no paper in this set that maps capital into marginal cost other than through utilisation, for example a vintage or efficiency effect.
- I did not verify the Cooper-Haltiwanger parameter estimates.

## 4. Does capital enter fixed cost (maintenance, user cost r+δ)?

### Takeaway
In these dynamic IO models, capital costs come in through the investment outlay, not through a per-period fixed charge. Depreciation is a physical loss of capacity and has no cash cost. The user-cost framing (r+δ)·p_K·K is the static equivalent, and I did not verify it in a source here.

### Cited Findings
- In B&D 2004 the per-period cash flow is π(i,j) − x. The paper has no separate fixed or maintenance cost of holding capacity — [B&D 2004](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf).
- In BDLS 2010, depreciation "carries no direct cost or benefit." Costs come only from adding capacity, and disinvesting earns a scrap value — [BDLS 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf).
- In Ryan, maintenance appears implicitly: running above about 87% utilisation means cutting into maintenance downtime, which raises marginal cost. There is also a scrap value on exit — [Ryan WP](https://dspace.mit.edu/bitstream/1721.1/45040/1/2005-010.pdf).

### Inferences
- If the simulation charges investment explicitly each round, also charging (r+δ)K as a fixed cost would double count. A per-period fixed cost proportional to K is a reasonable modelling choice only for genuinely capacity-linked overhead, such as maintenance or staffing. That is a design decision, not an empirical finding in these sources.

### Gaps
- I did not retrieve a source on the user-cost-of-capital formula (Hall-Jorgenson) or on empirical maintenance cost shares.

## 5. Is a separate physical-capital stock necessary if capacity is already an input?

### Takeaway
In the literature, the capacity input and the capital stock are the same object. What the dynamic models add is not a second variable but a law of motion for capacity: persistence, depreciation, lumpiness, investment lags and sunkness. Those features drive the main results (preemption races, asymmetry). If capacity is set fresh each round, all of that disappears.

### Cited Findings
- The asymmetric outcomes in B&D 2004 depend on depreciation and the mode of competition. Reversibility (higher δ) intensifies preemption under price competition — [B&D 2004](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf).
- In BDLS 2010, sunkness (scrap value) and depreciation determine whether there are preemption races or capacity coordination, and whether equilibria are multiple — [BDLS 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf).
- Ryan's welfare results come from sunk entry and capacity adjustment costs. He argues a static analysis gets the sign of the effect on incumbents wrong — [Econometrica abstract](https://econometricsociety.org/publications/econometrica/2012/05/01/costs-environmental-regulation-concentrated-industry).

### Inferences
- Recommendation (modelling choice): make capacity the stock rather than adding a separate capital stock, i.e. input (3) = k·K_t with K' = (1−δ)K + I.
  - A separate K is only worth having if one stock should feed more than one input, for example capacity and also marginal cost through vintage or efficiency effects, or fixed cost through maintenance.
- Calibrate δ per round from the conversion table to match the round length. For example, a quarterly round with equipment-heavy capital is roughly 2.5-6%.
- Add asymmetric investment costs (a lower resale price) to capture irreversibility.

### Gaps
- I found no empirical paper comparing models with a capacity state against models with a fresh capacity choice each period, in terms of fit. The argument here rests on the theoretical results above.
