# Calibration and Validation of a Small LLM-Agent Cournot Market Model Against Short Firm-Level Series

Setup: N identical firms, Cournot partial-equilibrium market layer with a few numeric parameters (demand level, elasticity, cost), LLM department agents decide monthly, an out-of-world "tuner" edits prompts and weights. 24 monthly points: 12 to train, 12 held out. Three tariff shocks, two in training and one in the test window.

## 1. Standard estimation methods (MSM, indirect inference, SML, Bayesian/ABC, surrogates): which fit a 24-point, weekend-built model?

### Takeaway
The literature's methods (MSM, indirect inference, Bayesian/KDE, ABC, surrogates) were built for hundreds to thousands of observations and cheap, repeatable simulations. With 12 training months and an expensive, noisy LLM simulator, use them as design principles, not as formal estimators: (a) calibrate the 2 to 3 numeric market parameters analytically or by a small grid/MSM on cheap non-LLM runs; (b) treat the tuner as a simulated-minimum-distance optimiser over a small, pre-declared set of moments, with an explicit weighting; (c) prefer an ABC-style "accept parameter sets whose distance is under a tolerance" mindset over a single point estimate.

### Cited Findings
- **MSM in practice (Franke & Westerhoff).** They match nine moments (return autocorrelation, Hill tail index, mean absolute return, absolute-return ACF at lags 1 to 100). The weighting matrix is the inverse of a block-bootstrapped moment covariance (5,000 bootstrap samples). Model fit is judged by comparing the minimised J to its bootstrap/Monte Carlo distribution, not by a chi-square test. The winning model has 7 estimated parameters, with others fixed by normalisation. Each estimation simulates 10×T periods, where T = 6,866 daily observations. — [Franke & Westerhoff, BERG WP 78](https://www.Uni-Bamberg.de/fileadmin/vwl-fiwi/Forschung/BERG/BERG78_Westerhoff.pdf)
- **Validation survey (Fagiolo, Guerini, Lamperti, Moneta & Roventini).** Indirect inference is "the standard approach" for small ABMs with few parameters and short run times. MSM minimises a distance between simulated and observed moments, but "moment selection is arbitrary", the minimisation usually has no analytical solution, and it is computationally intensive. Bayesian methods use more of the data distribution, but "the selection of the prior distribution can possibly generate an artificial curvature to the posterior distribution." Output properties may "exist only conditional on the selected initial conditions, parametrization, the chosen random seed," so robustness checks are needed. — [Fagiolo et al. 2017, LEM WP 2017/23](https://www.lem.sssup.it/WPLem/files/2017-23.pdf)
- **Bayesian estimation of ABMs (Grazzini, Richiardi & Tsionas 2017, JEDC 77:26–47).** They propose Bayesian inference as an alternative to simulated minimum distance, covering three variants: a kernel-density likelihood with MCMC, parametric likelihood approximations, and ABC. ABC is "particularly suited when robust estimation is needed." The methods are tested on a 1-parameter model and a 9-parameter behavioural macro model. — [EconPapers abstract](https://econpapers.repec.org/RePEc:eee:dyncon:v:77:y:2017:i:c:p:26-47)
- **Head-to-head comparison (Platt 2020, JEDC 113).** It compares MSM, GSL-div and MIC objectives (with particle swarm or surrogate optimisers) against Grazzini-style Bayesian estimation. The Bayesian approach "consistently outperforms" the frequentist objective-function approaches. ABM calibration techniques "require further development in order to definitively calibrate large-scale models." — [Platt, arXiv 1902.05938](https://ar5iv.labs.arxiv.org/html/1902.05938)
- **Surrogate calibration (Lamperti, Roventini & Sani 2018).** An XGBoost meta-model maps parameters to a pass/fail (or real-valued) calibration criterion. Training is iterative with active learning: start from a Sobol quasi-random sample, then each round evaluate about log(budget) new points drawn from the surrogate's predicted positives. In their examples, under 1% of the parameter space passed. Kriging is said to scale poorly beyond about a dozen parameters. Split counts in the tree ensemble give a free ranking of parameter importance. — [Lamperti et al., arXiv 1703.10639](https://ar5iv.arxiv.org/html/1703.10639)
- **Indirect inference** originates with Gouriéroux, Monfort & Renault (1993, J. Applied Econometrics 8:S85–S118): fit a simple auxiliary model to both real and simulated data, then choose structural parameters so the two sets of auxiliary estimates coincide. — [EconPapers record](https://econpapers.repec.org/RePEc:jae:japmet:v:8:y:1993:i:s:p:s85-118)

### Inferences
- **Scale gap.** Franke-Westerhoff-style MSM relies on thousands of observations to bootstrap a moment covariance. With 12 training points, a bootstrapped optimal weighting matrix is not credible. Use a diagonal weighting instead: each moment's squared deviation divided by a plausible variance, for example the series' training-window variance or the variance across LLM seeds.
- **Indirect inference fits naturally.** A cheap auxiliary model works well, e.g. an OLS of monthly revenue growth on a tariff dummy and lagged margin, or a simple event-window difference. Fit it to the real data and to each simulated run, and have the tuner close the gap in auxiliary coefficients. The tuner then targets *response to shocks* rather than raw levels.
- **Split the calibration by cost.** Calibrate the numeric layer (elasticity, demand level, marginal cost) with closed-form Cournot relations (Section 4), or with a small grid/MSM using a cheap rule-based stand-in for the agents (e.g. agents play Cournot-Nash quantities). Only then let the expensive LLM tuner adjust behaviour. This avoids the identification tangle of tuning prompts and structural parameters together.
- **Surrogates have no budget here.** Lamperti-style surrogates are useful only with hundreds of runs. A weekend budget of perhaps 20 to 100 full LLM runs is too small, so a coarse grid or Latin hypercube over 2 to 3 numeric parameters (with cheap agents) is enough.
- **ABC in a weekend.** Sample candidate configurations (prompt variants × parameter sets), simulate each over about 3 seeds, compute the distance on pre-declared moments, keep the best ~10–20%, and report the spread of accepted configurations as an honest uncertainty band.
- **Simulated maximum likelihood** is impractical here: the LLM output distribution has no tractable likelihood and too few draws for kernel-density estimation. Note this explicitly as a deliberate omission.

### Gaps
- I did not fetch the primary texts of McFadden (1989), Pakes & Pollard (1989), Smith (1993) or Lee & Ingram (1991). Their standard roles (MSM consistency theory; indirect inference via auxiliary VAR) are well known, but no URL was verified here.
- I found no published ABM-estimation study with as few as 12 to 24 observations. The literature examples use hundreds to thousands, so no small-T benchmark exists.

## 2. Which moments/targets to match with 24 points; identification; overfitting; how many parameters

### Takeaway
With 12 training months, a reasonable rule is at most about 1 freely fitted parameter per 3–4 training observations of the target, and ideally only 3–5 effective degrees of freedom in total, including the tuner's prompt edits. Pick moments that each map to a specific parameter (levels ↔ demand level/cost; margin ↔ elasticity given N; shock response ↔ behavioural reaction; loss-on-price share ↔ price sensitivity of win rates). Over-identify (more moments than parameters) so the fit can be tested.

### Cited Findings
- Franke & Westerhoff estimate 7 parameters on 9 moments from 6,866 observations and still fix other parameters by normalisation. That is over-identification even with abundant data. — [Franke & Westerhoff](https://www.Uni-Bamberg.de/fileadmin/vwl-fiwi/Forschung/BERG/BERG78_Westerhoff.pdf)
- Moment selection in MSM is "arbitrary" and a known weakness. — [Fagiolo et al. 2017](https://www.lem.sssup.it/WPLem/files/2017-23.pdf)
- Earlier ABM estimations had 6 (Franke 2009) and 15 (Amilon 2008) parameters, on long financial series. — cited within [Lamperti et al.](https://ar5iv.arxiv.org/html/1703.10639)
- The Grazzini et al. examples estimate 1 and 9 parameters. — [EconPapers](https://econpapers.repec.org/RePEc:eee:dyncon:v:77:y:2017:i:c:p:26-47)

### Inferences (recommended target set)
- **Moment–parameter map** (each moment is matched over the 12 training months):
  1. Mean revenue level → demand level (intercept) / market size.
  2. Mean margin → elasticity, given N and cost (via the Lerner relation in Section 4).
  3. Revenue change in a window around each tariff shock, e.g. average of months t..t+2 minus average of t−3..t−1 → cost pass-through / behavioural reaction.
  4. Margin change around each shock → pass-through vs absorption.
  5. Win rate (deals won / (won+lost)) mean and its change after shocks → competitiveness of pricing.
  6. Share of losses on price, mean and post-shock change → identifies how aggressive agents' pricing is relative to rivals.
  7. Optionally, month-over-month volatility (SD of revenue growth) → noise level of agents (temperature/stochasticity).
- That gives about 7–9 moments against about 3 numeric parameters plus a handful of prompt "knobs". Keep the total tunable dimensions at 6 or fewer so the problem stays over-identified.
- **Identification warnings.**
  - Demand level and marginal cost both shift revenue. Margin separates them only if the elasticity is pinned down.
  - Elasticity and N are not separately identified from the margin alone (L = 1/(Nε)). Fix N by design and back out ε.
  - Two training shocks give two observations of a shock response, which is essentially one degree of freedom. Do not let the tuner fit shock-specific prompt clauses such as "when tariffs rise 10%, cut price 3%". That is overfitting to an event.
- **Overfitting controls for the tuner.**
  1. Freeze the moment list and weights before tuning.
  2. Cap tuner iterations, e.g. 5–10 rounds.
  3. Restrict edits to a small set of named, interpretable behavioural parameters (e.g. "price aggressiveness 1–5", "cost pass-through tendency") rather than free-text rewriting.
  4. Log every prompt version.
  5. Use leave-one-shock-out inside training: tune on shock 1 and check shock 2, then the reverse, as a cheap internal cross-validation before touching the test window.
  6. Penalise distance from the default prompt (regularisation).
- **Never let the tuner see test-window data, including the timing or size of the third tariff shock beyond what an in-world agent would know at that date.** Any leakage invalidates the held-out score.

### Gaps
- No source gives a formal parameters-per-observation rule for ABMs. The 1:3–4 heuristic above is an inference from general small-sample practice, not a cited result.

## 3. Out-of-sample validation, backtesting, natural experiments (tariff shocks), stylised facts

### Takeaway
Validate on three levels: (1) stylised-fact / qualitative checks (signs and orderings of responses); (2) the held-out 12 months scored with scale-free metrics against naive baselines; (3) the test-window tariff shock as a quasi-natural experiment, judged on direction and rough size of the response relative to the two training shocks. Report results across seeds, not one run.

### Cited Findings
- Output validation is "the process of evaluating the extent to which the outcome of a simulated model" matches real observations. Input validation covers behavioural rules, initial conditions and parameter-space exploration. The minimum publishable standard (Axtell & Epstein's levels) is "qualitative agreement with empirical macro structures." — [Fagiolo et al. 2017](https://www.lem.sssup.it/WPLem/files/2017-23.pdf)
- A stylised fact is "any possible type of measurable unconditional object". Replicating stylised facts is the baseline validation test. The usual "indirect calibration" workflow is: identify stylised facts → specify the model → validate outputs → use for policy. — [Fagiolo et al. 2017](https://www.lem.sssup.it/WPLem/files/2017-23.pdf)
- Werker–Brenner calibration and "history-friendly" modelling (Malerba et al. 1999) are alternative validation strategies. History-friendly modelling checks whether a model reproduces a specific industry's history. — [Fagiolo et al. 2017](https://www.lem.sssup.it/WPLem/files/2017-23.pdf); see also [Windrum, Fagiolo & Moneta 2007, JASSS 10(2)8](https://jasss.soc.surrey.ac.uk/10/2/8.html)
- For LLM simulations specifically, the recommendations are: preregister predictions, test on data after the model's training cutoff, and report performance on the hard-to-predict items. — [Anthis et al. 2025, arXiv 2504.02234](https://arxiv.org/html/2504.02234v1)

### Inferences
- **The tariff shock in the test window is the key validation event.**
  - Pre-register, before running the test window, the predicted sign and rough magnitude of the change in revenue, margin, win rate and loss-on-price share over months t..t+3.
  - Score sign accuracy (0–4 series correct) and the magnitude ratio of simulated to actual change.
  - This is a "history-friendly" out-of-sample test and is more persuasive to judges than raw RMSE.
- **Backtesting protocol.** Run the frozen calibrated model from month 13 to month 24, conditioning only on information available in-world: the tariff is announced when it really was. Use 2 variants:
  - (a) Free-running: the simulated state carries forward.
  - (b) One-step-ahead / rolling-origin: reset to the actual state each month. This isolates decision quality from compounding drift.
- **Stylised-fact checklist (cheap, qualitative).**
  1. A tariff on inputs raises price and lowers margin in the short run.
  2. Higher loss-on-price share accompanies a falling win rate.
  3. Equilibrium margin is roughly consistent with 1/(Nε).
  4. Symmetric firms end up with similar shares (no spurious dominance).
- **Leakage risk.** The LLM may know the real firm or the tariff events from pretraining, which is a memorisation risk (Section 5). Anonymise the firm and the dates in prompts.

### Gaps
- No ABM paper was found that uses exactly one held-out policy shock as a validation test with such short data, so the protocol above is adapted, not copied.

## 4. Calibrating Cournot from margins (Lerner index, given N); merger-simulation practice

### Takeaway
In symmetric Cournot with N firms and constant marginal cost, the firm FOC gives the Lerner index L = (P − MC)/P = s/ε = 1/(N·ε). So ε = 1/(N·L). Given observed price/revenue, the margin and an assumed N, back out ε and MC = P(1 − L). Then set the demand intercept so that equilibrium output reproduces observed revenue. This is exactly how merger simulation calibrates. Use the *economic* price-cost margin (variable/contribution margin), not an accounting margin that includes fixed costs.

### Cited Findings
- The R `antitrust` package (used for merger simulation) gives the Cournot plant FOC: p_j + Σ q_j ∂p_j/∂q_j − ∂c/∂q = 0. It states the single-product relation "ε = s_i/m_i" linking elasticity, share and margin. It calibrates cost parameters from "observed costs (implied by predicted margins and prices)", with linear (p = b + a·Q) or log-linear demand options. — [antitrust package reference vignette](https://stat.ethz.ch/CRAN/web/packages/antitrust/vignettes/Reference.html)
- Teaching material on "Merger Simulation: Cournot with Linear Demand" follows the same calibrate-then-simulate logic. — [U Toronto ECO410 slides](https://www.economics.utoronto.ca/murdockj/eco410/workshop_01_slides.pdf)

### Inferences (concrete recipe)
- **Inputs.** Monthly average price P, or revenue R with quantity proxied by deal count × average deal size; margin m (choose contribution margin); N fixed by design.
- **Steps.**
  1. L = m. Market elasticity at the observed point: ε = 1/(N·m). Example: N = 5, m = 0.20 gives ε = 1.0. N = 4, m = 0.10 gives ε = 2.5.
  2. MC = P(1 − m).
  3. With linear inverse demand P = a − bQ, point elasticity ε = P/(bQ). So b = P/(εQ) and a = P + bQ. Here Q = N·q and q = firm quantity.
  4. Tariff shock: MC' = MC × (1 + τ·input share), giving new equilibrium P' = (a + N·MC')/(N + 1) under linear demand. The cost pass-through rate in symmetric linear Cournot is N/(N + 1). Compare this with the observed price response in the two training shocks to check the demand curvature assumption: log-linear (constant elasticity) demand implies a pass-through above 1 when ε > 1/N.
- **Margin sanity check.** If the observed margin implies ε < 1/N, i.e. N·m > 1, the margin is too high for Cournot with that N. Either N is too large, the margin is an accounting margin, or firms are differentiated. Flag this rather than forcing it.
- **Fixing the numbers.** These three numeric parameters are then fixed (or allowed only a narrow band). The LLM tuner adjusts only behavioural deviations from Nash (e.g. aggressiveness), which keeps identification clean.

### Gaps
- I did not retrieve Werden & Froeb's original merger-simulation papers directly. The antitrust package (whose authors include Werden-Froeb-tradition practitioners) is used here as the implementation reference.
- The pass-through formulas above are standard textbook Cournot results derived here, not taken from a fetched source.

## 5. Calibrating/tuning LLM agents: prompt optimisation, stochasticity, seeds, validity evidence and critiques

### Takeaway
Treat the tuner as a black-box optimiser in the OPRO style, with the LLM proposing prompt edits scored by the moment distance. Because outputs vary across runs even at temperature 0, every candidate prompt must be evaluated over several seeds: at least 3, preferably 5+ for the final model. Report min–max or interquartile bands. The evidence that LLM agents reproduce human or market behaviour is mixed: they are good at directional or average effects, poor at heterogeneity, and very sensitive to prompt wording. So validate on behaviour (signs and responses), not on face plausibility.

### Cited Findings
- **Homo silicus (Horton; also Filippas & Manning).** LLMs act as implicit models of humans. They can be given endowments, information and preferences, and their most immediate use is "to pilot experiments in silico". Off-the-shelf agents without personas predicted human dictator-game choices poorly. There is a memorisation risk ("regurgitate problematic and memorized results"), and "results from AI experiments will still require empirical confirmation." — [Horton et al., arXiv 2301.07543](https://arxiv.org/html/2301.07543v2); [NBER w31122](https://www.nber.org/papers/w31122)
- **"Silicon samples."** Argyle et al. (2023, *Political Analysis*) condition GPT-3 on demographic backstories to reproduce subgroup survey distributions ("algorithmic fidelity"). — [Argyle et al., Cambridge PDF](https://www.cambridge.org/core/services/aop-cambridge-core/content/view/035D7C8A55B237942FB6DBAD7CAA4E49/S1047198723000025a.pdf/out-of-one-many-using-language-models-to-simulate-human-samples.pdf); [arXiv 2209.06899](https://arxiv.org/abs/2209.06899)
- **Turing experiments.** Aher, Arriaga & Kalai (ICML 2023) replicate classic human-subject studies by simulating many participants. — [arXiv 2208.10264](https://arxiv.org/abs/2208.10264v5); [Microsoft Research](https://www.microsoft.com/en-us/research/publication/using-large-language-models-to-simulate-multiple-humans-and-replicate-human-subject-studies/)
- **Critiques (Anthis et al. 2025).** They identify five challenges: diversity, bias, sycophancy, alienness and generalisation.
  - LLMs in the 11–20 game almost always chose 19 or 20, while humans had a median of 17.
  - Opinion distributions are narrower than human ones (Bisbee et al.).
  - Trait correlations are larger than in humans (Petrov et al.).
  - There is good replication of broad patterns but poor item-level fidelity.
  - On the positive side, GPT-4 predicted about 91% of the variation in average treatment effects across 70 preregistered experiments, versus 84% for laypeople (Hewitt et al. 2024).
  - Recommendations: raise temperature when outputs lack variety, use the expert-forecaster framing, preregister, and test on post-cutoff data.
  - — [Anthis et al., arXiv 2504.02234](https://arxiv.org/html/2504.02234v1)
- **Pricing agents are prompt-sensitive (Fish, Gonczarowski & Shorrer).**
  - Setup: GPT-4 agents in a repeated Bertrand duopoly, 300 periods, with 21 runs per prompt. Prices are supracompetitive, and with the "long-run profit" prefix they approach monopoly levels.
  - Changing a prompt prefix (long-run profit vs undercutting) shifted prices significantly (p < 0.00001).
  - Agents show reward-punishment strategies: own-lag price coefficient 0.484 vs 0.280 across prompts.
  - — [Fish et al., arXiv 2404.00806](https://arxiv.org/pdf/2404.00806)
- **Non-determinism at "deterministic" settings.** Five LLMs at temperature 0 with a fixed seed, each run 10 times, showed accuracy variation "up to 15%" across runs and a best-to-worst gap of up to 70%. No model was fully repeatable, and the score distributions were non-normal. The authors recommend reporting min–max across runs. Errors compound: four 95%-stable steps give about 81% overall stability. — [Atil et al., arXiv 2408.04667](https://arxiv.org/html/2408.04667v5)
- **OPRO.** In "Large Language Models as Optimizers", an LLM iteratively proposes new prompts given past prompts and their scores. This is the template for an LLM tuner. — [Yang et al., arXiv 2309.03409 (ICLR 2024)](https://arxiv.org/abs/2309.03409)

### Inferences (practical recommendations)
- **Seeds.**
  - Score each tuner candidate as the mean distance over 3 seeds, with temperature fixed (e.g. 0.7, not 0, so seed variance is real and measurable).
  - Run the final frozen model over 5–10 seeds on the test window and report median plus a min–max/IQR band.
  - Any accepted improvement should exceed the seed-to-seed spread. Otherwise it is noise-chasing, the LLM analogue of overfitting.
- **Compounding.** Multiple departments × 12 months means many sequential calls. Expect run-to-run divergence to grow over the horizon (cf. the 81% compounding example). Use structured outputs (JSON with numeric fields) and robust parsers to cut variance from format failures.
- **Prompt sensitivity.** Prompt sensitivity is a feature for calibration: the prompt is the parameter. It is also a validity threat, since small wording changes move equilibrium prices a lot (Fish et al.). Report a sensitivity test: perturb the final prompt wording (paraphrase) and show test-window metrics stay within the seed band.
- **Cournot baseline.** LLM agents tend toward supracompetitive or collusive outcomes (Fish et al.). Benchmark the simulated margin against the Cournot-Nash margin 1/(Nε). If the agents sit well above it, they are colluding, which may or may not match the real data.
- **Memorisation.** Anonymise the firm, sector and dates so the LLM cannot recall the real outcome of the third tariff shock (Horton's memorisation warning; Anthis et al.'s post-cutoff recommendation).
- **Constrained tuner.** Structure the tuner like OPRO but constrained: it sees the moment-distance history and proposes edits to a fixed set of named knobs. Keep a held-out shock in training (leave-one-shock-out) as its validation score.

### Gaps
- I found no published study that determines a required number of seeds for LLM agent-based market simulations. The 3/5–10 numbers are inferred from the variance evidence above.
- I did not find studies calibrating LLM agents to firm-level accounting time series. Existing validation work targets survey and experimental human data, or stylised oligopoly games.

## 6. Accuracy metrics for time-series fit and naive baselines

### Takeaway
Score the 12 held-out months with a scale-free metric relative to naive baselines: MASE, or Theil's U2, computed per series. Add directional accuracy (sign of month-over-month change) and shock-response sign accuracy. Avoid using MAPE alone, especially for series near zero such as deals lost or loss-on-price share. A simulation that cannot beat "last value carried forward" on MASE (MASE ≥ 1) adds no forecasting value.

### Cited Findings
- MASE is the forecast MAE divided by the in-sample MAE of the one-step naive forecast (F_t = Y_{t−1}). A seasonal-naive version uses F_t = Y_{t−m}. It is never infinite or undefined (unless all history is constant), it is symmetric and scale-free, and it suits intermittent or near-zero data where MAPE breaks. MASE < 1 means the forecast beats the naive benchmark. — [Wikipedia: MASE](https://en.wikipedia.org/wiki/Mean_absolute_scaled_error), based on [Hyndman & Koehler 2006, IJF](https://www.doi.org/10.1016/J.IJFORECAST.2006.03.001)

### Inferences
- **Baselines to beat on the test window, per series:**
  1. Naive: last training value carried forward.
  2. Training-window mean.
  3. Drift / linear trend.
  4. For the shock, a "naive event" baseline that applies the average training-shock response to the third shock.
  Beating baseline 4 is the strongest claim the model can make.
- **Metric set:**
  - RMSE, in levels, for interpretability.
  - MASE, scaled by the naive MAE over the 12 training months, for comparability across the 5 series.
  - Theil's U2 = RMSE(model) / RMSE(naive), with < 1 better than naive. This is not separately source-verified here but is standard.
  - Directional accuracy: % of months where the sign of the change matches.
  - Shock sign/magnitude accuracy.
  Aggregate with an equally weighted mean of per-series MASE.
- **Bounded series.** For win rate and loss-on-price share (proportions), use absolute percentage-point error rather than MAPE.
- **Small test set.** With 12 test points and 5–10 seeds, metric differences between configurations under about 10–20% are unlikely to be meaningful. A Diebold–Mariano-style test has little power at T = 12, so report seed bands instead of significance claims.
- **Pre-registration.** Freeze the metric and baselines before seeing test results, and publish both the free-running and one-step-ahead scores.

### Gaps
- I did not fetch a primary source for Theil's U or directional-accuracy definitions. They are standard but unverified here.
- No source found on small-sample power for forecast comparison at T = 12.
