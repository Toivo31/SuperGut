# Adjudication and Precedents: LLM DM pricing free-text moves against a code yardstick, kept consistent by a precedent book

Scope note: sources marked "(fetched)" were read in this session. Sources marked "(standard reference, not re-fetched)" are well-established works cited from the bibliographic record. Their specific numbers were not re-checked here, so the report writer should treat any figure attached to them with care.

## 1. Realistic spread of costs and returns for comparable projects, and a defensible band width

### Takeaway
How widely costs spread depends heavily on the domain. For mature infrastructure classes, P80/P50 cost ratios are only about 1.1 to 1.3. For nuclear projects and IT, the distributions are fat-tailed: P80/P50 is about 1.8 for nuclear, and IT overruns follow a power law. Returns to R&D and innovation are far more skewed than costs: the top 10% of patents hold about 83 to 92% of total value. A band of 0.3x to 3x around the yardstick spans a factor of 10. That is wider than the infrastructure cost evidence supports for a single move type, but about right for a heterogeneous "any strategic move" class that mixes routine moves with novel IT-like and R&D-like ones.

### Cited Findings
- UK DfT optimism-bias uplifts from reference class forecasting, as capital-cost uplift on the initial estimate:
  - Roads: P50 +15%, P80 +32%.
  - Rail: P50 +40%, P80 +57%.
  - Fixed links (bridges and tunnels): P50 +23%, P80 +55%.
  - Worked example: a £100M motorway is budgeted at £115M at P50 and £132M at P80.
  - P50 suits large portfolios, where overruns and savings offset. DfT typically accepts P80 for large local investments.
  - — [Flyvbjerg, "From Nobel Prize to Project Management: Getting Risks Right" (Project Management Journal 2006; arXiv 1302.3642)](https://arxiv.org/pdf/1302.3642) (fetched)
- Same source, mean cost overrun with standard deviation:
  - Rail: 44.7%, SD 38.4 (rail distribution N=46).
  - Bridges and tunnels: 33.8%, SD 62.4 (N=34).
  - Roads: 20.4%, SD 29.9 (N=172).
  - — [Flyvbjerg 2006](https://arxiv.org/pdf/1302.3642) (fetched)
- Same source, uplifts from a secondary source (Mott MacDonald 2002) given only as ranges: building projects 4–51%, IT projects 10–200%, standard civil engineering 3–44%, non-standard civil engineering 6–66% — [Flyvbjerg 2006](https://arxiv.org/pdf/1302.3642) (fetched)
- RCF recipe: (1) choose a reference class, (2) build the outcome distribution, (3) place the project in that distribution at an accepted risk level. The method deliberately does not forecast project-specific events; it is the "outside view" — [Flyvbjerg 2006](https://arxiv.org/pdf/1302.3642) (fetched)
- Nuclear and other heavy projects (Oxford Global Projects; Budzier, Flyvbjerg et al. 2018):
  - Cost overruns range from −30% to +1900%. The middle 90% of projects fall between +2% and +427%.
  - Nuclear new builds: median +67%, mean +134%; 96% of them overran.
  - RCF cost uplifts (n=216): P50 +67%, P70 +165%, P80 +202%, P90 +281%, P95 +427%.
  - Cost and schedule overruns correlate at r=0.39. Each 10% of delay is associated with about 11% extra cost.
  - — [Budzier, Flyvbjerg, Garavaglia, Leed, "Quantitative Cost and Schedule Risk Analysis of Nuclear Waste Storage" (2018; arXiv 1901.11123)](https://export.arxiv.org/pdf/1901.11123) (fetched)
- IT projects: in a sample of 5,392 IT projects, cost overruns "follow a power-law distribution", with many small overruns and a fat tail of extreme ones — [Flyvbjerg, Budzier et al., "The Empirical Reality of IT Project Cost Overruns: Discovering a Power-Law Distribution" (arXiv 2210.01573; J. Management Information Systems 2022)](https://arxiv.org/abs/2210.01573) (fetched abstract; the exponent was not in the abstract)
- Earlier evidence: about 9 in 10 transport projects overran, across 258 projects — [Flyvbjerg, Holm & Buhl 2002, JAPA 68(3)](https://doi.org/10.1080/01944360208976273) (standard reference, not re-fetched; the figure is widely cited)
- Value of innovation outcomes, as the share of total value held by the top 10% (Harhoff, WIPO 2003 slides, attributing data to Scherer, Harhoff and coauthors):
  - German patents (1977): 88%, n=772.
  - USPTO patents (1977): 83%, n=222.
  - US university patents: 92%, n=411.
  - VC portfolios: 59–62%.
  - The distribution "can be approximated with a log-normal distribution".
  - — [Harhoff, WIPO statistics workshop 2003](https://www.wipo.int/meetings/en/2003/statistics_workshop/presentation/statistics_workshop_harhoff.pdf) (fetched)
- Bibliographic record for the main paper: [Scherer & Harhoff 2000, "Technology policy for a world of skew-distributed outcomes", Research Policy 29(4–5):559–566](https://ideas.repec.org/a/eee/respol/v29y2000i4-5p559-566.html). No abstract was available on RePEc.
- Mansfield et al. (1977): case studies of 17 industrial innovations reported a median private rate of return of about 25% and a median social return of about 56%, with very wide dispersion across cases — [Mansfield et al. 1977, QJE 91(2):221–240](https://ideas.repec.org/a/oup/qjecon/v91y1977i2p221-240..html) (standard reference; these medians come from memory of the literature and were not verified this session, because the NAP page redirected)
- Inside-view optimism, i.e. "bold forecasts", is the behavioural origin of systematic underestimation; the outside view or reference class is the remedy — [Kahneman & Lovallo 1993, "Timid Choices and Bold Forecasts", Management Science 39(1)](https://doi.org/10.1287/mnsc.39.1.17) (standard reference, not re-fetched)

### Inferences
- Implied lognormal spreads. These are my own calculation, assuming cost ratio ~ lognormal and σ = ln(P80/P50)/0.842:
  - Roads: σ ≈ 0.16, so P90/P10 ≈ 1.5.
  - Rail: σ ≈ 0.14, so P90/P10 ≈ 1.4.
  - Fixed links: σ ≈ 0.27, so P90/P10 ≈ 2.0.
  - Nuclear: σ ≈ 0.70, so P90/P10 ≈ 6. Cross-check: the implied P90 is 1.67·e^(1.28·0.70) ≈ 4.1x, against an observed 3.8x, so the fit is reasonable.
- Interpreting a 0.3x–3x band. Its log half-width is ln(3.33) ≈ 1.2. If the band is read as P10–P90, it implies σ ≈ 0.94. That is wider than every infrastructure class, close to nuclear, and narrower than IT or R&D.
- Recommendations:
  - Use the wide band (≈0.33x–3x) for novel or wildcard moves.
  - Use a narrower band (≈0.6x–1.7x, σ ≈ 0.4) for well-precedented, routine moves such as capacity additions or cost cutting.
  - Narrow a move type's band as precedents for it accumulate. This mirrors RCF: once a reference class exists, you place the move inside it.
- Cost deviations are right-skewed: overruns are far more common than underruns (96% of nuclear projects overran). The band around the yardstick could therefore be asymmetric, e.g. [0.5x, 3x]. That way the LLM can say "this is much harder than the formula thinks" more easily than "this is cheap".
- Effects should be skew-distributed. Patent and VC value is lognormal or heavier, with the top 10% holding 60–90% of value. So if the LLM proposes effect sizes, most outcomes should be modest and a few large. The success roll handles part of this. Big-effect wildcards should be rare and expensive rather than common.
- Odds-scale calibration of the existing z-formula: the coverage term ln(min(cov,4)) means a factor-3 change in price moves z by ±1.1. Logistic noise with scale 1 has SD π/√3 ≈ 1.81. So even the maximum in-band LLM price deviation shifts success odds by about ±1.1 logits (e.g. 50% → 25% or 75%). This is meaningful but does not dominate the noise. It is a useful audit number, because it bounds how much influence the LLM's pricing has.

### Gaps
- No reliable source gave P10/P90 distributions for corporate strategic moves (marketing campaigns, M&A integration, entering a new market) specifically. M&A, marketing-ROI and new-product success-rate literature were not covered in this pass.
- The power-law exponent for IT overruns was not extracted from the abstract.
- The figures for Scherer & Harhoff (2000) are taken from Harhoff's slides rather than the paper itself.
- Mansfield's numbers are unverified.

## 2. LLM anchoring on stated numbers and how to reduce it

### Takeaway
LLMs anchor robustly on numbers in the prompt. Prompt-level fixes ("ignore the hint", chain-of-thought (CoT), reflection) do not reliably remove the effect and sometimes worsen it. Larger and reasoning models anchor less, but they still anchor. The robust remedies are structural:
- Do not show the anchor: price blind, before the firm's budget is revealed.
- Give several independent reference points (the "comprehensive angles" finding).
- Use pairwise or reference-guided judging, with order swapping.
- Measure stability separately from accuracy.

### Cited Findings
- Share of questions with a significant anchoring effect, across 11 models:
  - Overall range: 22% to 61% of questions.
  - Small models: Qwen2.5-0.5B 60.5%, Llama-3.2-1B 57.1%.
  - Mid-size and frontier models: GPT-4o-mini 37.0%, GPT-4o 27.3%.
  - Reasoning models: DeepSeek-R1 25.0%, Qwen3-235B-Thinking 22.0%.
  - Numerical questions triggered fewer anchoring effects than semantic ones.
  - — [Understanding the Anchoring Effect of LLM with Synthetic Data (arXiv 2505.15392)](https://arxiv.org/html/2505.15392v2) (fetched)
- Same paper, mitigations: none eliminated the bias, and the best gain was about 10 points (Anti-DP two-phase reasoning on Llama-8B: 34.7% → 24.7%). Several made anchoring worse:
  - Question-aware prompt: 40.0 → 43.0% on Qwen-7B.
  - Knowledge enhancement: 34.7 → 50.5% on Llama.
  - Self-improving reflection: 40.0 → 48.0% on Qwen.
  - — [arXiv 2505.15392](https://arxiv.org/html/2505.15392v2) (fetched)
- CoT, Thoughts-of-Principles, "ignore anchor hints" and reflection are "not sufficient" to mitigate anchoring. Collecting hints "from comprehensive angles" (multiple perspectives or anchors) was the approach that helped — [Lou & Sun, "Anchoring Bias in Large Language Models: An Experimental Study" (arXiv 2412.06593)](https://arxiv.org/abs/2412.06593) (fetched abstract)
- Anchoring at the level of log-probabilities in six small open models:
  - The median shift between a high and a low anchor was 7.17 points on a 0–100 scale (the human benchmark is about 20).
  - Individual prompt variants ranged up to +53 points (Llama-2-7B), and some reversed direction.
  - No mitigation was tested.
  - — [Anchors in the Machine (arXiv 2511.05766)](https://arxiv.org/pdf/2511.05766) (fetched)
- Scoring bias in LLM judges:
  - Adding a reference answer tied to a score (Ref-5) was the most disruptive perturbation. It flipped 35–46% of scores on BiGGen Bench and 41–49% on FLASK (GPT-4o: 45.5%).
  - Reversing rubric order flipped 20–46% of scores.
  - Larger models were not consistently more stable.
  - Perturbed prompts can raise correlation with human scores while individual scores stay unstable, so stability and accuracy must be measured separately.
  - — [Evaluating Scoring Bias in LLM-as-a-Judge (arXiv 2506.22316)](https://arxiv.org/html/2506.22316v4) (fetched)
- Zheng et al. 2023 (MT-Bench):
  - Agreement: GPT-4 agreed with humans 85% of the time in pairwise judging, against 81% human-human agreement.
  - Position consistency when answer order is swapped: GPT-4 65%, GPT-3.5 46%, Claude-v1 24%.
  - Few-shot examples raised GPT-4's consistency from 65% to 77.5%, at about 4x the cost, and higher consistency did not guarantee accuracy.
  - Reference-guided grading cut the failure rate on math from 70% to 15%.
  - Pairwise judging gives finer distinctions but scales quadratically. Absolute single-answer scores are more scalable but drift more when the judge model changes.
  - — [Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (NeurIPS 2023)](https://arxiv.org/html/2306.05685v4) (fetched)

### Inferences
- Blind pricing: the DM should price the move's cost and effect from the move text and the yardstick only, without the firm's stated budget. Coverage is then computed in code. The evidence shows that telling a model to ignore a visible number does not work, so the anchor has to be withheld.
- Showing the yardstick to the LLM is itself an anchor. That may be acceptable, since it is the desired anchor and the band clips anyway. But for audit purposes it is worth also running some calls blind to the yardstick, to measure how much the LLM's independent price differs from the formula.
- Use multiple anchors. Following the "comprehensive angles" finding, show 2–4 retrieved precedents with their prices, and include a cheap and an expensive one, rather than one number.
- Use relative judgements. Asking "is this move costlier than precedent A? than precedent B?" (pairwise against the book) is likely more stable than an absolute EUR figure, because MT-Bench shows pairwise judging has higher human agreement. Run each comparison in both orders and treat inconsistent answers as "about equal".
- Elicit in log or ratio space: ask for a multiplier on the yardstick from a fixed menu, e.g. {0.33, 0.5, 0.7, 1, 1.4, 2, 3}, rather than free EUR. This matches the band, makes the output scale-invariant, and borrows the DC-ladder idea (section 4).
- Measure stability: re-price a fixed set of probe moves each game month, or after a model change, and track the flip rate. The scoring-bias paper shows stability can degrade invisibly.

### Gaps
- I found no study of anchoring specifically on cost or budget numbers in business-pricing tasks with frontier 2025–26 models.
- No direct evidence compares "price blind, then reveal" with "price with the budget visible" for LLMs. The recommendation is inferred from the mitigation failures above.
- Evidence on LLM numeric calibration (e.g. Fermi estimates, interval coverage) was not gathered in this pass.

## 3. Case-based reasoning, legal precedent and stare decisis: retrieval, follow vs distinguish, drift control

### Takeaway
The classical case-based reasoning (CBR) cycle (Retrieve → Reuse → Revise → Retain) maps directly onto a precedent book. Legal economics treats precedent as a depreciating capital stock, which argues for decay or re-validation of old rulings rather than permanent lock-in. LLM legal-judgment work shows that putting retrieved precedents in context improves predictions, and few-shot examples raise judge consistency (65% → 77.5% for GPT-4). There is little direct evidence on long-run drift in LLM precedent books.

### Cited Findings
- CBR cycle: Retrieve similar cases, Reuse their solution, Revise it to fit the new problem, Retain the new case. Similarity is assessed on indexed features — [Aamodt & Plaza 1994, "Case-Based Reasoning: Foundational Issues, Methodological Variations, and System Approaches", AI Communications 7(1):39–59](https://doi.org/10.3233/AIC-1994-7104) (standard reference, not re-fetched); see also Kolodner, *Case-Based Reasoning* (Morgan Kaufmann 1993) (standard reference)
- Landes & Posner model legal precedent as a capital stock that depreciates over time, and estimate this empirically from citation patterns. Older precedents are cited less as they become obsolete — [Landes & Posner 1976, "Legal Precedent: A Theoretical and Empirical Analysis", J. Law & Economics 19(2):249–307](https://ideas.repec.org/a/ucp/jlawec/v19y1976i2p249-307.html); [NBER w0146](https://www.nber.org/system/files/working_papers/w0146/w0146.pdf) (bibliographic record fetched; the depreciation-rate numbers were not extracted)
- PLJP: domain models propose candidate labels and retrieve relevant precedents, and the LLM reasons over those precedents in context to make the final judgment. The authors report it is effective on a real-world dataset; the abstract gives no figures — [Wu et al., "Precedent-Enhanced Legal Judgment Prediction with LLM and Domain-Model Collaboration", EMNLP 2023](https://arxiv.org/abs/2310.09241) (fetched abstract)
- Few-shot examples in the judge prompt raised GPT-4's position consistency from 65.0% to 77.5% — [Zheng et al. 2023](https://arxiv.org/html/2306.05685v4) (fetched)

### Inferences
- Precedent record schema:
  - Move text, plus a canonical move type (from a controlled taxonomy).
  - The feature vector of affected inputs/stocks, with signed magnitudes in yardstick units.
  - Firm-context features: size, cash, stock levels.
  - The yardstick price, the LLM price multiplier, the final clipped price, the difficulty, and the rationale (the "holding").
  - Outcome, model version, game month, and a status of active, overruled or superseded.
- Retrieval should be hybrid:
  - First, a hard filter on move type and on the sign pattern of affected inputs. This is "feature matching", in the spirit of CBR indexing.
  - Then rank by embedding similarity of the move text.
  - Then re-rank by distance in the numeric feature vector, for scale.
  - Return the top 3–5 precedents, including at least one that differs in price, as the multiple-anchor point from section 2.
- Follow vs distinguish:
  - The LLM must output a structured decision: "follow precedent X", or "distinguish from X because feature F differs".
  - "Follow" means the multiplier stays within a narrow tolerance of the precedent's (e.g. ±25% in log space).
  - "Distinguish" lets it deviate, but it must name the distinguishing feature, and that feature is logged.
  - This mirrors stare decisis: likes are treated alike, and departures must be justified.
- Precedent depreciation, following Landes and Posner:
  - Weight precedents by age and use, e.g. a half-life of N game months, or by how often they were followed.
  - Flag precedents whose follow-rate drops.
  - Allow "overruling" only through an explicit periodic review pass, not ad hoc, so the book cannot drift silently.
- Drift control:
  - Keep a frozen "constitutional" set of 20–50 probe moves with agreed prices.
  - Re-price them blind on each model or prompt change, and alarm if the median |log deviation| exceeds a threshold (e.g. 0.2).
  - Also track the mean signed log multiplier per move type over time. A CUSUM on it detects creeping inflation or deflation of prices.
- Precedents compound errors. A bad early ruling, if it is followed, propagates. Mitigate this by blind re-pricing of a random 10% of new precedents before they are "retained" (the Revise step), and by storing precedents only once confidence or agreement is adequate.

### Gaps
- I found no peer-reviewed study of LLM judges with a growing, self-written precedent memory, measuring consistency or drift over time. The closest evidence is legal-judgment prediction with retrieval, and few-shot judge results.
- Specific Landes–Posner depreciation rates were not extracted.
- No quantitative guidance was found on optimal similarity thresholds for "same move type".

## 4. TTRPG and game-master adjudication practice

### Takeaway
Tabletop practice converges on a small fixed difficulty ladder (D&D 5e: DC 5/10/15/20/25/30) applied by the GM's judgment. The guidance is to roll only when the outcome is uncertain and failure is possible. The main consistency argument, from Robbins via Alexander, is that "rules should not surprise players": ad hoc fiat produces inconsistent outcomes and forces untracked house rules.

### Cited Findings
- D&D 5e Typical Difficulty Classes: very easy 5, easy 10, medium 15, hard 20, very hard 25, nearly impossible 30.
  - The DM calls for a check when an action "has a chance of failure".
  - "When the outcome is uncertain, the dice determine the results."
  - The DM picks the relevant ability and sets the DC.
  - — [D&D Basic Rules 2014, Using Ability Scores](https://www.dndbeyond.com/sources/dnd/basic-rules-2014/using-ability-scores) (fetched)
- Alexander argues that "rules vs rulings" is largely a proxy for preferring GM fiat. Well-structured rules support rulings rather than replacing them.
  - Citing Ben Robbins, "Rules should not surprise players": pervasive fiat means either inconsistency or making house rules on the fly.
  - Of such house rules: "You have to keep track of them", and hasty rulings "will frequently have unintended consequences".
  - — [The Alexandrian, "Rules vs. Rulings"](https://thealexandrian.net/wordpress/3924/roleplaying-games/rules-vs-rulings) (fetched)
- Practitioner guidance on choosing DCs (e.g. defaulting to a few standard values) — [Sly Flourish, "Choosing DCs"](https://slyflourish.com/choosing_dcs.html) (search result only, not fetched)

### Inferences
- Map the sim's difficulty term to a coarse ladder rather than letting the LLM output a free real number. For example: difficulty ∈ {−1, 0, 0.5, 1, 1.5, 2} labelled very easy … nearly impossible. A 5-point DC step on a d20 is 25 percentage points, a large coarse step, and the sim can use about 0.5–1 logit per step similarly. A small vocabulary is easier to keep consistent and to audit.
- Say yes or roll: for moves that are routine for the firm's stocks (e.g. buying capacity at market price), skip the roll and apply the effect deterministically at yardstick price. Reserve the z-roll for moves with genuine uncertainty. This cuts the volume of rulings that need precedents.
- The house-rule log is exactly the precedent book. Alexander's concern ("you have to keep track") is solved by making retention automatic and retrieval mandatory.

### Gaps
- I found no peer-reviewed game-studies research quantifying GM ruling consistency. The evidence here is practitioner writing and official rules text.
- The academic literature on AI game masters and LLM DMs (e.g. CALYPSO, the FIREBALL dataset) was not covered in this pass.

## 5. Functional forms for combining the LLM proposal with the yardstick, and auditing

### Takeaway
Work in log space. Shrink the LLM's log-multiplier toward 0 (the yardstick) and toward precedent, then hard-clip to a band whose width depends on move novelty. Log every raw proposal, every clip event and every distinguishing reason, and monitor the distribution of log-multipliers per move type. All forms below are design inferences grounded in sections 1–4; no source prescribes them directly.

### Cited Findings
- Reference class forecasting adjusts an inside-view estimate multiplicatively, by an uplift drawn from the reference distribution's quantile — [Flyvbjerg 2006](https://arxiv.org/pdf/1302.3642) (fetched). This supports multiplicative, log-space corrections.
- Cost-ratio and value distributions are approximately lognormal or heavier — [Harhoff 2003](https://www.wipo.int/meetings/en/2003/statistics_workshop/presentation/statistics_workshop_harhoff.pdf); [Flyvbjerg et al. 2022, power law for IT](https://arxiv.org/abs/2210.01573) (fetched). This supports log-space bands.
- Conservative aggregation, where a pairwise verdict counts only if consistent under order swap, is a validated way to remove judge position bias — [Zheng et al. 2023](https://arxiv.org/html/2306.05685v4) (fetched)

### Inferences (proposed design)
- **Elicitation:** the LLM returns m_LLM = (LLM price) / (yardstick price) from a menu, plus a difficulty rung, an effect vector (in yardstick units) and a follow/distinguish decision. The firm's budget is never shown.
- **Log-space combination:**
  - ℓ = w_L·ln m_LLM + w_P·ln m_prec + (1 − w_L − w_P)·0, where m_prec is the similarity-weighted precedent multiplier.
  - Suggested weights:
    - Novel move with no precedent: w_L ≈ 0.7, w_P = 0.
    - Close precedent that is followed: w_L ≈ 0.3, w_P ≈ 0.6.
    - Distinguished: w_L ≈ 0.6, w_P ≈ 0.2.
  - This is precision-weighted shrinkage, w = τ²/(τ² + σ²): a source gets more weight when it has proven reliable (low σ in back-tests against probes).
- **Band (hard clip):** m_final = exp(clip(ℓ, ln L, ln U)).
  - Novel: [L, U] = [0.33, 3].
  - Precedented: [0.6, 1.7].
  - Routine ("say yes"): [0.8, 1.25], or simply 1.
  - Option: an asymmetric band [0.5, 3] reflecting the right skew of overruns.
- **Soft alternative to a hard clip:** ℓ_final = c·tanh(ℓ/c), with c = ln 3. This avoids a pile-up at the boundaries and keeps differences monotone. The clip rate still needs logging, defined as |ℓ| > 0.9c.
- **Effects:** apply the same treatment per input dimension.
  - Bound each effect by the yardstick's price-per-unit times the final price.
  - Put a cap on the "wildcard" dimension, e.g. a wildcard effect of no more than 1–2 yardstick units per move.
  - Require a precedent or an explicit distinguish reason for any wildcard.
- **Coverage:** coverage = budget / (yardstick price · m_final), which feeds the existing z. The maximum in-band influence of LLM pricing is ±ln 3 ≈ ±1.1 logits, against a noise SD of about 1.81.
- **Audit log** (one row per ruling):
  - Move id, type, retrieved precedent ids with similarities, follow/distinguish decision and reason.
  - Raw m_LLM, m_prec, ℓ, m_final, a clipped flag, and the difficulty rung.
  - Model or prompt hash, and the outcome.
- **Audit statistics** (per month and per move type):
  - Median and IQR of ln m_LLM. Drift alarm if |median| > 0.2.
  - Clip rate. Target < 10%; a higher rate means the yardstick is mis-specified for that type, or the LLM is drifting.
  - Follow rate and distinguish-reason frequencies.
  - Re-price flip rate on probe moves. Alarm if more than 20% change rung.
  - Correlation of m_LLM with the firm's (hidden) budget. It should be about 0; a nonzero value indicates leakage of the anchor.
  - Win-rate disparity across firm-LLMs, to catch a DM systematically favouring a writing style.
- **Feedback loop:** if a move type's clip rate is persistently high in one direction, re-calibrate the yardstick for that type in code rather than widening the band. The yardstick is the reference class; the LLM supplies the case-specific adjustment.

### Gaps
- No empirical source tests these specific combination rules (tanh soft-clip vs hard clip, the weights) for LLM adjudicators. The parameters above are starting points, to be tuned by simulation and by back-testing against probe moves.
- Whether a skilled firm-LLM can learn to phrase moves so as to exploit the DM's pricing (adversarial phrasing) is untested here. It is worth red-teaming with paraphrase-invariance tests: the same move in three wordings should get the same rung and a multiplier within ±0.2 in log space.
