# Nonlinear and dynamic mechanisms for a monthly 3-firm strategy sim (EU industrial equipment exporter, US tariffs)

Scope note: learning curves, crowding, state-dependent event hazards, story assets and rival action-reaction chains are already planned and are not covered here except where they interact. "Background" marks claims from the standard literature that I did not re-verify in this session. Treat them as leads, not citations.

## 1. Real options, sunk costs and wait-and-see (Dixit 1989; Dixit & Pindyck; Bloom 2009), applied to US export presence and tariff uncertainty

### Takeaway
This is the best-grounded and most case-relevant mechanism. Sunk entry costs plus uncertainty create an inaction band and hysteresis: once out of the US market, a firm stays out even after tariffs fall, and once in, it stays in even when current profits are negative. Bloom (2009) and Das-Roberts-Tybout (2007) give usable parameters.

### Cited Findings
- Bloom (2009), preferred "All" specification: the capital resale loss is about 34% of the purchase price. The capital fixed cost is about 1.5% of annual sales (not significant). The labour hiring/firing cost is about 1.8% of annual wages. The labour fixed cost is about 2.1% of annual revenue. Quadratic (convex) costs are estimated at zero for both capital and labour. — [Bloom 2009, Econometrica](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)
- Bloom (2009) uncertainty process: the high-uncertainty state has twice the baseline volatility (sigma_H = 2 x sigma_L). The shock roughly doubles uncertainty on impact, its half-life is about 2 months, and such shocks arrive about every 3 years. — [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)
- Non-convex adjustment costs create a central region of inaction: firms invest or hire only when conditions are good enough, and disinvest or fire only when they are bad enough. Higher uncertainty widens the band. At the margin, the effect is equivalent to roughly a 25% wage rise or a 7-percentage-point rise in interest rates. — [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)
- Bloom's dynamics: simulated output drops 1-2% after about 3 months, is back at trend by about 6 months, then overshoots. Labour falls for about 6 months, overshoots from about month 8 and normalises by about 3 years. In the VAR on actual data, industrial production falls about 1% within 4 months and rebounds from about month 7. — [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)
- Das, Roberts & Tybout (2007), Colombian plants, sunk export entry costs in 1986 pesos: leather small producers 64m (about $430k), basic chemicals large producers 51m (about $344k), knitted fabrics 59-61m (about $402-412k). Estimated per-period fixed costs of exporting are close to zero. — [Das, Roberts & Tybout 2007](https://sites.psu.edu/tyboutpublicfiles/files/2023/07/MS3734_November_06.pdf)
- Persistence in the same study: once a plant exports, its probability of continuing is above 0.8 in knitting, above 0.9 in leather and 0.6-0.9 in basic chemicals. Its probability of entering is generally below 0.2, and the stay/enter gap is as large as 0.7. Firms keep exporting at negative current profit to avoid paying re-entry costs, and option value is the largest component of export value for knitting mills. — [Das, Roberts & Tybout 2007](https://sites.psu.edu/tyboutpublicfiles/files/2023/07/MS3734_November_06.pdf)
- After a permanent 20% devaluation, the number of exporters in that study rises 37% over 10 years, but only 18% if producers do not perceive the regime change. Expectations about how persistent a policy is change the response. Entry subsidies also raise exit, because they make re-entry cheaper. — [Das, Roberts & Tybout 2007](https://sites.psu.edu/tyboutpublicfiles/files/2023/07/MS3734_November_06.pdf)
- Handley & Limão: with sunk entry costs, trade-policy uncertainty creates an option value of waiting, and export entry and investment are lower when policy is uncertain. Trade agreements are valuable even when applied tariffs are already low or zero, because they cut future policy risk. In their data, removing uncertainty explains a large share of Portuguese exporter entry after EC accession (no magnitudes in the abstract). — [Handley & Limão, NBER w17790](https://www.nber.org/papers/w17790)

### Inferences
- Plug-in. Add a binary or graded state `US_presence` in {absent, agent-only, own-sales/service subsidiary} for each firm. Moving up costs a sunk entry cost E (DRT scale is about 1-3% of a mid-size plant's annual revenue per market; calibrate as a multiple of monthly US gross margin). Moving down recovers nothing, or at most 1 - 0.34 of tangible assets (Bloom resale loss).
- Hurdle. The DM adjudicates entry only when the expected margin exceeds the Marshallian hurdle times a multiplier m(sigma_tariff) > 1, and exit only when it falls below a negative threshold. The band width scales with tariff-regime volatility. A two-state Markov "tariff uncertainty" regime (sigma_H = 2 x sigma_L, about 2-month half-life, about one shock per 36 months) is directly from Bloom and is auditable.
- Nonlinear behaviour: hysteresis (a tariff spike followed by a reversal leaves a permanent market share loss), inaction bands (no response to small tariff moves) and bunching (several firms enter or exit together once uncertainty resolves). This also gives the DM natural "moments of decision" rather than continuous drift.
- Instability risk is low. The behaviour is bounded and piecewise. The main risk is ungrounded calibration of E for this industry, so treat E as a scenario parameter.

### Gaps
- No direct estimates of sunk US-entry costs for EU capital-equipment makers (DRT is Colombian consumer and chemical goods in the 1980s). No magnitudes from Handley-Limão beyond the abstract.

## 2. Lumpy, partially irreversible capacity adjustment (Cooper & Haltiwanger 2006)

### Takeaway
Plant investment is lumpy. About 8% of plant-years show near-zero investment, 18% show spikes above 20% of capital, and negative spikes are rare (1.4%). The best-fitting adjustment-cost model mixes convex and non-convex costs. Bloom's estimates point to resale loss and fixed costs rather than quadratic costs.

### Cited Findings
- The best-fitting model "mixes both convex and non-convex adjustment costs". It is estimated by indirect inference on the nonlinear investment-profitability relationship (Review of Economic Studies 73(3), 2006). — [Cooper & Haltiwanger abstract, UMD](https://www.econ.umd.edu/publication/nature-capital-adjustment-costs)
- Moments from the US Longitudinal Research Database (from Cooper-Haltiwanger, as tabulated by Khan & Thomas): inaction (|i/k| < 0.01) 0.081, positive spikes (i/k > 0.20) 0.180, negative spikes (i/k < -0.20) 0.014. — [Khan & Thomas 2005 working paper](https://webarchive.ucr.edu/economics.ucr.edu/wp-content/uploads/2019/11/06132005.pdf)
- Khan & Thomas calibrate a fixed cost draw with an upper bound of about 0.011 (fraction of output/labour time) to match these moments. — [Khan & Thomas 2005](https://webarchive.ucr.edu/economics.ucr.edu/wp-content/uploads/2019/11/06132005.pdf)
- Bloom's estimate is a 34% resale loss with zero quadratic cost (see section 1). — [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)

### Inferences
- Plug-in. Capacity investment is a menu: (a) a small debottleneck (+3-5%, low fixed cost, short lag) or (b) a new line or cell (+20-30%, fixed cost of about 1-2% of annual sales plus quadratic overrun, 9-18 month lag). Disinvestment recovers 66% of book value at most. Without a recapitalisation event, refuse negative-spike moves more than about once a decade.
- Nonlinear behaviour: lumpy capacity creates temporary over- or under-capacity, which feeds the convex utilisation cost (section 3) and Bertrand pricing pressure. This produces natural investment cycles and occasional capacity races between rivals.
- Audit check. Over long runs, the share of firm-months with "large" capacity decisions should roughly match the ~18%-per-year spike frequency.
- Instability risk is low to medium. Simultaneous lumpy additions by all three firms can produce a glut and a price war. That is realistic, but should be monitored.

### Gaps
- I could not retrieve Cooper-Haltiwanger's actual parameter values (gamma, F, p_s) in this session. Use Bloom's numbers or retrieve the RES paper.

## 3. Capacity-utilisation nonlinearity (convex supply)

### Takeaway
Strong recent evidence shows supply curves are flat at low utilisation and steep near capacity. Utilisation is close to a sufficient statistic for the slope. This gives a cheap, well-grounded nonlinearity for the price game.

### Cited Findings
- Supply curves are "essentially flat at low levels of capacity utilization but increasing at higher levels". In a putty-clay model, utilisation is a sufficient statistic for the slope. After demand shocks, industries with low initial utilisation expand output about twice as much as industries near capacity. The paper is Boehm & Pandalai-Nayar, AER 112(12), 2022. — [NBER w26829](https://www.nber.org/papers/w26829)

### Inferences
- Plug-in. Marginal cost multiplier MC(u) = MC0 x [1 + a x max(0, u - u*)^b / (1 - u + eps)], with u* about 0.8, a and b fitted so that MC rises about 10-30% as u goes to 0.95. Those levels are a design calibration, not estimated. Add a delivery-lead-time and reliability penalty on appeal when u > u*, since lead times are a major competitive factor for B2B equipment (background).
- Nonlinear behaviour: under CES/Bertrand with sigma about 3.3, a capacity-constrained firm cannot profitably undercut, which softens price competition. This is the classic Kreps-Scheinkman logic (background). Demand surges then create price spikes and order backlogs. Combined with build lags, it yields cobweb-style capacity cycles.
- Instability risk is medium. The 1/(1-u) term must be capped (hard capacity plus a backlog queue) to avoid numerical blow-up.

### Gaps
- Elasticity values by utilisation level are not in the abstract. I found no industry-specific estimates for pumps or separators.

## 4. Financing constraints, external-finance wedge and distress spirals (FHP 1988; Kaplan-Zingales 1997; Hennessy-Whited 2007; BGG)

### Takeaway
Model financing frictions as explicit costs of external funds and of distress, not as a fixed cash-flow-sensitivity coefficient. The cash-flow sensitivity evidence is contested, while the structural cost estimates are usable.

### Cited Findings
- FHP (1988), investment-cash flow coefficient for low-dividend (Class 1, 49 firms) firms: 0.461 for 1970-84, 0.540 for 1970-79 and 0.670 for 1970-75. High-payout firms are about 0.23. — [Kaplan & Zingales 1997 (reporting FHP)](https://web.stanford.edu/~piazzesi/Reading/Kaplan%20&%20Zingales%201997.pdf)
- Kaplan-Zingales critique: within FHP's own sample, never-constrained firms have the highest sensitivity (0.702) against 0.340 for likely-constrained firms. Sensitivity is therefore not monotone in financing constraints. — [Kaplan & Zingales 1997](https://web.stanford.edu/~piazzesi/Reading/Kaplan%20&%20Zingales%201997.pdf)
- Hennessy & Whited (2007), structural estimation: marginal equity flotation cost is 5.0% for large firms and 10.7% for small firms. Bankruptcy costs are 8.4% of capital for large firms and 15.1% for small firms. — [Hennessy & Whited 2007, J. Finance](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html)

### Inferences
- Plug-in. Use a pecking order on the cash ledger: internal cash is free. Debt costs r + spread(leverage, interest cover), with the spread convex in leverage (the BGG external finance premium, background). Equity or emergency funding costs 5-11% flotation. A distress state triggers when cash < k months of fixed cost or interest cover < 1.5. It imposes a deadweight cost of 8-15% of capital when entered.
- Distress spiral (background: Titman 1984 and customer concerns about supplier viability). Durable-equipment buyers value long service life, so in distress, appeal and installed-base churn worsen, revenue falls and distress deepens. This is a genuine tipping mechanism, and it is strongest in exactly this industry.
- Nonlinear behaviour: thresholds, asymmetric downside and procyclical investment (good times leave cash free for R&D and capacity, bad times force cuts). Divergence follows: a firm that falls behind can be locked out.
- Instability risk is medium to high. The spiral can kill a firm quickly, so give the DM recovery levers (rescue partner, asset sale at the 34% haircut, government export credit) and cap the churn uplift.

### Gaps
- No verified BGG elasticity of the premium to leverage in this session (background: about 0.05 in BGG 1999 calibration). No direct estimate of the customer-defection elasticity to supplier distress for industrial equipment.

## 5. Organisational inertia, disruption from change and momentum (Hannan & Freeman 1984; Barnett, Amburgey & Kelly; Leonard-Barton 1992)

### Takeaway
Empirically, each change raises the immediate failure hazard, and the effect decays over time. Change also begets change of the same type (momentum). Both make a clean "disruption stock" mechanic.

### Cited Findings
- Barnett, Amburgey & Kelly ("Resetting the Clock"; published as Amburgey, Kelly & Barnett, ASQ 1993): each change immediately raises the failure hazard and the likelihood of further changes of the same type. Both effects decay with time and depend on life-cycle stage. The sample is 1,011 Finnish newspapers over 193 years. — [Stanford GSB WP 1238](https://www.gsb.stanford.edu/index%2ephp/faculty-research/working-papers/resetting-clock-dynamics-organizational-change-failure)

### Inferences
- Plug-in. Use a disruption stock D_t = 0.9 x D_{t-1} + sum(distance of move from core), where distance runs from 0 (an incremental move in a core product or market) to 1 (a new technology, new market or acquisition). The monthly decay of about 10% is a design choice, not an estimate. D raises execution-failure odds and event hazards (it fits the already-planned hazard model) and temporarily reduces appeal and productivity.
- Momentum. Repeating a move type lowers its cost and failure odds (routinisation). Leonard-Barton's core rigidity applies in reverse: a strong core knowledge stock in one technology raises the cost of moves in a distant technology. This creates path-dependent specialisation.
- Instability risk is low. The mechanism is damped by decay and works mainly as a brake that makes LLM agents' frequent pivots costly. That is important, because LLM players otherwise over-pivot.

### Gaps
- No quantitative hazard ratios were retrieved, and newspapers are a weak analogue for industrial makers. I found no meta-analytic estimate of the cost of distance-from-core in manufacturing.

## 6. Red Queen competition (Barnett & Hansen 1996; Derfus et al. 2008)

### Takeaway
The evidence is qualitative but direct. A firm's own actions raise performance, rivals' actions and fast responses erode it, and the effects are moderated by concentration and growth. Since action-reaction chains are already planned, add only the erosion term and a "fitness from competitive exposure" stock.

### Cited Findings
- Derfus, Maggitti, Grimm & Smith (AMJ 2008) studied all major competitors in 11 US industries, coding about 77,000 articles and more than 4,700 actions (pricing, capacity, geography, marketing, product). Aggressive competition has mixed effects on individual firms but makes industries and firms "fitter". In concentrated or low-growth industries, managers should be more cautious about acting, and acting quickly generally beats waiting. — [UMD Smith School summary](https://rhsmith.umd.edu/news/red-queen-effect)

### Inferences
- Plug-in. The appeal or market-share gain from an action decays at a rate proportional to the number of rival actions in the same arena over the last N months. The fitness stock accrues from exposure to rival actions and lowers future costs slightly. Barnett-Hansen's "competitive hysteresis" and myopia are background: fitness is learned against past rivals and is less useful against new entrants.
- Nonlinear behaviour: escalation (arms-race cycles) and regression to the mean of advantages.
- Instability risk is low.

### Gaps
- No effect sizes were retrieved, and no evidence is specific to industrial equipment.

## 7. Absorptive capacity and spillovers (Cohen & Levinthal 1990)

### Takeaway
The meta-analytic evidence that absorptive capacity predicts innovation is strong (241 studies). However, this session retrieved no usable functional-form parameters. Implement it as a mild convex term on the existing knowledge stock.

### Cited Findings
- Zou, Ertug & George meta-analysis (241 studies): absorptive capacity is a strong predictor of innovation and knowledge transfer, and its effect on financial performance is fully mediated by those two. Note that the SMU repository marks the paper as withdrawn. — [SMU repository](https://ink.library.smu.edu.sg/lkcsb_research/5627)

### Inferences
- Plug-in. R&D success probability p = p0 x (K / (K + K_half))^theta, so low-K firms struggle to turn R&D spend into knowledge. The spillover inflow is s x (K_own / (K_own + K_half)) x mean(K_rivals - K_own)+, so a laggard needs its own base to catch up. This gives rich-get-richer dynamics with a catch-up channel. Griffith-Redding-Van Reenen's "two faces of R&D" (background) supports the catch-up channel.
- Instability risk is medium. Combined with the 0.08 elasticity and learning curves, this risks runaway divergence. The 15%/yr depreciation and a cap on K are dampers.

### Gaps
- No usable parameters for the functional form were retrieved. The meta-analysis has been withdrawn.

## 8. Installed base, switching costs, network effects and reputation asymmetry

### Takeaway
These mechanisms fit the B2B equipment setting well, but this session could not verify the evidence. They are background only.

### Cited Findings
- I found no verified sources in this session for Arthur (1989), Klemperer, or Farrell & Klemperer (2007). An attempt to fetch Mittal, Ross & Baldasare (1998) on the asymmetric impact of negative and positive attribute performance was blocked.

### Inferences
- Background mechanisms worth adding: aftermarket and service revenue tied to the installed base (high-margin spares lock customers in); a service-network density threshold that raises appeal once crossed; and asymmetric reputation updating, where bad events hurt more than good events help. In the sim, reputation would rise slowly and fall fast.
- Instability risk is medium. Lock-in plus reputation asymmetry can make the leader permanent, so cap the installed-base effect.

### Gaps
- No verified parameters for switching costs in industrial equipment, network-effect thresholds or the reputation gain/loss ratio. These need targeted follow-up research.

## 9. Ranking of mechanisms by value for the sim versus complexity

### Takeaway
Priority order: (1) real options and sunk US entry under tariff uncertainty; (2) convex capacity utilisation; (3) financing wedge and distress spiral; (4) lumpy, irreversible capacity; (5) disruption stock and momentum; (6) absorptive capacity; (7) installed base and switching costs; (8) Red Queen erosion. Items 1-4 rest on strong peer-reviewed numbers. Items 5-8 rest on thinner or unverified evidence.

### Cited Findings
- Real options and hysteresis: parameters from [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf), [Das, Roberts & Tybout 2007](https://sites.psu.edu/tyboutpublicfiles/files/2023/07/MS3734_November_06.pdf) and [Handley & Limão](https://www.nber.org/papers/w17790).
- Convex supply: [Boehm & Pandalai-Nayar](https://www.nber.org/papers/w26829).
- Financing costs: [Hennessy & Whited 2007](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html); the sensitivity critique in [Kaplan & Zingales 1997](https://web.stanford.edu/~piazzesi/Reading/Kaplan%20&%20Zingales%201997.pdf).

### Inferences
- Rationale for the order:
  1. Real options and sunk US entry directly model the tariff case, are well estimated and give a bounded piecewise rule.
  2. Convex utilisation is one equation with strong AER evidence and interacts naturally with Bertrand pricing.
  3. The financing wedge and distress spiral is the main source of tipping, but needs recovery levers.
  4. Lumpy, irreversible capacity is cheap and creates cycles, and uses the same parameters as item 1.
  5. The disruption stock and momentum mechanic brakes LLM over-pivoting, but its evidence is weaker.
  6. Absorptive capacity strengthens the knowledge stock but needs damping.
  7. Installed base and switching costs fit the case well, but lack verified parameters here.
  8. Red Queen erosion overlaps with the planned action-reaction chains.
- Which of these matter most for mid-size industrial manufacturers: the size-dependent numbers favour financing frictions (small firms face twice the flotation and bankruptcy costs) and sunk export-entry costs. Those are the mechanisms with firm-level evidence that scales with size.
- Auditability rule: every mechanism should be one named state variable with an explicit update equation and a cited parameter or a flagged design choice, and should be logged each month.

### Gaps
- I found no empirical horse-race comparing these mechanisms' relative importance for mid-size industrial manufacturers. The ranking is a judgement based on evidence quality and case fit.
