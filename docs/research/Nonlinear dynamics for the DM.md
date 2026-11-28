# Let state, not prompts, bend the prices

**Make the dungeon master (DM) dynamic by letting the simulation's state move the prices, odds and event hazards in code, and by letting the LLM adjust only inside logged, bounded bands. Do not let the LLM write new numbers freely.** Every nonlinearity below is a named state variable with one update equation, a parameter record that carries its source, and a monthly log line. The LLM's room to move is a price multiplier from a fixed menu, clipped to a band. The band is ±ln 3 (0.33x–3x) for novel moves and narrows to about 0.6x–1.7x once the precedent book holds similar rulings. Even a maximal ruling shifts the success score by only ±1.1 logits, against a noise standard deviation (SD) of 1.81. The strongest evidence supports five mechanisms: state-dependent event hazards (credit distress, anti-dumping, trade retaliation, Bloom's uncertainty regime), sunk and asymmetric US-presence costs (hysteresis), convex capacity cost, a financing wedge with distress, and lumpy capacity. The six planned ideas are sound if they are built as one system, in this order: the band with the precedent book, then the event pool, then state-dependent prices, story assets and rival chains last. The biggest risk is double counting, not instability. The CES Bertrand-Nash solver already produces business stealing, price responses and share shifts, and the current cost curve mc = c(1 + κu¹⁰) is already convex. A "rival matches the price cut" chain or a Red Queen erosion term would count these twice. Labels used throughout: **[S]** sourced and checked in this project, **[S-dir]** only the direction is sourced, **[U]** a literature lead not checked here, **[D]** a design value we chose.

## Brief

The current DM prices moves against a code yardstick: list prices per input, a difficulty ladder, the score z = ln(min(c, 4)) + m − d + ε, and the allotment V = min(A·p, u·B). This works, but every price is a constant and nothing happens unless a firm moves. The changes proposed here make three things depend on state. **Prices** depend on experience, crowding and the depth of the R&D frontier. **Odds** depend on disruption, distress and assets. **The world** acts on its own, through outside events drawn from a sourced pool with state-dependent hazards and through chains in which one firm's misfortune becomes a rival's opportunity. The LLM gains a bounded voice in pricing and keeps its free voice in narration. Code still owns the dice, the money and the market prices.

| Mechanism | Verdict | Evidence | Build tier |
|---|---|---|---|
| (1) LLM price multiplier in a band | Build | Cost-dispersion data strong [S]; the combination rule is ours [D] | 1 |
| (2) Precedent book | Build together with (1) | CBR and legal theory [U/S-dir]; LLM consistency gain [S] | 1 |
| (5) Event pool with sourced hazards | Build | Distress, anti-dumping (AD), retaliation, uncertainty: strong [S]; others [D] | 1 |
| Convex utilisation | Recalibrate the existing term only | Strong [S] | 1 |
| Financing wedge and distress | Build once debt exists | Strong costs [S]; spiral elasticity [D] | 2 |
| Real options: sunk US presence | Build as asymmetric pricing | Strong [S] | 2 |
| (4) Learning curves, R&D frontier, crowding | Build | Forgetting and research decline [S]; progress ratio [U]; crowding γ [D] | 2 |
| Lumpy capacity menu | Build with the capacity-lag fix | Moments [S] | 2 |
| (3) Story assets | Build 3 types first | Hazards and shocks [S]; durations [D] | 3 |
| (6) Rival chains | Conditional notices plus small excitations only | Direction [S-dir]; sizes [D] | 3 |
| Disruption stock and momentum | Build late, as a brake | Direction [S-dir] | 3 |
| Absorptive capacity | Already in modifier θ_K; add spillover only | Withdrawn meta-analysis | Skip as a new term |
| Installed base and switching costs | Wait for sources | None verified | Skip for now |
| Red Queen erosion | Skip: CES already does it | Qualitative [S] | Skip |

## Every nonlinearity is a logged state variable with a labelled parameter

A dynamic DM is auditable only if its dynamics are not hidden in prompts. Four rules make the rest of this report implementable.

**First, one registry for all parameters.** A file `sim/params.yaml` holds, for each parameter, `{value, range, label: S|S-dir|U|D, source_url, monthly_conversion, note}`. A unit test fails if any mechanism reads a parameter that has no label. Annual rates convert to monthly ones as ρ_m = (1 − r_a)^(1/12) and p_m = 1 − (1 − p_a)^(1/12).

**Second, one pure function per mechanism.** Each mechanism is `state_{t+1} = f(state_t, moves_t, draws_t; θ)` and writes a log row `{firm, month, mechanism, state_before, state_after, contribution_to_input (log units), draw_seed, p, outcome}`. Every change in price, odds or share then decomposes into named parts, much as the existing `impact_preview` does for profit.

**Third, compose multipliers in log space under one cap.** Several mechanisms push on the same input (appeal, marginal cost, access): assets, reputation, disruption, learning. Their log contributions add up, and the sum per input is clipped to [ln 0.5, ln 2]. This matches the existing validator's multiplier clip of 0.5–2.0 [D]. The log records when the cap binds. A binding cap is the first sign of double counting or a runaway loop.

**Fourth, a CES exclusion list.** The Bertrand-Nash solver already re-optimises every firm's price each month. Through CES choice probabilities it already moves share toward the better-value firm. No DM mechanism may therefore add (a) a rival's price response to a price change, (b) a business-stealing penalty on rivals when one firm improves appeal, or (c) a share redistribution that the customer-base stock and the CES already produce. The notes on crowding make the same point explicitly ([NBER w23782](https://www.nber.org/papers/w23782) context, inference).

## Idea 1: the LLM prices in ratio space, inside a band sized by cost-dispersion data

**Form.** The rater, the stronger model that already rates difficulty, also returns a price multiplier m_LLM on the list price of each funded input. It picks m_LLM from the menu {0.33, 0.5, 0.7, 1, 1.4, 2, 3}. It also returns a follow-or-distinguish decision against retrieved precedents (idea 2) and a one-line reason that names a feature of the move. Code combines and clips:

```
ℓ        = w_L·ln m_LLM + w_P·ln m_prec            (remaining weight on 0 = yardstick)
m_final  = exp( h·tanh(ℓ / h) )                    soft clip, h = band half-width in logs
p_eff    = p_list · m_final ;  L = A·p_eff / u_d ;  c = Budget / L ;  V = min(A·p_eff, u_d·Budget)
weights  novel: w_L 0.7, w_P 0 | followed precedent: 0.3, 0.6 | distinguished: 0.6, 0.2   [D]
bands h  novel ln 3 (0.33–3x) | ≥3 close precedents ln 1.7 (0.6–1.7x) | routine: m = 1    [D, sized by S]
```

**Why these widths.** Flyvbjerg's reference-class uplifts give P80/P50 cost ratios of 1.15 for roads (P50 +15%, P80 +32%), 1.27 for fixed links and 1.12 for rail ([Flyvbjerg 2006](https://arxiv.org/pdf/1302.3642)) [S]. Nuclear projects have P50 +67% and P80 +202% ([Budzier et al. 2018](https://export.arxiv.org/pdf/1901.11123)) [S], and IT overruns follow a power law ([Flyvbjerg et al. 2022](https://arxiv.org/abs/2210.01573)) [S]. Read as lognormal with σ = ln(P80/P50)/0.842, these give σ ≈ 0.16 for roads and ≈ 0.70 for nuclear (our calculation). A ±ln 3 band read as P10–P90 implies σ ≈ 0.86. That fits a mixed class of "any strategic move" that includes novel, IT-like and R&D-like moves. The precedented band of 0.6x–1.7x implies σ ≈ 0.41. Overruns are right-skewed (96% of nuclear projects overran [S]), so an asymmetric band of [0.5, 3] is a defensible option [D]. With it, "harder than the formula thinks" is easier for the LLM to say than "cheap".

**Why ratio space and blind pricing.** LLMs anchor on prompt numbers in 22–61% of questions across 11 models. Reasoning models anchor least (22–25%) but still anchor. Prompt fixes such as chain-of-thought, reflection and "ignore the hint" did not remove the effect, and some made it worse (34.7% to 50.5% with knowledge enhancement) ([arXiv 2505.15392](https://arxiv.org/html/2505.15392v2); [Lou & Sun](https://arxiv.org/abs/2412.06593)) [S]. So the firm's budget is withheld from the rater, as the current design already does, and the yardstick is the only intended anchor. A menu of ratios keeps the answer scale-free and auditable.

**What it buys and costs.** Even a maximal in-band ruling moves z by at most ±1.1 logits, so it shifts a 50% chance to 25% or 75%. The logistic noise has SD π/√3 ≈ 1.81. The LLM matters, but cannot decide a move alone.

**One rule against double counting inside the rater.** Difficulty d expresses the uncertainty of success; m expresses the cost of the effect. A rater that thinks a move is "hard" will tend to say so twice, once as a higher rung and once as a higher multiplier. Code therefore caps the joint shift from the anchor baseline at |ln m_final| + |d − d_baseline| ≤ 1.5 logits [D] and logs how often the cap binds.

**Audit.** Track these per move type and month. The clip rate (|ℓ| > 0.9h) should stay below 10%; a persistent one-sided clip means the yardstick is wrong for that type, and the fix is a recalibrated yardstick in code, not a wider band. Raise a drift alarm if the median |ln m_LLM| exceeds 0.2. The correlation of m_LLM with the hidden budget should be about 0. Paraphrase invariance means three wordings of one move get the same rung and multipliers within ±0.2 in logs. Win-rate disparity across firm LLMs catches a DM that favours a writing style. All are [D] thresholds.

## Idea 2: a precedent book turns rulings into a depreciating, reviewable case law

**Form.** The book follows the case-based-reasoning cycle: retrieve, reuse, revise, retain ([Aamodt & Plaza 1994](https://doi.org/10.3233/AIC-1994-7104)) [U]. Each record holds `{move_text, canonical_type, signed effect vector (yardstick units), firm context (size, cash, stock ratios), list price, m_LLM, m_final, rung, holding (reason), outcome, model_hash, month, status: active|superseded|overruled}`. Retrieval runs in three passes. A hard filter keeps the same canonical type and the same sign pattern of affected inputs. Embedding similarity on the paraphrase ranks what remains. A re-rank by distance on the numeric effect vector then handles scale. The rater sees the top 3–5, including at least one cheaper and one dearer precedent. That follows the finding that hints "from comprehensive angles" were what reduced anchoring ([Lou & Sun](https://arxiv.org/abs/2412.06593)) [S].

```
follow       : |ln m_LLM − ln m_prec| ≤ 0.22 (±25%)                                [D]
distinguish  : must name a feature from a closed list (scale, region, novelty, firm stock, timing); logged
m_prec       = Σ_j s_j·a_j·ln m_j / Σ_j s_j·a_j ;  s_j = similarity, a_j = 0.5^(age_j / 24 months)   [D]
band width   : h = ln 3 with 0 close precedents → ln 1.7 with ≥ 3 (similarity > threshold)            [D]
retain       : a ruling enters the book only after a blind re-price (10% sample) agrees within 0.22   [D]
review       : overruling only in a scheduled review every 12 game months, never ad hoc                [D]
```

**Grounding.** Few-shot examples in the judge prompt raised GPT-4's position consistency from 65% to 77.5% ([Zheng et al. 2023](https://arxiv.org/html/2306.05685v4)) [S]. Retrieved precedents in context improved LLM legal-judgment prediction ([Wu et al. 2023](https://arxiv.org/abs/2310.09241)) [S-dir; no figures in the abstract]. Landes and Posner treat precedent as a capital stock that depreciates as it becomes obsolete ([Landes & Posner 1976](https://ideas.repec.org/a/ucp/jlawec/v19y1976i2p249-307.html)) [S-dir]. That supports age weights and scheduled review over permanent lock-in. Their depreciation rate was not extracted, so the 24-month half-life is [D]. The tabletop argument is practical: "rules should not surprise players", and on-the-fly house rules must be tracked or they turn inconsistent ([The Alexandrian](https://thealexandrian.net/wordpress/3924/roleplaying-games/rules-vs-rulings)) [S]. The precedent book is that house-rule log, kept automatically.

**Relation to the existing anchors.** The 20–30 human-levelled moves in `anchors.json` become the frozen "constitutional" set. They are never overruled, and they serve as the drift probe.

**Audit.** Re-price the constitutional set blind on every model or prompt change, and alarm if the median |log deviation| exceeds 0.2 or more than 20% of probes change rung. Run a CUSUM on the signed mean ln m per type to catch creeping inflation. Track the follow rate and the distinguish-reason frequencies. Precedents compound errors, because a bad early ruling that gets followed propagates. The retain-after-blind-check step is the main guard [D]. There is no published study of an LLM judge with a self-written, growing precedent memory, so drift behaviour has to be measured, not assumed.

## Idea 5: outside events come from a written pool whose hazards read the state

**Form.** Every pool entry is a row `{event_id, cause, p0 (monthly), hazard: logit p = logit p0 + Σ β_k (x_k − x̄_k), covariates, size distribution, affected inputs/stocks, duration/decay, parent links, source, label}`. Each month code draws one seeded uniform per (event, firm) and logs p, the draw and the outcome. Events that fire are facts: they enter every scenario as read-only state, and the narrator explains them. Separately, the die check's required "outside driver" scenario must pick its driver from the pool's top-hazard entries for that firm, and its code prior is scaled by that hazard. The LLM cannot invent events outside the pool at runtime. Between runs it may propose new rows, which a human accepts only with a source or a [D] label. This keeps the world surprising for the players and traceable for the auditor.

| Event | Hazard form and parameters | Size and duration | Label |
|---|---|---|---|
| Credit distress / default | logit p = a + 3.36·TL/TA − 2.40·Cash/TA − 29.7·NI/TA_avg; a set so a reference firm gets the base rate of 0.095%/month (1,614 failures in 1.7M firm-months) ([CHS 2008](https://www.nber.org/papers/w12362.pdf)) | Tiered: covenant breach / credit-line cut (p0 0.5–1%/mo), distress, exit (≈0.1%/mo) | Coefficients and base rate [S]; tiers [D]; market variables dropped, so the coefficients are mis-specified; check CHS's income period before use [U] |
| US AD/CVD petition against the EU firm | logit p0 = 0.2–0.5%/mo per product line; β so that a 1-SD dollar appreciation multiplies the odds ×1.33 and a 1-SD drop in GDP growth ×1.23 (Knetter-Prusa via [USITC WP 2018-10-A](https://www.usitc.gov/publications/332/working_papers/ecwp-18-10-antidumping.html)); plus import-share growth and undercutting | Duty 10–100% ad valorem as a tariff wedge, after a 6–12 month lag | Covariate effects [S]; p0, duty, lag [D] |
| Retaliation cascade | After a US tariff hike on the EU, an EU counter-measure follows with a median lag of 81–100 days; about 10% of temporary trade barriers are retaliatory; 58%/yr chance of a new barrier for the largest users ([Furceri et al. CEPR DP17853](https://repec.cepr.org/repec/cpr/ceprdp/DP17853.pdf)) | Hits rivals only if they export to the EU | Lags and rates [S]; conditional probability [D] |
| Tariff regime | Markov chain over {baseline, +10pp, +25pp, rollback}; 2–6 major announcements a year in the current regime ([USITC 2018 summary](https://usitc.gov/node/41823), inference) | Tariff wedge in the CES price | Transitions [D] |
| Uncertainty regime | Two-state: σ_H = 2σ_L, half-life about 2 months (monthly persistence 0.71), one shock about every 36 months (p ≈ 0.028/mo) ([Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)) | Widens the tariff and FX variance; widens inaction bands | [S] |
| Supply disruption | p0 0.5–1%/mo; odds ×2 when utilisation > 0.9 | Capacity −10–40% for 1–6 months, unit cost +5–15%. Scale so the value loss ≈ the announcement effect of −7.2% (−40% over 3 years; volatility +13.5%) ([Hendricks & Singhal](https://questrompublish.bu.edu/ren/Seminar/Vinod%20Singhal/hendricks-singhal%20glitches%20long-term%20stock1.pdf)) | Size [S]; frequency and covariate [D] |
| Key-customer loss | logit p0 = 0.3–0.8%/mo per major account, plus relative price, delivery-failure flag and relative knowledge | Customer-base hit; churned customers re-allocate through the CES | [D] (no B2B source) |
| Entry of a 4th variety | λ = λ0·exp(θ(margin − m*))·1[growth > 0], λ0 = 0.1–0.4%/mo, θ so +10pp margin ≈ ×3 | Entrant share 2–10%, exit hazard 8–10%/yr, consistent with 5–10%/yr entry rates and < 50% surviving 7 years ([Producer Dynamics, NBER](https://www.nber.org/chapters/c0479.pdf)) | Survival [S]; λ0, θ [D] |
| Antitrust scrutiny | Conduct-based: p0 0.1–0.3%/mo, raised by > 6 months of prices above the Nash benchmark or by any merger move (p ≈ 1 for review). Cartel cases are counter-cyclical with a lag of about 2 years ([Ghosal](https://ftp.zew.de/pub/zew-docs/veranstaltungen/rnic/papers/VivekGhosal.pdf)) | Fine or remedy | [D]; no firm-level hazard exists |
| FX | EUR/USD log random walk, monthly σ 2.5–3% plus jumps of ±5–10% at 0.5–1 per year | Margin compression through euro costs; feeds the AD hazard | [U] for σ; jumps [D] |

**Calibration sanity check.** Summed base hazards come to about 3–4% per firm-month across the firm-level rows, or roughly one material event per firm every 2–3 years. That is busy but not chaotic. A 120-month mock run with 100 seeds should confirm it before any LLM is involved.

**Audit.** For every fired event, log its baseline share against the covariate contributions (β_k(x_k − x̄_k)), so "why did the AD petition fire?" has a numeric answer. Use smooth logits, not thresholds, so players cannot sit just under a trigger.

## Idea 4: prices fall with experience, rise with the frontier, and rise when rivals compete for the same scarce input

**Learning on repeated move types.** Wright's law on a stock that is forgotten over time:

```
p_k,t = p_k0 · (1 + E_k,t / E*)^(−b) ,   E_k,t+1 = λ·E_k,t + 1[own move k] + σ_s·Σ_rivals 1[rival move k]
b = 0.32 (progress ratio 0.80) for production moves; b = 0.15–0.23 (PR 0.85–0.90) for organisational moves   [U → D]
λ = 0.95 per month (≈ 46%/yr depreciation)                                                                    [S-dir → D]
σ_s = 0 for proprietary process moves; 0.2–0.3 for imitable practice                                           [D]
floor: c_t = c_floor + (c_0 − c_floor)(E_t / E_0)^(−b) for marginal cost; p_k never below 0.5·p_k0             [D]
```

Benkard's L-1011 data reject plain cumulative-output learning and "strongly support organizational forgetting", with partial carry-over across generations ([Benkard 2000, NBER w7127](https://www.nber.org/papers/w7127)) [S, qualitative]. Wright's and Moore's laws forecast about equally well across many technologies ([Nagy et al. 2013](https://arxiv.org/abs/1207.1463)) [S-dir]. The 80% progress ratio and λ ≈ 0.95 are standard values in that literature (Dutton & Thomas; Argote & Epple) that were not checked here, so they are [D] defaults. The (1 + E/E*) form keeps the first use finite.

**Diminishing returns are a separate term.** Learning makes a repeated move cheaper. Diminishing returns make each repetition worth less. Successive cost programmes remove a fraction φ = 0.1–0.3 of the remaining gap to a technical floor: c_{t+1} = c_floor + (1 − φ)(c_t − c_floor) [D]. Log both terms. The designer can then see whether "price per unit of effect" rises or falls.

**The R&D frontier gets harder.** US research productivity falls about 5.3% a year. Moore's law research productivity falls 6.8% a year, and crop yields 4–6% ([Bloom, Jones, Van Reenen & Webb 2020, NBER](https://www.nber.org/index%2ephp/digest/nov17/bang-rd-buck-long-steady-decline)) [S]. A calendar drift of 0.9955 per month would raise R&D prices 1.7x over a 120-month run whatever the firms do. So tie the drift to the sim's own frontier instead: the R&D list price is multiplied by (1 + Z_t/Z*)^β, where Z is cumulative R&D successes by all firms, and β is set so the multiplier rises about 5% a year at the sim's typical success rate [S-anchored D].

**Crowding.** Two cases, kept apart so that nothing is counted twice:

```
same prize (one OEM account, one distributor)  → existing Tullock sharing e_i/Σe_j (no surcharge)
same scarce input (engineers, a supplier slot) → p_k = p_k0·(1 + γ·N_k^−i), N = rivals doing k this or last month, γ = 0.2–0.5   [D]
within-month R&D race on one frontier          → P(i first) = h_i/Σh · (1 − e^(−Σh))                                            [form: Loury, U]
```

Two equal racers with a stand-alone hazard of 0.10 each win first with probability 0.091, not 0.095. Duplication is real but modest. No peer-reviewed estimate of γ exists, so it stays [D].

**Audit.** Store E_k, Z and N per firm and month. Decompose every price into its base, own-experience, spillover, frontier and crowding factors, in log units.

## Idea 3: story assets are small records with a strength, a decay and a sourced hazard

**Form.** Each asset is a record `{type, owner, start_t, strength s, decay ρ_m, effect_on ∈ {c, a, K, A, F}, effect_size e, hazards, source_ids}`. The effective input is x = x_base·exp(Σ_i ln(1 + e_i·s_i,t)), with s_{t+1} = ρ·s_t, under the global cap per input. Assets are created only by funded moves that succeed, or by fired events. The narrator may name them ("the Ohio assembly partner"), but code holds their numbers.

| Asset | Parameters | Label |
|---|---|---|
| Alliance | p(success) 0.50 without, 0.63 with an "alliance capability" asset. The announcement abnormal return is 0.18% vs 1.35% ([Kale, Dyer & Singh 2002](https://scholarsarchive.byu.edu/facpub/9229)). On success: access +10–20% in the partner's region (a US partner is the natural tariff hedge) or cost −2–5%. Dissolution hazard 1%/month (≈ 45% within 5 years) | Success [S]; effect sizes, dissolution [D] |
| Patent | Value lognormal with median = mean/10, so σ = √(2 ln 10) ≈ 2.15. The mode is "a few thousand euros" ([PatVal-EU, CEPR DP6848](https://www.cepr.org/publications/dp6848)). The effect is a wedge on rivals' cost of matching appeal, not on own cost. Decay ρ_m ≈ 0.976 (≈ 25%/yr) | Skew [S]; σ derived; decay [U → D] |
| Litigation as defendant | λ_m = 2.2 suits per $bn of R&D per year ÷ 12 for large firms (12.3 for firms under 500 employees). R&D elasticity ≈ 0.25 ([Bessen & Meurer](https://www.zew.de/fileadmin/FTP/veranstaltungen/inno_patenting_conf/BessenMeurer.PDF)). At Vireon's ≈ EUR 16M/yr of R&D this gives λ_m ≈ 0.003. 95% settle ([Lanjouw & Schankerman, NAS ch. 7](https://www.nationalacademies.org/read/10770/chapter/7)). A filing destroys 2–3% of joint value. Foreign owners are sued less (4.2 vs 10.4 per 1,000 patents for listed domestic firms) | Hazards [S]; settlement cost 1–3 months of product margin, value split [D] |
| Recall / reputation shock | Appeal −30% in the affected category. Spillover −25% to rivals only for category-level scares ([Freedman, Kearney & Lederman, NBER](https://www.nber.org/papers/w15183)). Recovery appeal_t = a_base(1 − s·ρ^(t−t0)), half-life 6–12 months (ρ_m 0.89–0.94) | Sizes [S, consumer toys]; decay, B2B transfer [D] |
| Contract / certification (e.g. ATEX, API 675) | Access gate or lock-in on a customer segment; lapses without upkeep | [D]; no sources found |

**Audit.** Log each asset's monthly contribution to each input. Any appeal or cost change can then be attributed, for example "−1.8% appeal from recall R3, month 4 of recovery". Over a long run, compare litigation and recall counts against the expected hazards. Event counts give a cheap calibration test.

## Idea 6: rival chains are opportunities and small excitations, never moves made for rivals

**What the evidence says.** Rivals respond more often to tactical, easily reversed actions than to strategic ones. A rival that depends more on the attacked market responds more often but more slowly ([Chen & MacMillan 1992](https://ideas.repec.org/a/inm/ormnsc/v38y1992i3p439-455.html)) [S-dir]. Of incumbents facing a new competitor, 90% reacted; among those, 27% cut price and 82% changed products. Faster reaction helped perceived defence (β = 0.121), broader reaction hurt (β = −0.228), and price cuts did not help ([Gatignon, Robertson & Fein 1995](https://repository.upenn.edu/server/api/core/bitstreams/3c4288db-a08d-4b8b-861c-0dc2e5ad4913/content)) [S]. Highly leveraged airlines start price wars, and firms join in proportion to their exposure to the initiator ([Busse 2002](https://ideas.repec.org/a/rje/randje/v33y2002isummerp298-318.html)) [S-dir]. Multimarket contact raises fares 3–8% ([Ciliberto & Williams](https://mpra.ub.uni-muenchen.de/24888/1/MPRA_paper_24888.pdf)) [S]. Default clustering includes real contagion beyond common factors ([Azizpour, Giesecke & Schwenkler 2018](https://econpapers.repec.org/RePEc:eee:jfinec:v:129:y:2018:i:1:p:154-183)) [S-dir].

**What this sim must not do.** Price responses are already Nash: the solver re-prices all three firms every month. Non-price responses belong to the rival firm LLMs, who choose and pay for their own moves, as the current design requires. So a DM chain has only three legitimate outputs.

```
(a) conditional notice to rival j when event e hits firm i: {parent_event_id, opportunity|threat, what it enables}
    e.g. i distressed → "i's US line is for sale at a 34% haircut"; i's customer churns → re-allocated via CES automatically
(b) excitation of j's event hazards:  λ_k,t = μ_k(state) + Σ_e α_k←m · exp(−(t − s_e)/τ_k←m) ,  p = 1 − e^(−λ)
    α, τ examples [D]: distress_i → covenant-breach_j α 0.002, τ 3; disruption → customer loss α 0.003, τ 4;
    US tariff hike → EU counter-measure α 0.2, τ 3; AD petition → related AD α 0.002, τ 6
(c) opposed-check trimming of the mover's delivered share (existing rule), never a gain to the rival without its money
```

**Stability check.** In discrete time, the branching ratio of a kernel is α/(1 − e^(−1/τ)). The spectral radius of the matrix of these ratios must stay below 1, tested in code at load time. The notes' suggested price-cut → price-cut excitation (α 0.3–0.6, τ 1–2) gives ratios of 0.5/(1 − e^(−0.67)) ≈ 1.03, which is supercritical. That is one more reason to leave price chains to the solver. Since the base hazards are 0.1–1% a month, excitations should be scaled to those base rates (α of a few tenths of a percent), not to whole events. The tariff-retaliation entry is the exception, because retaliation after a major hike is common [D].

**Optional, later: price-war regimes.** Bertrand-Nash already gives the lowest stable prices, so a "price war" exists only if the solver allows conduct below Nash for a while. If wanted, add a conduct parameter θ ∈ [−0.1, 0] on the markup, entered with a Busse-style hazard (leverage up, cash down, slack up) and exited with a hazard that rises with cumulative cash burn [D]. The conduct estimates of 0.88 versus 0.067 in high- versus low-overlap airline pairs show such parameters are empirically meaningful ([Ciliberto & Williams](https://mpra.ub.uni-muenchen.de/24888/1/MPRA_paper_24888.pdf)) [S].

## Eight further mechanisms, of which four are well grounded

**Real options and hysteresis in US presence [build].** Make US presence a graded stock {agent-only, own sales and service, local assembly}. Moving up costs a sunk E. Moving down recovers at most 66% of tangible assets, using Bloom's 34% resale loss; his fixed capital cost is 1.5% of annual sales and his quadratic cost is zero ([Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf)) [S]. Re-entry pays E again. In Colombian plant data, exporters continue with probability above 0.8–0.9 while non-exporters enter below 0.2. Plants keep exporting at negative current profit, and option value is the largest part of export value ([Das, Roberts & Tybout 2007](https://sites.psu.edu/tyboutpublicfiles/files/2023/07/MS3734_November_06.pdf)) [S]. Trade-policy uncertainty itself deters entry ([Handley & Limão](https://www.nber.org/papers/w17790)) [S-dir]. Scale E to the project's own `spearhead_budget.csv` figure of EUR 6M a year per region [data-based D]. The firm LLMs decide whether to enter. The DM only prices entry and exit asymmetrically and exposes the uncertainty regime in the state text. Hysteresis then emerges: after a tariff spike and reversal, a firm that left stays out. The risk is low, because the mechanism is piecewise and bounded.

**Convex capacity cost [recalibrate, do not add].** Supply curves are "essentially flat at low levels of capacity utilization" and steep near capacity, and low-utilisation industries expand output about twice as much after demand shocks ([Boehm & Pandalai-Nayar, NBER w26829](https://www.nber.org/papers/w26829)) [S]. The sim already has mc = c(1 + κu¹⁰). At u = 0.6, u¹⁰ = 0.006, so the term is idle at the current 60% utilisation. At u = 0.95, u¹⁰ = 0.60. Setting κ = 0.17–0.50 therefore makes marginal cost rise 10–30% at 95% utilisation [D]. Add a lead-time penalty on appeal above u = 0.85 for B2B delivery reliability [D], and revisit the 60% baseline so the curve can bind. A second convex term would count the same thing twice. Cap the curve with a hard capacity plus an order backlog to avoid numerical blow-up.

**Financing wedge and distress [build once debt exists].** Use costs, not cash-flow sensitivities. Fazzari, Hubbard and Petersen's investment-cash-flow coefficients (0.46–0.67 for low-dividend firms) are not monotone in constraint: never-constrained firms show 0.70 against 0.34 for likely-constrained ones ([Kaplan & Zingales 1997](https://web.stanford.edu/~piazzesi/Reading/Kaplan%20&%20Zingales%201997.pdf)) [S]. Structural estimates put marginal equity flotation at 5.0% for large firms and 10.7% for small ones, and bankruptcy costs at 8.4% and 15.1% of capital ([Hennessy & Whited 2007](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html)) [S]. The pecking order runs: internal cash is free, debt costs r plus a spread convex in leverage [D], and emergency equity costs 5–11% [S]. Distress starts when cash falls below k = 1 month of fixed cost or interest cover falls below 1.5 [D]. It costs 8–15% of capital once [S] and raises customer churn by a capped amount (+50% at most [D]), because buyers of long-lived equipment fear losing service (Titman 1984 [U]). This is the sim's main tipping point, so give it recovery levers: a rescue-partner alliance, an asset sale at the 34% haircut, and export credit.

**Lumpy, partly irreversible capacity [build with the lag fix].** US plant data show inaction (|i/k| < 0.01) in 8.1% of plant-years, spikes above 20% in 18.0%, and negative spikes in only 1.4% ([Khan & Thomas, tabulating Cooper & Haltiwanger](https://webarchive.ucr.edu/economics.ucr.edu/wp-content/uploads/2019/11/06132005.pdf)). The best fit mixes convex and non-convex costs ([Cooper & Haltiwanger](https://www.econ.umd.edu/publication/nature-capital-adjustment-costs)) [S]. Replace continuous capacity buys with a menu: a debottleneck (+3–5%, short lag) or a new line (+20–30%, fixed cost 1–2% of annual sales, lag 9–18 months), with disinvestment at no more than 66% of book [D, sized by S]. The audit target is that large capacity decisions occur in about 18% of firm-years over long runs. This interacts with the convex cost to produce investment cycles, and occasionally a glut when all three firms add lines at once. That outcome is realistic and should be monitored.

**Disruption stock and momentum [build late].** Each organisational change immediately raises the failure hazard and the chance of further changes of the same type, and both effects decay ([Amburgey, Kelly & Barnett](https://www.gsb.stanford.edu/index%2ephp/faculty-research/working-papers/resetting-clock-dynamics-organizational-change-failure)) [S-dir; Finnish newspapers, no hazard ratios retrieved]. Implement it as D_t = 0.9·D_{t−1} + distance-from-core (0 to 1 per move), entering as +θ_D·D in difficulty, with θ_D = 0.5 logit and D capped at 2 [D]. Its main job is to brake LLM players' habit of pivoting every month. Momentum already exists as the "same move in the last 12 months" advantage condition, and learning already lowers the price of repeated moves. Keep all three logged separately and check that no move type benefits from all three without limit.

**Absorptive capacity [do not add a new term].** The existing modifier θ_K·ln(R/R̄) already makes knowledge raise success odds. The supporting meta-analysis (241 studies) is marked withdrawn ([SMU repository](https://ink.library.smu.edu.sg/lkcsb_research/5627)). Add only the catch-up channel, a spillover inflow s·K_own/(K_own + K_half)·mean(K_rivals − K_own)⁺, if the runs show laggards never recover [D].

**Installed base and switching costs [skip for now].** These suit an equipment maker with high-margin spares, but no parameter was verified. The customer-base stock with 17%/yr churn already carries most of the effect. Revisit after targeted research on aftermarket revenue shares and reputation asymmetry.

**Red Queen erosion [skip].** Derfus et al. coded more than 4,700 actions in 11 industries and found that rivals' actions erode a firm's gains while making the industry fitter ([UMD summary](https://rhsmith.umd.edu/news/red-queen-effect)) [S-dir]. In a CES game, a rival's appeal gain already lowers the mover's share. An extra erosion term is pure double counting.

## Build order: band and book first, the world second, assets and chains last

**Tier 1, build now.** Start with the parameter registry, mechanism log and global cap, because every later item depends on them. Then build ideas 1 and 2 together: the rater's menu multiplier, blind pricing, the follow-or-distinguish output, retrieval and the constitutional probe set. This does the most to make the DM "less hardcoded" at the least economic risk, and it arrives with its own audit statistics. Then build the event pool with five rows: tariff regime, uncertainty regime, AD petition, supply disruption tied to utilisation, and retaliation. Finally, recalibrate κ in the existing convex cost, which is a one-line change.

**Tier 2, next.** Add debt, the financing wedge and the CHS distress hazard as one package, since distress without debt means nothing. Add asymmetric US-presence pricing, which gives hysteresis at low cost. Add learning curves on repeated move types and the frontier-indexed R&D price. Add the lumpy capacity menu, which requires replacing the 1-month capacity lag with realistic lags.

**Tier 3, later.** Add story assets, starting with alliances, litigation and recall/reputation. Patents come once the imitation wedge is tested against the CES. Add rival chains as conditional notices and small hazard excitations. Add the disruption stock.

**Skip.** Red Queen erosion, any explicit business-stealing penalty, DM-written price responses, a separate absorptive-capacity term and installed-base network effects until sources exist. Add price-war conduct regimes only if Tuomas wants non-Nash pricing at all.

## Three risks: double counting, runaway loops and players who game the rulebook

**Double counting with the CES price game is the most likely failure.** The full list of pairs that must not both act on one cause: CES share shifts against business stealing or Red Queen erosion; Nash re-pricing against price-response chains; κu¹⁰ against any new utilisation cost; Tullock sharing against the crowding surcharge for the same prize; θ_K against absorptive capacity; the difficulty rung against the price multiplier; and learning, momentum advantage and the disruption stock on repeated moves. Every pair needs a written rule saying which mechanism owns the effect. The global log cap per input catches what the rules miss.

**Instability comes from four positive loops.** These are the distress spiral (churn → revenue → distress), knowledge divergence (θ_K plus learning plus patents), event cascades (Hawkes) and capacity races (lumpy additions plus convex cost). The dampers are caps on churn uplift, floors on cost, the 0.5–2 log cap, decay on every stock, the spectral-radius test and recovery levers. The test is a null-player run: 120 months, 100 seeds, scripted or hold-only firms, and no LLM. Compare its exit rates, share dispersion, event counts and capacity-spike frequency against the base rates above (≈ 1%/yr failure, 18% spike years, 5–10%/yr entry) before any LLM run.

**Gaming takes predictable forms.** Firm LLMs will phrase moves to win low multipliers. The defences are paraphrase-invariance fixtures and a rater that sees only a neutral paraphrase. Firms will split a big move into many "routine" ones to skip rolls and farm the learning curve. Pricing a move type on cumulative monthly spend, and the price floor, close that route. Firms will park just under hazard thresholds, which smooth logits remove. And they will try to trigger rival distress. That is legitimate strategy when it is paid for; it becomes an exploit only if chains hand free gains to the attacker, which rule (c) forbids. Publishing the list prices but not the precedent book keeps the rules predictable for players without letting them shop for the cheapest precedent [D].

**Uncertainty that remains.** No source gives cost dispersion for corporate strategic moves (M&A, market entry, campaigns) specifically. No peer-reviewed study tests an LLM judge with a growing precedent memory. No sources were found for B2B churn, contract or certification effects, the crowding γ or alliance effect sizes. The CHS coefficients come from US listed firms, and the response evidence comes from airlines, whose prices move far faster than quoted equipment prices. These are design values to be calibrated in simulation, and this report labels them so.

## Parameter table

| Parameter | Value | Source or label |
|---|---|---|
| Price-multiplier menu | {0.33, 0.5, 0.7, 1, 1.4, 2, 3} | design value |
| Band, novel / precedented / routine | ±ln 3 (opt. [0.5, 3]) / 0.6–1.7 / 1 | design value, sized by [Flyvbjerg 2006](https://arxiv.org/pdf/1302.3642), [Budzier et al.](https://export.arxiv.org/pdf/1901.11123) |
| Weights w_L, w_P (novel / follow / distinguish) | 0.7, 0 / 0.3, 0.6 / 0.6, 0.2 | design value |
| Joint cap on rung and multiplier shift | 1.5 logits | design value |
| Audit thresholds: clip rate, drift, flip, paraphrase | < 10%, 0.2, 20%, ±0.2 | design value |
| Follow tolerance; precedent half-life; review cycle | ±0.22 log; 24 months; 12 months | design value ([Landes & Posner](https://ideas.repec.org/a/ucp/jlawec/v19y1976i2p249-307.html) direction) |
| Distress logit: TL/TA, Cash/TA, NI/TA; base rate | +3.36, −2.40, −29.7; 0.095%/mo | [CHS 2008](https://www.nber.org/papers/w12362.pdf) |
| Covenant-breach base rate | 0.5–1%/mo | design value |
| AD odds: 1-SD dollar appreciation / 1-SD GDP drop | ×1.33 / ×1.23 | [USITC WP 2018-10-A](https://www.usitc.gov/publications/332/working_papers/ecwp-18-10-antidumping.html) |
| AD p0; duty; lag | 0.2–0.5%/mo; 10–100%; 6–12 mo | design value |
| Retaliation lag (US / EU); retaliatory share | 81 / 100 days; ≈ 10% | [Furceri et al.](https://repec.cepr.org/repec/cpr/ceprdp/DP17853.pdf) |
| Uncertainty regime: σ_H/σ_L, half-life, frequency | 2, ≈ 2 mo, 1 per ≈ 36 mo | [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf) |
| Disruption size (announcement / 3 years) | −7.2% / −40% value | [Hendricks & Singhal](https://questrompublish.bu.edu/ren/Seminar/Vinod%20Singhal/hendricks-singhal%20glitches%20long-term%20stock1.pdf) |
| Disruption p0; odds above u = 0.9 | 0.5–1%/mo; ×2 | design value |
| Key-customer loss p0 | 0.3–0.8%/mo | design value |
| Entry λ0; entrant exit hazard | 0.1–0.4%/mo; 8–10%/yr | design value; survival check [NBER](https://www.nber.org/chapters/c0479.pdf) |
| Antitrust p0 | 0.1–0.3%/mo | design value |
| FX monthly σ; jumps | 2.5–3%; ±5–10% at 0.5–1/yr | design value (σ unverified) |
| Learning exponent b (production / organisational) | 0.32 / 0.15–0.23 | design value (literature lead, unverified) |
| Experience retention λ | 0.95/mo | design value ([Benkard](https://www.nber.org/papers/w7127) direction) |
| Spillover σ_s; price floor | 0–0.3; 0.5·p_k0 | design value |
| Gap-closing φ per cost programme | 0.1–0.3 | design value |
| R&D frontier drift | ≈ 5%/yr per typical success rate | [Bloom et al. 2020](https://www.nber.org/papers/w23782) anchored |
| Crowding γ | 0.2–0.5 | design value |
| Alliance success without / with capability | 0.50 / 0.63 | [Kale, Dyer & Singh](https://scholarsarchive.byu.edu/facpub/9229) |
| Alliance effect; dissolution hazard | access +10–20% or cost −2–5%; 1%/mo | design value |
| Patent value σ (lognormal) | 2.15 | derived from [PatVal-EU](https://www.cepr.org/publications/dp6848) |
| Patent decay | 0.976/mo | design value (unverified lead) |
| Suit hazard per $bn R&D (large / small firm) | 2.2 / 12.3 per yr | [Bessen & Meurer](https://www.zew.de/fileadmin/FTP/veranstaltungen/inno_patenting_conf/BessenMeurer.PDF) |
| Settlement share; joint value loss | 95%; 2–3% | [Lanjouw & Schankerman](https://www.nationalacademies.org/read/10770/chapter/7); [Bessen & Meurer](https://www.zew.de/fileadmin/FTP/veranstaltungen/inno_patenting_conf/BessenMeurer.PDF) |
| Recall appeal hit; category spillover | −30%; −25% | [Freedman et al.](https://www.nber.org/papers/w15183) (consumer goods) |
| Reputation half-life | 6–12 mo | design value |
| Hawkes α, τ per link | see idea 6; branching < 1 | design value |
| Response probabilities and lags by action type | e.g. price 0.6–0.8, 1–2 mo | design value (only the direction from [Chen & MacMillan](https://ideas.repec.org/a/inm/ormnsc/v38y1992i3p439-455.html)) |
| Conduct θ in a price war | −0.1 to 0 | design value |
| Resale loss on disinvestment; capital fixed cost | 34%; 1.5% of sales | [Bloom 2009](https://pages.stern.nyu.edu/~dbackus/GE_asset_pricing/Bloom%20uncer%20shocks%20Ec%2009.pdf) |
| US-presence sunk cost E | ≈ EUR 6M per step | design value from `spearhead_budget.csv` |
| κ in mc = c(1 + κu¹⁰) | 0.17–0.50 | design value (shape from [Boehm & Pandalai-Nayar](https://www.nber.org/papers/w26829)) |
| Lead-time penalty threshold | u = 0.85 | design value |
| Equity flotation cost (large / small) | 5.0% / 10.7% | [Hennessy & Whited](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html) |
| Bankruptcy cost (large / small) | 8.4% / 15.1% of capital | [Hennessy & Whited](https://ideas.repec.org/a/bla/jfinan/v62y2007i4p1705-1745.html) |
| Distress trigger; churn-uplift cap | cash < 1 mo of fixed cost or cover < 1.5; +50% | design value |
| Capacity spike frequency target | ≈ 18% of firm-years | [Khan & Thomas](https://webarchive.ucr.edu/economics.ucr.edu/wp-content/uploads/2019/11/06132005.pdf) |
| Capacity menu | +3–5% short lag; +20–30%, 9–18 mo, fixed cost 1–2% of sales | design value |
| Disruption stock decay; θ_D; cap | 0.9/mo; 0.5 logit; 2 | design value |
| Global log cap per input | [ln 0.5, ln 2] | design value (matches the existing validator) |

## Conclusion

The DM becomes dynamic by being given a richer state, not more freedom: prices that remember, hazards that read the balance sheet, assets that decay, and a case law that ages. The LLM's real gain is a bounded and audited say in pricing, together with free narration of events that code has made real. That inverts the earlier failure mode, in which the LLM invented both the event and its size.

Several mechanisms in this report are design values awaiting calibration, not empirical laws. The cheapest test of the whole design is therefore a run with no LLM in it. If the null-player run reproduces published base rates for failure, capacity spikes and entry, the nonlinearities are sound, and any later oddity can be blamed on the players or the DM, where the logs will show it.
