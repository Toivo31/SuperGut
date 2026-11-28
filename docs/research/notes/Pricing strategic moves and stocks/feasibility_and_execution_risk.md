# Feasibility and execution risk: how firm stocks (cash, capacity, knowledge, customer base) should shape strategic-move outcomes

Scope: functional forms and empirical magnitudes to make stocks change the feasibility, cost and success probability of moves in a monthly 3-firm simulation (EUR 28.8M revenue/month, EUR 132M starting cash). Source tags: [PR] = peer-reviewed; [WP] = working paper; [GREY] = practitioner/grey literature. Items tagged (TK) come from training knowledge and their exact figures were NOT re-verified in this session; the report writer should treat them as "well-known but check before quoting".

## 1. Financing constraints: turning cash and leverage into a cost-of-funds premium or investment cap

### Takeaway
External funds cost more than internal cash. Structural estimates put the marginal cost of new equity at about 5% of the amount raised for large firms and about 11% for small firms, with bankruptcy costs of 8-15% of capital. The best model is a convex premium that rises once a move's cash need exceeds liquid cash plus a precautionary buffer, not a hard cap. Low cash should then raise the probability that a "scaled down / delayed / financed at a penalty" scenario happens.

### Cited Findings
- Hennessy and Whited (2007, J. Finance 62(4):1705-1745) [PR], structural estimation: estimated **marginal equity flotation costs start at 5.0% for large firms and 10.7% for small firms**. **Bankruptcy costs are 8.4% of capital (large) and 15.1% (small)**. Frictions are higher for low-dividend firms and for firms flagged as constrained by the Cleary and Whited-Wu indexes. — [IDEAS/RePEc abstract](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html)
- In Hennessy-Whited the cost is "marginal" and "starts at": the flotation cost function is increasing (convex) in the amount raised. Linear-quadratic issuance costs of the form λ0 + λ1·e + 0.5·λ2·e² are the standard specification in this literature. (TK on the exact functional form; the abstract confirms only that the costs "start at" those levels.) — [IDEAS abstract](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html)
- Whited and Wu (2006, Rev. Financial Studies) [PR] financial-constraint index, the fitted shadow value of external funds: **WW = −0.091·CF − 0.062·DIVPOS + 0.021·TLTD − 0.044·LNTA + 0.102·ISG − 0.035·SG**. Here CF = cash flow/assets, DIVPOS = dividend-payer dummy, TLTD = long-term debt/assets, LNTA = log assets, ISG = industry sales growth, SG = own sales growth. Higher values mean more constrained. Leverage raises the index and size lowers it. Note: the fetched PDF text was garbled. The sign on CF in the fetched output appeared as +0.091, but the index is conventionally quoted with −0.091 (more cash flow means less constrained); verify against the original. — [Whited & Wu 2006 PDF](https://www.bauer.uh.edu/wu/Papers/RFS2006_FinConstr.pdf)
- Whited-Wu: a constrained-minus-unconstrained return factor earns 2.18% per year (value-weighted) and 2.76% (equal-weighted), not significant. This is weak evidence of a cost-of-capital premium for constrained firms. — [Whited & Wu 2006](https://www.bauer.uh.edu/wu/Papers/RFS2006_FinConstr.pdf)
- Bates, Kahle and Stulz (2009, J. Finance 64(5):1985-2021) [PR]: the average cash-to-assets ratio of US industrial firms **more than doubled from 1980 to 2006**. By 2006 the average firm could repay all its debt from cash. The increase is driven by riskier cash flows, lower inventories and receivables, and higher R&D intensity, so the **precautionary motive** explains it. There was no consistent evidence of agency motives. — [EconPapers abstract](https://econpapers.repec.org/RePEc:bla:jfinan:v:64:y:2009:i:5:p:1985-2021); [NBER WP 12534](https://www.nber.org/papers/w12534)
- (TK) Fazzari, Hubbard and Petersen (1988, Brookings Papers) [PR]: in Q-type investment regressions, the investment/capital coefficient on cash flow/capital is about 0.46 for low-dividend ("constrained") firms versus about 0.23 for high-dividend firms. Investment of constrained firms is about twice as sensitive to internal cash. — [Brookings](https://www.brookings.edu/articles/financing-constraints-and-corporate-investment/)
- (TK) Kaplan and Zingales (1997, QJE) [PR] reclassified FHP's 49 low-dividend firms using annual reports. The least constrained subgroup showed the *highest* cash-flow sensitivity, so cash-flow sensitivity is not a monotone measure of constraints. Fazzari-Hubbard-Petersen (2000) replied. The debate is unresolved. For simulation design this means: don't encode constraint purely as "investment ∝ cash flow". Encode it as a cost wedge on external funds. — [QJE DOI 10.1162/003355397555163](https://doi.org/10.1162/003355397555163)
- (TK) Lee, Lochhead, Ritter and Zhao (1996, J. Financial Research) [PR], US direct issuance costs as % of proceeds: IPOs about 11%, seasoned equity about 7%, convertibles about 3.8%, straight debt about 2.2%. Costs fall steeply with issue size (economies of scale). — [DOI 10.1111/j.1475-6803.1996.tb00586.x](https://doi.org/10.1111/j.1475-6803.1996.tb00586.x)
- (TK) Almeida, Campello and Weisbach (2004, J. Finance) [PR] "cash flow sensitivity of cash": constrained firms save a positive fraction of each extra unit of cash flow as cash (on the order of 0.05-0.06), while unconstrained firms do not. Constrained firms hoard. — [DOI 10.1111/j.1540-6261.2004.00679.x](https://doi.org/10.1111/j.1540-6261.2004.00679.x)

### Inferences
- **Suggested soft cost-of-funds schedule** (monthly simulation, EUR):
  - Define liquid headroom H = Cash − B. B is a precautionary buffer, e.g. 1-2 months of operating costs. Benchmark: Bates-Kahle-Stulz cash ratios imply industrials hold meaningful buffers. The firm's starting point of 3 months of revenue is generous.
  - For a move needing outlay I, the external need is E = max(0, I − H).
  - Effective cost: I + E·(λ0 + λ1·E/Size). Use λ0 ≈ 0.05 (large-firm Hennessy-Whited marginal equity cost) or about 0.02-0.03 if debt-financed. Set λ1 so the marginal cost reaches 0.10-0.15 when E is a large fraction of firm size (small-firm Hennessy-Whited level plus bankruptcy-cost proxy).
  - Leverage multiplier: scale λ by (1 + k·Debt/Assets), consistent with the positive TLTD weight in Whited-Wu.
- **Probability shifts for scenario weights**: let r = I/H be the cash-coverage ratio. A natural mapping is logistic: p(financing-driven delay or scale-down) = 1/(1+exp(−(a + b·log r))). Calibrate so p ≈ 0.05 when r ≤ 0.5 (comfortably self-financed) and p ≈ 0.5 when r ≈ 1.5-2.
- **Precautionary behaviour**: firm LLMs, or a rule, should be pushed to rebuild cash after big outlays. Bates-Kahle-Stulz and Almeida et al. show riskier cash flows raise target cash. A firm hit by a price war (higher cash-flow volatility) should target a higher buffer.
- Because Kaplan-Zingales casts doubt on cash-flow sensitivity, model the *cost* wedge (Hennessy-Whited style) rather than hard-wiring an investment-cash-flow coefficient.

### Gaps
- No EU-specific issuance cost estimates found this session. EU bank-loan spreads for mid-cap industrials would be the more relevant marginal financing cost.
- FHP/KZ/ACW/LLRZ coefficients were not re-fetched; verify before quoting exact values.

## 2. Execution risk: overrun, delay and failure distributions

### Takeaway
Project outcomes are fat-tailed. The median IT project lands on budget, but the mean overrun is +80% and about a quarter of projects more than double their budget, fitting a power law with α ≈ 2.3. Industrial and plant projects (thermal and wind power, transmission, solar) are much thinner-tailed than IT, nuclear or large dams. Launched new products succeed about 60% of the time, but only about 1 in 4-11 ideas or projects becomes a commercial success. Overall: about 50-60% of new manufacturing entrants exit within 5 years, and most M&A deals fail to create value for the acquirer.

### Cited Findings
- Flyvbjerg, Budzier et al. "The Empirical Reality of IT Project Cost Overruns: Discovering a Power-Law Distribution" (J. Management Information Systems 2022; arXiv 2210.01573) [PR]:
  - Sample: 5,392 IT projects (2002-2014); 4,677 have cost data.
  - Actual/estimated cost: **mean 1.8, median 1.0**. Overruns and underruns are about equally frequent.
  - **26.5% of projects have actual/estimated > 2.0**. Maximum ratio 280.
  - Power-law tail **α = 2.3** (bootstrap mean 2.35, SD 0.20) for x0 = 2. α < 2 (infinite variance) for x0 between 7.1 and 18.8.
  - **Schedule overrun tail α = 3.3** (n = 962). Effort overrun α = 2.6.
  - Mean overruns by type: ERP 1.3, HRM 1.5, MIS 1.8, SCM 2.2. Public 2.1 versus private 1.4.
  - The power law fits better than a lognormal (Vuong 3.55, p < 0.001).
  — [arXiv PDF](https://arxiv.org/pdf/2210.01573); [ORA Oxford](https://ora.ox.ac.uk/objects/uuid:a6ea9269-366c-4c7a-8b05-782f5fa3b0d2)
- (TK) Flyvbjerg and Gardner, *How Big Things Get Done* (2023) [GREY, based on Flyvbjerg's database of about 16,000 projects]:
  - Only **8.5% of projects hit both cost and schedule targets**; 0.5% hit cost, schedule and benefits.
  - Fat-tailed types: nuclear storage, Olympics, nuclear power, hydro dams, IT, non-IT ICT, buildings, aerospace, defense.
  - Thin-tailed types (mean overruns roughly 1-15%): solar, energy transmission, wind, thermal power, roads.
  - Exact per-type means not re-verified. See also Flyvbjerg et al. "The Uniqueness of IT Cost Risk: A Cross-Group Comparison of 23 Project Types" for the cross-type comparison. — [WRH Oxford listing](https://www.wrh.ox.ac.uk/publications/publication_modal/2243583); [ITU Pure](https://pure.itu.dk/en/publications/the-uniqueness-of-it-cost-risk-a-cross-group-comparison-of-23-pro/)
- PDMA 2012 Comparative Performance Assessment Study (Markham and Lee 2013) [GREY/industry survey; peer-reviewed version in JPIM 2013]:
  - 453 business units in 24 countries.
  - **New-product success rate among launched products: 61% overall; North America 67.5%, Europe 56.8%, Asia 48.6%**.
  - Ideas needed per successful product: **4.5 for "best" firms versus 11.4 for "the rest"**.
  - Failure rates were about 20% for the best versus about 50% for the rest (group labels inferred).
  — [PDMA knowledge hub](https://community.pdma.org/knowledgehub/bok/tools-and-metrics/best-vs-the-rest)
- (TK) Mansfield et al. (1971/1977) [PR/book] on industrial R&D projects in chemicals, drugs, petroleum and electronics:
  - P(technical success) ≈ 0.57.
  - P(commercialisation | technical success) ≈ 0.65.
  - P(economic success | commercialised) ≈ 0.74.
  - **Overall ≈ 0.27**.
  - A classic staged-gate decomposition usable for R&D scenarios. — [Mansfield 1981 summary, AER/JSTOR search](https://www.jstor.org/action/doBasicSearch?Query=Mansfield+probability+of+technical+success+commercialization)
- (TK) Dunne, Roberts and Samuelson (1988, RAND J. Econ.) [PR], US Census of Manufactures: about 62% of entrants exit within 5 years and about 80% within 10 years. Entrants via diversification by existing multi-plant firms survive markedly better than de novo entrants. — [DOI 10.2307/2555667](https://doi.org/10.2307/2555667)
- (TK) M&A: Christensen, Alton, Rising and Waldeck (HBR 2011) [GREY] cite 70-90% of acquisitions failing to meet expectations. Peer-reviewed event studies (e.g. Moeller, Schlingemann and Stulz 2004/2005, J. Finance) find acquirer announcement returns roughly zero on average, with large losses in a fat left tail. — [HBR](https://hbr.org/2011/03/the-big-idea-the-new-ma-playbook)

### Inferences
- **Scenario parameterisation for a capital or plant project** (thin-tailed industrial class):
  - Cost multiplier ~ lognormal with median 1.0-1.05 and σ ≈ 0.15-0.25.
  - P(overrun > 25%) ≈ 10-15%.
  - Delay of 1-3 months with probability 30-40%, since only 8.5% of projects hit cost and schedule together.
- **IT/digital or "new business model" moves**: cost multiplier with median 1.0, mean 1.8 and power-law tail α ≈ 2.3 above 2×. Equivalently, P(>2× budget) ≈ 0.25 and P(>4×) ≈ 0.25·(2)^(−1.3) ≈ 0.10. Schedule slips are thinner-tailed (α ≈ 3.3).
- **New product (R&D pipeline) scenarios**: P(launch succeeds | launched) ≈ 0.55-0.6 for a European firm. P(an idea or project becomes a commercial success) ≈ 0.1-0.25, scaled by capability (section 3): "best" firms need about 2.5× fewer ideas per success.
- **Market entry** (new segment or region): base P(survive 5 years) ≈ 0.4. Entry by an established diversifier is materially higher; the industrial-equipment firms here are diversifiers, so use roughly 0.5-0.6.
- **Acquisitions**: P(meets plan) ≈ 0.3. The remainder splits into "integration delay / synergy shortfall" (most likely) and "write-down" (fat tail).

### Gaps
- No manufacturing-plant-specific overrun distribution (e.g. factory or production-line builds) was retrieved this session. Thermal power and transmission are the closest proxies in Flyvbjerg's data.
- Per-type means and α for the 23 project types were not extracted (the fetched ORA file was the IT paper, not the 23-type paper).

## 3. Capability stocks and success: knowledge, absorptive capacity, learning, Penrose limits

### Takeaway
Success odds should rise with the relevant capability stock, with diminishing returns. Absorptive capacity makes returns to R&D and to external knowledge increasing in the existing knowledge stock. Penrose-type managerial constraints mean that growing fast in one period lowers achievable growth, and raises execution failure, in the next.

### Cited Findings
- Tan and Mahoney (2005, Managerial and Decision Economics 26(2):113-127) [PR], "Examining the Penrose effect in an international business context". The capacity of experienced managers limits growth per period. Fast growth in one period should be followed by slower growth, because management can't expand quickly and training new managers absorbs capacity. Evidence: for Japanese firms entering US industries, **rapid expansion in one period reduced growth in the next** in industries with high knowledge tacitness, globalisation and unionisation. — [EconPapers](https://econpapers.repec.org/RePEc:wly:mgtdec:v:26:y:2005:i:2:p:113-127)
- (TK) Penrose (1959), *The Theory of the Growth of the Firm*; Uzawa (1969, JPE) [PR]. In Uzawa, a "Penrose function" φ(g) gives the investment cost per unit of capital needed to grow at rate g, with φ' > 0 and φ'' > 0. Growth is costlier the faster it is (convex adjustment costs). — [Uzawa 1969 JSTOR](https://www.jstor.org/stable/1829475)
- (TK) Cohen and Levinthal (1990, ASQ 35:128-152) [PR], absorptive capacity. A firm's ability to recognise, assimilate and apply external knowledge is a function of its prior related knowledge, largely built by its own R&D. R&D has a "two faces" return: it generates innovation and builds absorptive capacity. — [DOI 10.2307/2393553](https://doi.org/10.2307/2393553)
- (TK) Learning curves: Dutton and Thomas (1984, AMR) [PR] surveyed over 100 industrial progress ratios. Typical values are 70-90% (unit cost falls 10-30% per doubling of cumulative output), with a mode around 80%. — [DOI 10.5465/amr.1984.4277636](https://doi.org/10.5465/amr.1984.4277636)
- (TK) Hall and Mairesse / Griliches knowledge-capital literature [PR]: an R&D-stock depreciation rate of 15% per year is conventional, which matches the simulation's knowledge-decay setting. — [Hall 2005 "Measuring the returns to R&D" NBER](https://www.nber.org/papers/w13473)

### Inferences
- **R&D success as a function of spend x and knowledge K** (Ericson-Pakes form, section 5, with knowledge scaling the efficiency): p = α(K)·x / (1 + α(K)·x), with α(K) = α0·(K/K̄)^θ. Here θ ≈ 0.3-0.7 captures absorptive capacity: a firm with twice the knowledge stock gets 1.2-1.6× the efficiency.
  - Alternatively, shift the mean of the existing lognormal success noise: μ = μ0 + θ·log(K/K̄).
- **Penrose constraint**: let g = proposed capacity or headcount growth over the next 12 months relative to current, and g* the "safe" organisational growth rate, e.g. 15-25% per year for a mature industrial (no direct source; a judgement call).
  - Execution-failure probability: p_fail(g) = p0 + κ·max(0, g − g*)².
  - Alternatively, inflate the cost multiplier by φ(g) = 1 + c·g² (Uzawa).
  - Carry a "recent growth" state so that growth in t−1 raises p_fail in t (Tan-Mahoney).
- **Learning**: a firm that recently ran a similar move (same move type) gets a cost multiplier of (cumulative experience)^(log2 0.8) and a higher success probability. This is reference-class learning; PDMA "best" firms have about 2.5× better idea-to-success ratios.

### Gaps
- No direct numeric estimate of the semi-elasticity of R&D project success with respect to prior knowledge stock was retrieved. θ above is a modelling suggestion, not an estimate.
- No sourced number for a "maximum sustainable growth rate" of manufacturing capacity or headcount was found.

## 4. Customer base effects: switching costs and installed base

### Takeaway
In industrial equipment, an installed base with switching costs (spare parts, service, compatibility, retraining) makes customers sticky. Marketing to win rivals' customers is less effective than serving one's own base, and a firm with a large base enjoys higher success rates on cross-selling and service moves. Equilibrium pricing under switching costs gives "bargain-then-rip-off" dynamics.

### Cited Findings
- (TK) Klemperer (1987, QJE; 1995, Rev. Econ. Studies) and Farrell and Klemperer (2007, Handbook of IO Vol. 3) [PR]. With consumer switching costs, firms compete hard for new customers (low introductory prices) and exploit locked-in customers. Switching costs make market shares more stable and can make markets less competitive overall. — [Farrell & Klemperer 2007 handbook chapter](https://doi.org/10.1016/S1573-448X(06)03016-0)
- The simulation's 17%/yr churn implies a mean customer lifetime of about 1/0.17 ≈ 6 years, consistent with sticky B2B relationships (derived, not sourced).

### Inferences
- **Marketing/entry success**: P(win share target) can be made increasing in own base share s_own and decreasing in rival lock-in.
  - Example: conquest-marketing effectiveness multiplier = (1 − s_rival_locked)^β.
  - Cross-sell or service moves get p = α_cs·s_own·x/(1 + α_cs·s_own·x).
- **Entry into a new segment** where the firm has no installed base: start from the de novo entrant survival base rate (section 2) rather than the diversifier rate, unless an existing customer relationship carries over.
- Switching costs imply that price cuts aimed at stealing customers move share slowly. Scenario generators should therefore weight "slow share gain" over "rapid share gain" when rivals have large bases.

### Gaps
- No empirical estimate of switching-cost magnitudes for industrial pumps or separators was retrieved this session.

## 5. Structural-model patterns: exact forms for investment success as a function of spend and state

### Takeaway
The workhorse Ericson-Pakes / Pakes-McGuire quality-ladder form is p(x) = αx/(1 + αx), with a separate depreciation shock of probability δ. Capacity models (Besanko-Doraszelski) either reuse this stochastic form or make investment deterministic, with a private cost shock giving a probability of choosing to invest. Both give simple, state-dependent probabilities that can feed the decision model.

### Cited Findings
- Quality-ladder form (Pakes-McGuire 1994 lineage), as implemented by Samano and Santugini (2015, HEC Montréal WP 15-03) [WP]:
  - **Pr[success | x_j] = α_j·x_j / (1 + α_j·x_j)**. α_j > 0 is firm-specific investment efficiency.
  - State transition ω' = min{max{ω + τ + η, 1}, M}, where τ ∈ {0,1} is the success draw and η ∈ {−1, 0} is an industry-wide depreciation shock with Pr[η = −1] = δ.
  - Baseline values: investment cost d = 1 per unit, α ∈ [0.1, 21], δ = 0.5 in figures, β = 0.925, M = 18.
  - Heterogeneous example: α_A = 18.7 versus α_B = 0.7.
  — [CIRPEE/HEC WP 15-03](https://depot.erudit.org/bitstream/004022dd/1/CIRPEE15-03.pdf)
- Pakes (2000/2007), "A Framework for Applied Dynamic Analysis in I.O." (NBER WP 8024; Handbook of IO Vol. 3, with Doraszelski) [PR chapter], frames investment as "sequential investments with stochastic outcomes". The exact formula was not shown on the fetched abstract page. — [NBER w8024](https://www.nber.org/papers/w8024)
- Besanko, Doraszelski, Lu and Satterthwaite (2010, Operations Research), "Lumpy capacity investment and disinvestment dynamics" [PR]:
  - Capacity is added in lumpy blocks (Δ = 5 units) and **investment is certain once chosen**.
  - The stochastic element is a private i.i.d. cost shock ε ~ Beta(3,3). Cost of adding capacity is c_e + σ_e·ε, with c_e = 72 and σ_e = 36.
  - This gives an investment probability F(ψ(i,j)) from a cutoff rule. Capacity depreciates by one block with probability δ ∈ {0, 0.1, 0.2}.
  - Transition for firm 1: up Δ with probability (1−δ)ε_e; stay with δε_e + (1−δ)(1−ε_e−ε_w); down Δ with δ(1−ε_e−ε_w) + (1−δ)ε_w; down 2Δ with δε_w.
  - "Soft" capacity constraints: output above capacity is allowed at a rapidly rising cost (hardness γ = 10).
  — [Kellogg PDF](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf)
- (TK) Besanko and Doraszelski (2004, RAND J. Econ.), "Capacity dynamics and endogenous asymmetries in firm size" [PR], use the stochastic form: the probability that investment x raises capacity by one unit is αx/(1+αx), alongside a depreciation probability. — [DOI 10.2307/1593641](https://doi.org/10.2307/1593641)

### Inferences
- **Unified mapping for the effect evaluator or decision model**: for any move m with spend x (EUR, normalised by monthly revenue), define
  - p_success = α_m(S)·x / (1 + α_m(S)·x)
  - log α_m(S) = log α_m0 + θ_K·log(K/K̄) + θ_C·log(Cbase/C̄) − θ_P·max(0, g − g*) − θ_F·max(0, I/H − 1).
  - The remaining probability mass is split across "delay" (cost multiplier 1, 1-3 month lag), "overrun" (cost multiplier drawn from the section 2 distributions) and "fail" (sunk spend, no stock gain). The mix tilts toward "delay/scale-down" when cash coverage is low and toward "fail" when the relevant capability stock is low.
  - Calibrate α_m0 so that at typical spend p_success matches the base rates: plant project on time and on budget about 0.4-0.6 (relaxed from Flyvbjerg's 8.5% joint target); new product commercial success about 0.25; acquisition meeting plan about 0.3; market entry 5-year survival about 0.5.
- The αx/(1+αx) form has p(0) = 0, p → 1 as x → ∞, and diminishing returns, with half-success spend x_½ = 1/α. Capabilities can therefore be described as "the spend at which success is 50%".
- Capacity: keep the build lag but add a Besanko-Doraszelski-style soft constraint (rising marginal cost above capacity) so that capacity shortfalls feed prices in the Bertrand game rather than acting as hard caps.

### Gaps
- The original Pakes-McGuire (1994, RAND) parameter values (e.g. α = 3, δ = 0.7) are commonly cited but were not verified this session.
- No empirical calibration of α linking euros spent to success probability in manufacturing was found. α must be calibrated to the base rates above.
