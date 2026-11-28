# Knowledge / R&D Capital and Learning-by-Doing as Carried-Over Firm State Variables

Scope: how R&D/knowledge capital is measured and modelled, empirical depreciation rates, elasticities, lags, how it maps into marginal cost (process) and product appeal (product), and learning-by-doing as a separate output-driven stock. Target: a round-based simulation with static Bertrand-Nash differentiated-product pricing each round and stock' = (1-δ)·stock + investment between rounds.

Verification note: every number below was checked against the fetched paper text or abstract page linked next to it. Where only a secondary summary was available (e.g. Hall 2005 rates, as reported in Hall-Mairesse-Mohnen 2010), that is flagged.

---

## 1. How is R&D/knowledge capital measured, and what depreciation rates are used and estimated?

### Takeaway
The standard tool is a perpetual-inventory stock K_t = (1-δ)K_{t-1} + R_t (sometimes with R lagged), with δ = 15% by convention. That convention comes from Griliches and from the fact that results were insensitive to δ, not from a measured rate. Direct estimates usually come out higher: about 20-36% in most studies, and 11%-73% across US industries in Li & Hall (2020), with pharma lowest.

### Cited Findings
- **Griliches (1979) framework.** Output is Y = F(X, K, u). Productivity is A = Y/X = D·X^(α+β-1)·K^γ·e^(λt+u). Knowledge K = G[W(B)R, v] is a lag-weighted sum of past R&D: W(B)R_t = w_0R_t + w_1R_{t-1} + w_2R_{t-2} + ... — [Griliches 1979, NBER chapter c8340](https://www.nber.org/chapters/c8340.pdf)
- Griliches expected the aggregate lag to be "a rather flat but somewhat bell-shaped lag structure": effects peak roughly 3-5 years after spending, with little private value left after about 10 years. He gives no estimates, and these figures are illustrative — [Griliches 1979](https://www.nber.org/chapters/c8340.pdf)
- Griliches separates **private** depreciation (obsolescence, and knowledge leaking to rivals, at "a rather high rate") from **social** depreciation, which he expects to be lower than private. He also includes intra-industry spillovers: y = B·X^·K_i^γ·K_0^ρ, with K_0 = ΣK_i — [Griliches 1979](https://www.nber.org/chapters/c8340.pdf)
- **Perpetual inventory is the workhorse.** "Almost all the studies reviewed here have used a simple perpetual inventory or declining balance methodology." The initial stock is the first R&D observation divided by (δ + g), where g is ex-post R&D growth, output growth or a notional 3-5% — [Hall, Mairesse & Mohnen 2010 (NBER w15622), pp. 15-18](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- **Depreciation estimates compiled by HMM (2010, p. 16):**
  - Bosworth (1978): 10-15%, from patent renewals.
  - Pakes & Schankerman (1984): 25%.
  - Klette (1994): 20%.
  - Bernstein & Mamuneas (2006): 18% (chemicals) to 29% (electrical products).
  - **Hall (2005): 27% overall, ranging from 15% (pharmaceuticals) to 36% (electrical products).**
  - Results changed little for δ between about 8% and 25%, so most researchers use the 15% Griliches settled on.
  - Source: [HMM 2010](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
  - The Hall (2005) figures are taken from HMM's summary. Hall's own paper is [NBER w13473 "Measuring the Returns to R&D: The Depreciation Problem"](https://nber.org/papers/w13473), which I did not fetch in full.
- **Li & Hall (2020, Review of Income and Wealth 66(1):161-180; BEA/NBER w22473).** They fit a forward-looking profit model to BEA/NSF data for 1987-2007 and find rates "in general higher than the traditionally assumed 15 percent" that vary across industries — [Li & Hall, NBER w22473](https://www.nber.org/papers/w22473.pdf); [RePEc record](https://ideas.repec.org/a/bla/revinw/v66y2020i1p161-180.html)
- **Li & Hall Table 2** (constant δ, NLS, 8.9% rate of return; standard errors in parentheses), from [NBER w22473](https://www.nber.org/papers/w22473.pdf):
  - Pharmaceutical: 11.2% (4.8)
  - Communication equipment: 19.2% (3.3)
  - Semiconductors: 22.6% (3.7)
  - Scientific R&D services: 29.5% (2.6)
  - Software: 30.8% (0.5)
  - Navigational/measuring/electromedical instruments: 32.9% (7.4)
  - Aerospace: 33.9% (6.5). Falls to 6.3% if a 1% rate of return is assumed.
  - Computers & peripherals: 36.3% (3.8)
  - Computer system design: 48.9% (7.9)
  - Motor vehicles & parts: 73.3% (2.9). Falls to 11.9% if a 1% rate of return is assumed.
- Li & Hall note that Eurostat's recommended 10-year service life is roughly a 20% geometric rate, and that the UK ONS uses 16%. They cite Griliches (1996): "the measurement of R&D depreciation is the central unresolved problem" — [Li & Hall](https://www.nber.org/papers/w22473.pdf)
- Doraszelski & Jaumandreu (2013) fix δ = 0.15 for their knowledge-capital comparison model, following Hall & Mairesse (1995). They report that "our own attempts at estimating δ together with the parameters ... have largely failed" — [D&J 2013 REStud](https://faculty.wharton.upenn.edu/wp-content/uploads/2013/12/restud-80-2013.pdf)

### Inferences
- A δ of 15% per year is a defensible baseline. A range of 10-35% per year matches the bulk of the evidence, with pharma at the low end and computers/electronics higher. Motor vehicles at 73% is an outlier and fragile: it falls to 11.9% under a different assumed rate of return.
- These rates are **private, revenue-based obsolescence** rates. They measure how fast a firm's R&D stops earning rents, which includes rivals catching up. This matches what a competitive sim needs.
- **Unit conversion:** if a round is shorter than a year, convert with (1-δ_round) = (1-δ_annual)^(round length in years).

### Gaps
- I did not fetch the BEA satellite account's current production table of R&D depreciation rates by industry. The BEA October 2016 SCB article states no numbers. Check BEA's own methodology table before saying "BEA uses X% for industry Y".
- I did not read Hall (2005/2007, w13473) in full. Its numbers here come from HMM's summary.
- I did not consult the OECD Frascati Manual directly.

---

## 2. What is the elasticity of output or cost with respect to R&D capital, and what are the rates of return?

### Takeaway
Firm-level output elasticities with respect to R&D capital range from about 0.01 to 0.25 and centre near 0.08. Cross-section estimates are higher than within-firm (time-series) estimates, which are often insignificant. The user's guess of 0.05-0.2 is broadly right, but ~0.08 is the better central value.

### Cited Findings
- Firm-level R&D elasticities range from 0.01 to 0.25, "centered on 0.08 or so." Cross-sectional estimates are generally higher than within estimates, which are often not significant — [HMM 2010, p. 22](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- Rates of return to R&D in developed economies "may be as high as 75% or so" but are more likely 20-30%. Dual (cost/profit function) studies are mostly "on the order of 10% to 20%." Returns to R&D generally exceed those to physical capital — [HMM 2010, pp. 23-24](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- Measuring R&D as a gross intensity biases the return estimate. With R&D growth of 3-10% and δ = 15%, the true gross rate "will be 2.5 to 5 times the estimated value" — [HMM 2010, p. 7](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- Doraszelski & Jaumandreu find "the return to R&D is often twice that of the return to investment in physical capital." Compared with the knowledge-capital model, they find higher elasticities and lower persistence — [D&J 2013](https://faculty.wharton.upenn.edu/wp-content/uploads/2013/12/restud-80-2013.pdf)

### Inferences
- **Process R&D.** Under a Cobb-Douglas/Hicks-neutral setup, an output elasticity γ ≈ 0.08 implies marginal cost scales as about K^(-γ), up to returns-to-scale terms. Doubling the R&D stock then cuts marginal cost by about 1 - 2^(-0.08) ≈ 5.4%. A form like c = c_0·(K/K_0)^(-γ) with γ in [0.03, 0.15] is empirically anchored. **This mapping from a production elasticity to a cost elasticity is my derivation, not a quoted result.**
- The elasticities are **revenue-productivity** measures. They mix process gains and price/quality effects (see §4), so splitting one γ into separate cost and appeal effects is a modelling choice.

### Gaps
- I found no verified source giving a direct elasticity of demand/quality (logit utility) with respect to an R&D stock. That calibration has to come from the structural IO models in §3 or be chosen freely.

---

## 3. How does the Ericson-Pakes / Pakes-McGuire quality ladder work, and how does quality enter logit demand?

### Takeaway
In Pakes-McGuire, each firm's quality ω is a discrete state on a ladder that enters logit utility through a concave g(ω). Investment x raises ω by one step with probability αx/(1+αx), and a depreciation shock lowers it by one step with probability δ. Each period, firms play a static Nash price game, which has exactly the user's "static Bertrand each round, stocks evolve between rounds" structure.

### Cited Findings
- The specification below is as restated in Doraszelski & Judd (NBER t0304), which reformulates the Pakes-McGuire (1994) example — [Doraszelski & Judd, NBER t0304](https://www.nber.org/papers/t0304.pdf)
- **Utility:** u_ik = g(ω_i) - p_i + ε_ik, with extreme-value shocks and an outside good normalised to 0. Demand is q_i = m·exp(g(ω_i)-p_i) / (1 + Σ_j exp(g(ω_j)-p_j)).
- **Quality function:** g(ω) = 3ω - 4 for ω ≤ 5, and 12 + ln(2 - exp(16 - 3ω)) for ω > 5. It is linear at first, then concave and bounded, so returns to quality diminish at the top.
- **Price competition:** firms maximise q_i(p_i - c). Each state has a unique Nash equilibrium of the price game, solved from the first-order conditions.
- **Transitions:**
  - Investment succeeds with probability αx/(1+αx), raising quality by one step.
  - Depreciation occurs with probability δ, lowering quality by one step.
  - Interior-state probabilities: up = (1-δ)αx/(1+αx); stay = (1-δ+δαx)/(1+αx); down = δ/(1+αx).
  - Original PM used an industry-wide shock; D&J use independent shocks per firm.
- **Parameters:** α = 3, δ = 0.7, m = 5, c = 5, M = 18 (or 9) quality levels, β = 0.925.
- **Correction to the brief.** In the Doraszelski-Judd restatement, depreciation is a per-firm downward step with probability δ. In Ericson-Pakes / Pakes-McGuire, the original story is that the outside good improves, which pushes all firms' relative quality down together. This is the industry-wide shock in original PM. I did not verify that from the Ericson-Pakes (1995) text itself, so treat the "outside-good improvement" reading as unverified here — [Doraszelski & Judd](https://www.nber.org/papers/t0304.pdf)
- Doraszelski & Satterthwaite describe the Ericson-Pakes framework as using a reduced-form profit π_n(ω) together with investment that shifts the distribution of future states ("it does ensure a more favorable distribution over future states") — [Doraszelski & Satterthwaite 2003](https://www.kellogg.northwestern.edu/research/math/papers/1383.pdf)

### Inferences
- For the sim's "product appeal" input, PM supports appeal_i = g(Q_i) with g concave and bounded, entering the logit mean utility additively alongside -α·p.
- A deterministic analogue of PM's stochastic step is Q' = (1-δ)Q + f(x) with concave f, for example f(x) = αx/(1+αx). This is a modelling choice; PM itself is stochastic and discrete.
- δ = 0.7 in PM is a computational illustration, **not an empirical estimate**.
- An outside-good drift (a common δ on all firms' appeal relative to the outside option) is an alternative to firm-level decay. It keeps relative positions fixed while forcing continued investment.

### Gaps
- I did not fetch Ericson & Pakes (1995, REStud) or the original Pakes & McGuire (1994, RAND 25(4):555-589) PDF. The parameterisation above is from the Doraszelski-Judd restatement.

---

## 4. Process vs product R&D: cost-reducing R&D, firm size, and endogenous Markov productivity

### Takeaway
The theory canon models cost-reducing (process) R&D as a direct cut to unit cost, with spillovers. Empirically, process and product R&D are hard to separate. Process R&D shows higher measured returns, partly because quality gains are missed by price deflators. Doraszelski-Jaumandreu replace the deterministic stock with a controlled Markov productivity process that has large unpredictable shocks.

### Cited Findings
- **d'Aspremont & Jacquemin (1988).** Unit cost is C_i = [A - x_i - βx_j]q_i, with spillover 0 < β < 1. R&D costs γx_i²/2 ("diminishing returns to R&D expenditures"). R&D is chosen first, then output. **Competition is Cournot, not price.** With β > 0.5, R&D cooperation raises R&D and output relative to the noncooperative case. Noncooperative R&D is x* = (a-A)(2-β)/(4.5bγ - (2-β)(1+β)) — [d'Aspremont & Jacquemin 1988](https://www.di.ens.fr/~aspremon/Claude/PDFs/dAsp88a.pdf)
- **Cohen & Klepper (1996).** Process innovations are harder to sell separately from the firm and generate less growth, so the return to process R&D depends more on the firm's existing output. They derive and test predictions on how the process share of R&D rises with firm size within industries — [Cohen & Klepper 1996, REStat 78(2):232-243](https://ideas.repec.org/a/tpr/restat/v78y1996i2p232-43.html)
- Most studies find higher returns to process R&D than to product R&D, for three reasons:
  - the two are hard to separate and complementary;
  - product quality gains are poorly captured in price indices;
  - new products bring short-run adjustment costs.
  - Source: [HMM 2010, p. 19](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- **Doraszelski & Jaumandreu (2013).** Productivity follows ω_jt = g(ω_{j,t-1}, r_{j,t-1}) + ξ_jt. Log R&D is chosen at t-1, and the shock ξ arrives after the spending. g is non-parametric. Productivity is Hicks-neutral in a Cobb-Douglas production function. The data are a panel of about 1,800 Spanish manufacturing firms in the 1990s.
  - Var(ξ)/Var(ω) runs from about 0.24 (chemicals) to 0.75 (textiles): 25-75% of productivity variance is unpredictable when R&D is chosen.
  - The Griliches knowledge-capital model (δ = 0.15) is "very clearly rejected".
  - Productivity and R&D are complements in most industries.
  - "Old knowledge is hard to keep but new knowledge is easy to add."
  - R&D performers have 3-5% higher mean expected productivity and account for 65-90% of productivity growth in intermediate- and high-innovation industries.
  - The paper does not separate process from product innovation.
  - Source: [D&J 2013](https://faculty.wharton.upenn.edu/wp-content/uploads/2013/12/restud-80-2013.pdf); [abstract](https://econpapers.repec.org/RePEc:oup:restud:v:80:y:2013:i:4:p:1338-1383)

### Inferences
- The D&J evidence argues for adding **noise** to the R&D→state transition (for example a multiplicative shock on the increment) and for **fast decay / low persistence**, rather than a smooth deterministic stock with 15% decay.
- The d'Aspremont-Jacquemin linear cost-reduction form (c = A - x_i - βx_j) can be used with Bertrand pricing, but the original paper is Cournot. A spillover term β·(rivals' stock) is an optional extension.

### Gaps
- I did not verify a direct empirical split of R&D budgets into process and product shares (Cohen-Klepper report shares, but I only read the abstract).

---

## 5. Learning-by-doing: progress ratios and forgetting rates

### Takeaway
Learning-by-doing is a separate stock driven by cumulative output, not spending. Typical progress ratios are 0.70-0.95, meaning a 5-30% cost fall per doubling of experience. Forgetting estimates disagree: Benkard finds about 40% per year in aircraft, while Thompson's re-estimate of Liberty ships finds forgetting "may well be zero."

### Cited Findings
- **Besanko, Doraszelski, Kryukov & Satterthwaite (2010, Econometrica 78(2):453-508).**
  - Know-how e moves as e' = e + q - f, where q is a sale and f is a unit of forgetting.
  - Marginal cost is c(e) = κe^η for e < m and κm^η afterwards, with η = log₂ρ: "Marginal cost decreases by 100(1−ρ) percent as the stock of know-how doubles."
  - Forgetting probability is Δ(e) = 1-(1-δ)^e.
  - Demand is logit with **price competition**: the probability of making the sale is 1/(1+exp((p_n - p_{-n})/σ)), with no outside good in the baseline.
  - Baseline values: M = 30, m = 15, κ = 10, σ = 1, β = 1/1.05.
  - Source: [BDKS working paper PDF](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/Learning%20by%20Doing.pdf); [RePEc](https://econpapers.repec.org/RePEc:ecm:emetrp:v:78:y:2010:i:2:p:453-508)
- BDKS: "most empirical estimates of progress ratios are in the range of 0.7 to 0.95 (Dutton and Thomas (1984))." They report that Benkard (2000) and Argote, Beckman & Epple (1990) "found monthly rates of depreciation ranging from 4 to 25 percent of the stock of know-how," and that the implied forgetting rate δ in their model is below 0.1 — [BDKS](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/Learning%20by%20Doing.pdf)
- **Benkard (2000, AER 90(4)), L-1011 aircraft.** The data reject the simple learning hypothesis. There is "strong support ... for the hypothesis of organizational forgetting," and some, but not all, experience transfers across aircraft generations — [Benkard 2000, NBER w7127](https://www.nber.org/papers/w7127)
- **Benkard (2004, REStud).**
  - Experience moves as E_{t+1} = δE_t + q_t.
  - The labour requirement is ln L = ln A + θ ln E + γ ln S, where S is line speed.
  - Monthly retention is 0.960, or 0.613 annually (SE 0.023), which means **about 40% of experience lost per year**.
  - θ = -0.63, giving a 36% learning rate per doubling (progress ratio about 0.64, steeper than typical).
  - Demand is nested logit; **competition is quantity-setting, not price**.
  - Source: [Benkard 2004](https://web.stanford.edu/~lanierb/research/Dynamic_Aircraft_RES.pdf)
- **Argote, Beckman & Epple (1990, Management Science 36(2):140-154), Liberty ships.** Knowledge from production "depreciates rapidly," and cumulative output overstates how long learning lasts. Late-starting yards were more productive, but there was no transfer once production had begun — [ABE 1990](https://ideas.repec.org/a/inm/ormnsc/v36y1990i2p140-154.html)
- **Thompson (2007, Management Science 53(6):908-918).** Using newly built archival data and controlling for product mix, he finds forgetting rates "much smaller than previously reported, and may well be zero" — [Thompson 2007](https://ideas.repec.org/a/inm/ormnsc/v53y2007i6p908-918.html)

### Inferences
- **Progress ratio ~0.80** (a 20% cost fall per doubling) sits inside the 0.70-0.95 band and matches the "20% learning curve" rule of thumb Benkard cites. A good default is 0.80-0.85.
- **Forgetting** is contested. Benkard's ~40%/year is an upper anchor; Thompson's ≈0 is a lower one. A default of 10-30%/year with sensitivity analysis is reasonable, but that is a choice, not a consensus.
- Learning-by-doing differs from R&D in its **driver**: production volume (q) rather than spending. In a Bertrand sim this creates the BDKS incentive to price aggressively now to move down the learning curve. That is a qualitatively distinct dynamic, which justifies a separate stock.
- The functional form maps directly onto the sim: experience' = (1-δ_LBD)·experience + q_this_round, and mc = κ·max(experience, 1)^(log₂ρ), floored at the bottom of the learning curve m.

### Gaps
- I did not fetch the original Dutton & Thomas (1984) progress-ratio distribution; the 0.7-0.95 range is as cited by BDKS.
- I did not verify the exact numeric forgetting estimates in Argote-Beckman-Epple; the abstract gives no figure.

---

## 6. Lags between R&D spending and its effect (gestation lags)

### Takeaway
Gestation lags between R&D spending and its effect are usually put at 1-3 years, and longer for spillovers. Li & Hall use a 2-year lag, while BEA uses zero. D&J find a single one-period lag enough in most industries.

### Cited Findings
- Pakes & Schankerman (1984) found gestation lags of 1.2-2.5 years appropriate. A 2010 NSF survey reports an average gestation lag of 1.94 years across all industries. Li & Hall assume 2 years in their main estimates; BEA uses zero. Using a zero lag gives slightly higher depreciation estimates — [Li & Hall](https://www.nber.org/papers/w22473.pdf)
- Reported lags vary by study and measure:
  - Mansfield et al. (1971): median of about 3 years from R&D to innovation.
  - Ravenscraft & Scherer (1982): mean of 4-6 years.
  - Adams (1990): best-fitting lag of about 20 years (own R&D).
  - Ducharme & Mohnen (1996): 5-6 years for own R&D, 7-11 years for spillovers.
  - Griliches & Mairesse (1984): the effect drops sharply after two years.
  - Source: [HMM 2010, pp. 17-18](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- D&J: a second lag of R&D matters in only one of ten industries — [D&J 2013](https://faculty.wharton.upenn.edu/wp-content/uploads/2013/12/restud-80-2013.pdf)

### Inferences
- In a round-based sim, a **one-round lag** (investment in round t affects inputs from round t+1) is the minimal defensible choice. If rounds are much shorter than a year, use a lag of about 2 years' worth of rounds, or a pipeline stock.

### Gaps
- None critical.

---

## 7. Recommendation: one combined stock or separate stocks, and should learning-by-doing be separate?

### Takeaway
Use (a) an R&D knowledge stock driven by investment and (b) a learning-by-doing experience stock driven by output. Splitting R&D into process (→ marginal cost) and product (→ appeal) stocks is supported by theory and by Cohen-Klepper's process/product distinction, but empirical depreciation and elasticity estimates exist only for the combined stock. The split is therefore a modelling choice.

### Cited Findings
- Empirical depreciation and elasticity estimates are for total R&D stocks. Process and product R&D are "hard to separate and complementary" — [HMM 2010, p. 19](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- The canonical structural IO models already use separate state variables by channel:
  - quality → logit utility (Pakes-McGuire) — [Doraszelski & Judd](https://www.nber.org/papers/t0304.pdf)
  - cumulative output → marginal cost (BDKS) — [BDKS](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/Learning%20by%20Doing.pdf)
  - spending → unit cost (d'Aspremont-Jacquemin) — [dAJ 1988](https://www.di.ens.fr/~aspremon/Claude/PDFs/dAsp88a.pdf)
- Process R&D's return depends on the firm's own output scale, while product innovation can drive growth — [Cohen & Klepper 1996](https://ideas.repec.org/a/tpr/restat/v78y1996i2p232-43.html)

### Inferences (modelling choices, not empirical findings)
1. **Option A (parsimonious).** One knowledge stock K, with K' = (1-δ_K)K + R and δ_K = 0.15 (range 0.10-0.35 per year). It feeds two inputs:
   - mc = c_0·(K/K_0)^(-γ_c), with γ_c ≈ 0.05-0.10;
   - appeal = g(K), concave and bounded as in Pakes-McGuire.

   This is closest to the measured evidence, but players cannot choose a direction for their R&D.
2. **Option B (richer, recommended if R&D strategy matters).** Two stocks: process K_p → marginal cost, and product K_q → appeal. Each follows (1-δ)·stock + investment, and both start from the same empirical δ, because there is no separate evidence. Product knowledge could plausibly get a somewhat higher δ, since rival imitation and outside-good improvement erode appeal, as in PM; this is speculative. Cohen-Klepper's logic emerges naturally: process stock is worth more to high-volume firms.
3. **Learning-by-doing as a separate stock: yes.** Its driver (q, not spending), its curvature (progress ratio ~0.8), and its strategic effect (forward-looking aggressive pricing, BDKS) all differ from R&D. Use E' = (1-δ_E)E + q and mc multiplier = (E/E_0)^(log₂ρ), with a floor. Take δ_E from about 0.1 to 0.4 per year (Thompson ≈0 to Benkard ≈0.4).
4. **Combining in marginal cost:** mc = base · f_R&D(K_p) · f_LBD(E), so both stocks act multiplicatively.
5. **Add stochasticity** to R&D increments, given D&J's finding that 25-75% of productivity variance is unpredictable. Use a one-round gestation lag. Use concave investment-to-increment mappings: PM's αx/(1+αx), or dAJ's quadratic R&D cost.

### Gaps
- I found no empirical estimate of a separate depreciation rate for product-quality knowledge versus process knowledge.
- I found no direct verified estimate of how R&D stock maps into logit-demand quality in estimated (not computational) models. The PM parameter values are illustrative.
