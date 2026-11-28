# Partial-equilibrium oligopoly models for a repeated monthly agent-based simulation of N symmetric capital-goods firms

Scope: N identical copies of an EU pump/separator maker (~30% gross margin), homogeneous good, US exports under exogenous tariffs, 23% distributor commission, monthly steps, 24 months calibration data, LLM agents. Note on sourcing: web access was limited to abstracts and some full texts. Where a result is standard textbook material (Tirole 1988; Vives 1999) or is my own algebra, it is labelled as such under Inferences rather than presented as a cited finding.

## 1. Candidate models: assumptions, equilibrium margins, fit for capital goods

### Takeaway
Cournot is defensible, and the best-grounded justification is Kreps-Scheinkman: capacity/production is committed first, then price competition gives Cournot outcomes. Supply function equilibrium (Klemperer-Meyer) contains Cournot and Bertrand as special cases. Its equilibrium is Cournot-like when marginal cost is steep, there are few firms, and demand uncertainty is high. That describes a capacity-constrained machinery maker. Pure homogeneous Bertrand (zero margin) and conjectural variations (no game-theoretic foundation) are poor primary choices. A conjectural-variation / conduct parameter is still useful as a calibration diagnostic.

### Cited Findings
- **Kreps & Scheinkman (1983), Bell J. Econ. 14(2):326-337.** Bertrand's competitive result needs two assumptions: price competition, and production after demand is realized. In a two-stage game where firms first produce/commit quantities simultaneously and then compete on price once outputs are public, the unique equilibrium outcome is Cournot under mild demand assumptions. "Oligopoly solutions depend on both the strategic variables and the game form." — [IDEAS/RePEc abstract](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html); [Stanford GSB record](https://www.gsb.stanford.edu/faculty-research/publications/quantity-pre-commitment-bertrand-competition-yield-cournot-outcomes)
- **Davidson & Deneckere (1986), RAND J. Econ. 17(3):404-415.** Robustness caveat to K-S. With capacity choice followed by Bertrand-like price competition, the Cournot outcome is "unlikely". Equilibrium tends to be more competitive than Cournot and to have unequal firm sizes. Mixed strategies in the price stage produce price dispersion. (K-S depends on efficient rationing. Davidson-Deneckere look at other rationing rules. The rationing detail comes from my knowledge, because only the abstract was accessible.) — [IDEAS/RePEc abstract](https://ideas.repec.org/a/rje/randje/v17y1986iautumnp404-415.html)
- **Klemperer & Meyer (1989), Econometrica 57(6):1243-1277.** Firms choose supply functions (price-quantity schedules) under demand uncertainty. Without uncertainty there are very many equilibria. Uncertainty "dramatically reduces the set of equilibria". For a symmetric homogeneous-good oligopoly, an equilibrium exists, and the paper gives sufficient conditions for uniqueness. Steeper equilibrium supply functions mean more Cournot-like competition; flatter ones mean more Bertrand-like. Supply functions are steeper when marginal cost is steep relative to demand, when there are fewer firms, when products are more differentiated, and when demand uncertainty is greater at high prices. The paper notes that commitment to a supply function can come from firm size and structure, culture, and incentive systems. — [Nuffield abstract](https://www.nuffield.ox.ac.uk/economics/Papers/Abstracts/MeyerSupplyFunction.html); [Econometrica page](https://www.econometricsociety.org/publications/econometrica/1989/11/01/supply-function-equilibria-oligopoly-under-uncertainty)
- **Cournot equilibrium with linear demand** P = a − bQ and constant MC c: q_i* = (a − c)/((n+1)b) for symmetric firms (asymmetric form: q_i = (a + nc̄ − (n+1)c_i)/((n+1)b)). Total output Q = (n/(n+1))(a − c)/b. — [Cánovas, Puu & Ruiz Marín, "The Cournot-Theocharis Problem Reconsidered"](https://core.ac.uk/download/60417149.pdf)
- **Conduct parameter / Weyl-Fabinger framework.** The symmetric imperfect-competition equilibrium can be written (1/(η p))(p − (t + mc)/(1 − v)) = θ. Here η = 1/ε, t is a unit tax, v is an ad valorem tax, and θ is a conduct index (θ = 0 for perfect competition, 1 for monopoly, 1/n for symmetric Cournot), with θ ≤ ε. — [Adachi & Fabinger, arXiv 1702.04967](https://ar5iv.labs.arxiv.org/html/1702.04967), building on [Weyl & Fabinger 2013, JPE 121(3)](https://econpapers.repec.org/RePEc:ucp:jpolec:doi:10.1086/670401)
- **Empirical conduct estimation.** The "new empirical IO" approach that estimates θ from data is surveyed in Bresnahan (1989), "Empirical studies of industries with market power", Handbook of IO vol. 2, ch. 17. — [RePEc](https://econpapers.repec.org/RePEc:eee:indchp:2-17). Genesove & Mullin's sugar-industry validation of conduct-parameter estimation is also relevant: [PDF](https://edisciplinas.usp.br/pluginfile.php/334208/mod_resource/content/1/Genesove_and_Mullin.pdf)

### Inferences
- **Comparison table** (textbook results: Tirole 1988 ch. 5; Vives 1999 chs. 3-5 and 7; MWG ch. 12. Lerner L = (P − MC)/P, market share s_i, industry elasticity ε):

| Model | Strategic variable / timing | Symmetric equilibrium margin | Fit for pumps/separators |
|---|---|---|---|
| Cournot | Quantity, simultaneous | L = s_i/ε = 1/(nε) | Good if output/capacity is committed before price. Gives positive margins that fall in n. Easy to calibrate. |
| Bertrand (homogeneous, constant MC) | Price | L = 0 for n ≥ 2 | Poor. Contradicts the 30% margin. |
| Bertrand-Edgeworth | Price with capacity limits k_i | Pure-strategy equilibrium P = MC only if capacity is large. Otherwise mixed strategies with price dispersion, and expected margins > 0. | Realistic for plants with fixed hours, but mixed equilibria are awkward for LLM agents and for calibration. |
| Kreps-Scheinkman | Capacity, then price | Cournot margins (efficient rationing, concave demand) | Best structural story for capital goods: capacity is slow, prices are quoted. |
| Supply function equilibrium (K-M) | Price-quantity schedule | Between Bertrand and Cournot. Depends on MC slope, n, and uncertainty. | Conceptually closest to quoting against an order book. Many equilibria without noise. Heavy to implement. |
| Conjectural variations / conduct θ | Quantity with assumed rival response | L = θ/ε, with θ ∈ [0,1] | No dynamic foundation, so not a behavioural model. Useful as a calibration summary ("what θ do the 24 months imply?"). |

- **Calibration check (my algebra).** With the distributor taking 23% of the end price, net realised price = 0.77·P. The Cournot FOC with an ad valorem wedge v = 0.23 gives (0.77P − c)/(0.77P) = 1/(nε). The commission does not change the Lerner index on the net price. If the 30% gross margin is read as the Lerner index (an upper bound, because gross margin includes some fixed or overhead costs in COGS), then nε ≈ 3.3. For N = 4 that needs ε ≈ 0.83; for N = 6, ε ≈ 0.55. Industry demand for industrial pumps is plausibly inelastic, so Cournot with N in 3-6 can match the margin without an implausible elasticity. Constraint: nε > 1 is needed for a finite Cournot price under constant-elasticity demand.
- **Implementability ranking for a monthly LLM simulation:** (1) Cournot / K-S with capacity, (2) Cournot plus a conduct parameter for diagnosis, (3) Bertrand-Edgeworth with backlog as rationing, (4) SFE, which is too complex for a hackathon.

### Gaps
- I could not access the K-S or Davidson-Deneckere full texts to quote their rationing-rule conditions. Those statements rely on standard knowledge.
- I found no published structural estimate of demand elasticity or conduct for the industrial pump or separator industry.

## 2. Price, quantity, or both? Evidence for industrial machinery, capital goods and B2B

### Takeaway
In made-to-order capital goods, the short-run adjustment margin is mostly backlog and delivery time, not price. Prices respond only modestly to backlogs, with 1.5-3.5 month lags. This supports a hybrid: firms commit capacity/production (quantity, Cournot-like) and quote a price. When demand exceeds capacity, the excess goes into the backlog or lead time rather than into an immediate price change.

### Cited Findings
- Zarnowitz (1973, NBER, *Orders, Production, and Investment*, ch. 7 "Unfilled Orders, Delivery Periods, and Price Changes"):
  - In industries with high backlog/shipment ratios and long delivery lags (nonelectrical machinery, nonautomotive transport equipment, metalworking), more of the adjustment comes through backlog and delivery-period changes than through price. Paper, which has small backlogs, relies more on price.
  - Price changes respond positively but modestly to backlog changes, and most of the response occurs within a few months. Price reactions are weakest in high-backlog machinery.
  - 1953-64 replications for nonelectrical machinery, electrical machinery and fabricated metals find lags of roughly 1.5-3.5 months.
  - Firms may avoid price hikes because they are hard to reverse and because price competition is risky among oligopolists.
  - Backlogs are not evidence of non-competitive conduct: concentration is similar in make-to-order and make-to-stock industries.
  - List-price-based BLS indexes likely understate actual price flexibility.
  - — [NBER chapter c3554](https://www.nber.org/chapters/c3554.pdf)
- Nalewaik & Pinto (2012, FEDS 2012-30). Capital-goods shipments respond more strongly to new orders when orders are low relative to shipments (after recessionary plunges). Their production-smoothing model has a target delivery lag, with unfilled orders as a buffer. The unfilled-orders/shipments ratio rises above trend in recessions. Speeding production raises costs (overtime, wear). The model treats price as given to the firm. — [Federal Reserve FEDS 2012-30](https://www.federalreserve.gov/pubs/feds/2012/201230/index.html)

### Inferences
- **Recommended decision variables.** Each month, each firm chooses (a) a production/shipment quantity q_it within capacity K_i (Cournot stage), and optionally (b) a list-price adjustment, bounded at, say, ±2-3% per month and treated as sticky.
  - For a defensible and simple core: firms choose q. Price clears from the inverse demand on total shipments, P_t = P(Q_t; shocks). Orders not served go into a backlog B_t that carries forward.
  - If you want agents to "feel" like they set prices, use the K-S interpretation: quantities are the capacity/production commitment, and the price is the market-clearing Cournot price that rational price-setters would reach given those quantities.
- **Project/tender business (separators for plants).** These deals are closer to first-price procurement auctions: bid price per project, and the lowest compliant bid wins. That is Bertrand-like per project, but bounded by capacity and backlog, since a firm with a full order book bids high. That is Bertrand-Edgeworth logic. If tenders matter, one option is a small tender sub-market with a bid-price decision, where win probability is a logit in relative bid and the backlog raises the bidder's opportunity cost. I found no specific empirical IO study of pump or separator tenders; this is inference.

### Gaps
- No direct empirical study of pump or separator markets, or of capital-goods procurement-auction pricing, was retrieved. The Zarnowitz evidence is from 1948-64 US data.

## 3. From static to repeated monthly play: collusion, dynamic oligopoly, adjustment dynamics

### Takeaway
Repeating Cournot monthly with forward-looking agents opens the door to tacit collusion. LLM agents are documented to collude in repeated Cournot games without communication, so the simulation must decide whether collusion is a result to study or an artefact to suppress. Naive simultaneous best-response dynamics diverge for N ≥ 4 under linear demand (neutral cycles at N = 3). Partial adjustment with speed α < 4/(n+1), or rising marginal cost, restores convergence. Full Markov-perfect models (Maskin-Tirole, Ericson-Pakes) are the theoretical reference but are not needed computationally.

### Cited Findings
- **Theocharis / Palander instability.** With linear inverse demand and constant MC, naive best reply q_i(t+1) = ½((a − c_i)/b − Q_{−i}(t)) has characteristic equation (λ − ½)^{n−1}(λ + (n−1)/2) = 0.
  - Duopoly: eigenvalues ±½, so the equilibrium is stable.
  - Triopoly: eigenvalue −1, so it is neutrally stable, with perpetual oscillation.
  - n > 3: |λ| = (n−1)/2 > 1, so it is unstable.
  - Palander (1939) had the criterion |(n−1)f′| < 1 about 20 years earlier.
  - With non-negativity constraints, 3+ firms show oscillations or dropouts.
  - The authors note that rising MC with capacity limits (Puu 2006) changes the picture, and argue that destabilisation "does not have any great importance" for the Cournot-to-competition limit.
  - — [Cánovas, Puu & Ruiz Marín](https://core.ac.uk/download/60417149.pdf) (cites Theocharis 1959, *RES*)
- **Green & Porter (1984), Econometrica 52(1):87-100.** Non-cooperative collusion under imperfect price information: firms cannot observe rivals' output, only a noisy market price. They sustain collusion with trigger strategies, and the equilibrium has periodic price wars triggered by low prices, i.e. by bad demand shocks, not cheating. — [Econometric Society](https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information); [RePEc](https://econpapers.repec.org/RePEc:ecm:emetrp:v:52:y:1984:i:1:p:87-100) (mechanism as described in the standard literature; abstract page not fully fetched)
- **Rotemberg & Saloner (1986), AER 76(3):390-407.** Tacit collusion is disciplined by the threat of retaliation. In booms the temptation to undercut is larger, so firms lower prices and margins in booms to keep collusion incentive-compatible: countercyclical margins. Their evidence includes 1880s railroads, 1950s US autos, and cement. — [NBER w1412](https://www.nber.org/papers/w1412)
- **Ericson & Pakes (1995), RES 62(1):53-82.** Markov-perfect industry dynamics with entry, exit, and firm-specific investment uncertainty. Incumbents and entrants aggregate into a rational-expectations Markov-perfect industry equilibrium, and the process is ergodic. Numerical examples are given. — [IDEAS](https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html)
- **LLM evidence.**
  - Lin, Ojha, Cai & Chen (Caltech, arXiv 2410.00031): two LLM agents in a 50-round repeated two-product Cournot game with linear demand, no communication channel, seeing the last 15 rounds. GPT-4.1, Claude-3.7-Sonnet, DeepSeek-V3 and Gemini-1.5 Pro often divided markets, with each firm dominating one product. In one GPT-4.1 run, HHI = 1.0 and the consumer-surplus ratio was ≈ 0.726 of the Cournot-Nash level. The result is robust to temperature and to small cost asymmetries. — [arXiv 2410.00031](https://arxiv.org/html/2410.00031v2)
  - Deshpande & Jacobson (Jan 2026, arXiv 2601.17263): LLM agents in Cournot markets do not converge to Nash and sustain tacit collusion, with prices up to 200% above Nash. Forcing best-response play on a few dominant agents disrupts collusion. — [arXiv 2601.17263](https://arxiv.org/abs/2601.17263v1)

### Inferences
- **Folk theorem (textbook: Tirole ch. 6; Friedman 1971).** With grim-trigger strategies, collusion at joint-monopoly output is sustainable in n-firm Cournot if δ ≥ (π^D − π^M)/(π^D − π^C). For linear demand the threshold rises with n. With monthly periods, δ is close to 1 (for example, 0.99 at a ~12% annual discount rate), so almost any collusive outcome is an equilibrium. Monthly play therefore makes the "theory says Cournot" claim fragile. Cournot-Nash is the stage-game benchmark, not the unique repeated-game prediction.
- **Partial-adjustment fix (my algebra).** Use q_i(t+1) = q_i(t) + α[BR_i(Q_{−i}(t)) − q_i(t)]. The eigenvalues become 1 − α/2 and 1 − α(n+1)/2, so the dynamics are stable iff α < 4/(n+1). That is α < 0.8 for n = 4, and α < 0.57 for n = 6. Rising MC (capacity costs) also dampens the cycle. Partial adjustment also matches the Zarnowitz evidence of 1.5-3.5 month lags.
- **Simulation design options:**
  - (a) Anchor the LLM agents with a computed best-response / Cournot benchmark and a capacity-adjustment cost, and report deviations as "collusion index" Φ = (π − π^C)/(π^M − π^C).
  - (b) Use Green-Porter-style imperfect monitoring: agents see only aggregate price and own sales, not rivals' q, plus a demand shock. This is realistic and makes collusion harder to sustain.
  - (c) Rotemberg-Saloner: if demand shocks are observed and persistent, expect countercyclical margins under collusion. That is a testable output.
- **Maskin-Tirole (1988) Markov perfect alternating-move models** (quantity: capacity-preemption; price: kinked demand / Edgeworth cycles) justify state-dependent strategies conditioned on the payoff-relevant state (capacity, backlog). In the sim, give agents only the state (K, B, recent P) rather than full history. Not fetched; textbook knowledge.
- **Ericson-Pakes** is the right reference if entry/exit or capacity investment becomes a choice. For a fixed-N 24-month sim it is overkill.

### Gaps
- The Maskin-Tirole 1988 papers were not fetched. The Green-Porter abstract was found but not read in full.
- I found no paper on LLM agents in capacity-constrained Cournot with backlogs.

## 4. Short run vs long run: what is fixed within a month

### Takeaway
Within a month, capacity (plant, machines, headcount) and the backlog inherited from earlier orders are state variables. Production rate, overtime/hours, shipments and quoted prices can be chosen. Capacity changes with a lag of several months. This is the K-S two-stage structure, with capacity as the slow variable and quantity/price as fast variables.

### Cited Findings
- Capital-goods producers smooth production against a target delivery lag, using unfilled orders as a buffer. Speeding output raises costs through overtime and equipment wear. — [Nalewaik & Pinto 2012](https://www.federalreserve.gov/pubs/feds/2012/201230/index.html)
- In high-backlog machinery, delivery periods lengthen in booms and shorten in slumps (reversibly), while price changes are modest and lagged. — [Zarnowitz 1973](https://www.nber.org/chapters/c3554.pdf)
- K-S timing: quantity (capacity) committed first and observed, then price competition. — [Kreps & Scheinkman 1983](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html)

### Inferences
- **Suggested monthly state and decision structure:**
  - State s_it = (K_it capacity in units/month, B_it backlog, last price P_{t−1}, cost c_it including tariff).
  - Fast decision: output q_it ≤ K_it(1 + overtime share), with cost C(q) = c·q + (γ/2)·max(0, q − K)². This gives rising MC near capacity, which helps both stability and the Bertrand-Edgeworth-like flavour.
  - Slow decision: capacity change ΔK_i, which takes effect after L months (e.g. L = 3-6), with an adjustment cost.
  - Demand: new orders D_t = D(P_t, z_t), where z is a demand shock. Shipments are min(q, B + D). The backlog evolves as B_{t+1} = B_t + D_t − shipments.
  - Optional price-stickiness rule: |ΔP| ≤ κ per month, or price responding to the backlog ratio, P_{t+1} = P_t(1 + φ(B_t/S_t − target)). This is an empirically motivated reduced form (Zarnowitz).

### Gaps
- No firm-level data on pump or separator lead times or capacity-adjustment lags were retrieved. These must come from the project's own 24-month dataset.

## 5. Tariffs as cost shocks: pass-through in Cournot

### Takeaway
For a tariff that is common to all N symmetric firms, Cournot pass-through is dP/dc = n/(n + 1 + E), where E = QP″/P′ is demand curvature. With linear demand that gives n/(n+1) < 1, and with constant-elasticity demand it gives nε/(nε − 1) > 1. The demand-curvature choice therefore determines whether tariffs are partly absorbed or amplified, and it should be an explicit, documented modelling choice.

### Cited Findings
- **Cournot comparative statics with n firms and constant MC:** dQ/dα_i = 1/[(n+1)P′(Q) + QP″(Q)] for a firm-specific shock, and dQ/dᾱ = n/[(n+1)P′ + QP″] for a common shock. A firm-specific shock is passed through at 1/n of the common-shock rate. With linear demand, common-shock pass-through approaches 1 as n grows. Monopoly: dP/dc = P′/(2P′ + QP″). — [Muehlegger & Sweeney 2018 (NBER conf. paper), adapting Weyl & Fabinger](https://conference.nber.org/conf_papers/f102562/f102562.pdf)
- **Weyl & Fabinger.** Monopoly pass-through is ρ = 1/(1 − μ′) with μ = p/ε(p). ρ < 1 for log-concave demand (cost-absorbing) and ρ > 1 for log-convex demand (cost-amplifying). Constant-elasticity demand is cost-amplifying; linear is absorbing. — [Weyl & Fabinger working paper (TSE seminar version)](https://www.tse-fr.eu/images/stories/SEMINAIRES_TSE_2008_09/ECO_THEO/weyl.pdf); published as [JPE 2013](https://econpapers.repec.org/RePEc:ucp:jpolec:doi:10.1086/670401)
- **Welfare incidence:** dCS/dτ = −ρQ, and dPS/dτ = −Q[1 − (1 − θ)ρ] (symmetric case). — [Muehlegger & Sweeney, citing Weyl & Fabinger](https://conference.nber.org/conf_papers/f102562/f102562.pdf)

### Inferences
- **Derivation (mine, from the dQ/dᾱ formula above).** dP/dc = P′·dQ/dc = n/(n + 1 + QP″/P′).
  - Linear demand (P″ = 0): ρ = n/(n+1). For N = 4 that is 0.80; for N = 6, 0.86.
  - Constant elasticity, P = A·Q^{−1/ε} (QP″/P′ = −(1 + 1/ε)): ρ = nε/(nε − 1). With nε ≈ 3.3 implied by a 30% margin, ρ ≈ 1.43. A tariff-induced cost increase raises price by more than the cost increase, and price rises proportionally (constant markup ratio).
- **Applying the tariff in the sim.**
  - An ad valorem US tariff τ on customs value (≈ the export price to the distributor/importer) acts like an ad valorem wedge. The FOC becomes (1 − v)P(1 − 1/(nε)) = c, where the effective wedge combines τ and the 23% commission depending on where the tariff is levied.
  - A specific (per-unit) tariff enters c directly.
  - Under constant elasticity, an ad valorem wedge leaves the Lerner index unchanged and raises P by factor 1/(1 − v). Under linear demand, the margin compresses.
- **Asymmetric tariffs.** If some rivals (US-domestic or non-tariffed producers) are not hit, the shock is firm-specific. Price pass-through is then much lower (≈ 1/n of the common rate for one firm's own shock in the linear case), and the tariffed firm loses share. Since all N firms are identical EU exporters, the common-shock formula applies. Adding an exogenous non-tariffed fringe would make results more realistic.
- **Recommendation.** Use linear or log-linear demand calibrated to the 24 months. Report pass-through as a model output and sanity-check it against the n/(n+1) and nε/(nε−1) benchmarks.

### Gaps
- Weyl & Fabinger's general oligopoly formula (with conduct θ and the elasticity of the ratio of marginal consumer surplus) was not extracted verbatim. The Cournot expressions above are my derivation from the cited comparative-statics formula.
- No empirical tariff pass-through estimates specific to industrial pumps or machinery were retrieved.
