# Evaluating and calibrating prompts for simulation LLMs (firm strategists, scenario generator, effect evaluator)

Context read first: `/mnt/project-files/sim-backend/docs/llm-run-review.md`. In the live 3-round run (mistral-nemo), the effect evaluator never routed an investment through `invest_*` (5 of 9 moves were investments). It double counted growth, mixed up units (EUR 50k vs EUR M), put gifts in "status quo", and wrote success-biased titles. The doc proposes code guards first, then prompt changes, measured on ~20 fixed situations scored on invest_* routing rate, rejection rate, double growth, status-quo cleanliness, wildcard share and cost (about 0.03 USD for 5 prompt versions).

Labels used below: **[Empirical]** means a peer-reviewed or arXiv study with measured results. **[Practitioner]** means guidance from experienced practitioners, not a controlled study. **[Inference]** means my own reasoning applied to this simulation.

---

## 1. Building an eval set without labels (golden situations, invariant/metamorphic tests, code checks vs LLM judges, human spot-checks)

### Takeaway
Start with error analysis on logged traces, not imagined metrics. Read 20 to 100 logged calls and name the failure modes, then write a binary check for each one. Use code assertions wherever a rule exists; for this simulation's evaluator, almost every known failure is rule-checkable. Add metamorphic (invariant) tests, which need no labels. Use an LLM judge only for the fuzzy criteria (narrative plausibility, title neutrality), and only after checking it against about 50 to 100 human-labelled examples. Expect your criteria to change as you read outputs ("criteria drift").

### Cited Findings
- **[Practitioner]** Hamel Husain and Shreya Shankar's evals FAQ makes these recommendations:
  - Error-analysis cadence: manually review 20 to 50 outputs (about 30 minutes) after each significant change. Build a pool of about 100 diverse traces, annotate at least 30 yourself before letting an agent suggest failure modes, and stop when new traces stop showing new failure modes. They report spending 60 to 80% of development time on error analysis and evaluation. — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
  - Scoring: use binary pass/fail, not 1 to 5 Likert scales. Report a "pass-all" rate (e.g. 80 of 100 pass every check means 80%). A 70% pass rate can mean the evals are challenging the system; 100% can mean they are too easy. — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
  - Code vs judge: use code assertions when a deterministic rule can catch the failure, and an LLM judge only when judgement is needed. Build one judge per failure mode, not one generic "quality" judge. Avoid off-the-shelf generic metrics ("helpfulness", similarity). — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
  - "Eval-driven development" (writing evals before seeing failures) is generally discouraged. Write evaluators for failures you have observed, and automate only those you will iterate on repeatedly. — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
  - Synthetic inputs: define dimensions, hand-write about 20 "tuples" (one value per dimension), then generate more and turn each tuple into a natural-language input in a separate step. Synthetic data cannot tell you how often a failure occurs in production. — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
  - Annotation: a single domain expert (a "benevolent dictator") is usually best for small teams. Use Cohen's kappa only if there are several annotators. — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **[Empirical, user study]** Shankar et al. 2024, "Who Validates the Validators?" (UIST 2024), introduce EvalGen. EvalGen proposes candidate evaluators (LLM prompts or code), has the user grade a subset of outputs, and keeps the evaluators that best agree with those grades. Main finding, "criteria drift": users need criteria to grade outputs, but grading outputs is how they define criteria. Some criteria depend on the specific outputs seen, which "raises serious questions" for evaluation designs that assume criteria can be fixed before looking at outputs. LLM-generated evaluators inherit the problems of the LLMs they evaluate and need human validation. — [arXiv 2404.12272](https://arxiv.org/abs/2404.12272)
- **[Empirical]** Metamorphic testing of LLMs: a 2025 study collected 191 metamorphic relations from the literature, implemented 36, and ran about 560,000 metamorphic tests on three LLMs. Metamorphic relations let you test without ground-truth labels by checking relations between outputs of transformed inputs. — [Metamorphic Testing of LLMs, arXiv 2511.02108](https://arxiv.org/abs/2511.02108v1). (I did not retrieve the per-relation failure rates.)
- **[Empirical, ABM review]** Larooij & Törnberg found that only 1 of 35 LLM-ABM papers used internal consistency as a primary validation technique. They also found that none ran the sensitivity analysis needed to assess reliability, and most used a single run. This suggests invariance and consistency tests are rare in LLM simulations, so they are a cheap way to add rigour. — [arXiv 2504.03274](https://arxiv.org/html/2504.03274v1)

### Inferences
- **[Inference] A concrete eval set for this simulation, about 20 to 30 fixed situations.** Freeze state, moves and (for the evaluator) scenarios as JSON fixtures taken from the `llm_calls_round_NNN.json` logs, plus hand-written edge cases on a tuple grid:
  - Move type: R&D, capacity, marketing, cost cut, price talk, M&A, null.
  - Amount form: "20M", "EUR 50k", "€0.2bn", no amount.
  - Firm asymmetry: symmetric vs one cash-poor firm.
  - Market context: tariff shock, deal, flat.
  
  Seed some situations with real Vireon 2025 events (tariffs, deals, margin moves) so the inputs look realistic.
- **[Inference] Rule-based binary checks.** The evaluator's known failures are almost all code-checkable, which is cheap and deterministic:
  - (a) An investment move with an amount maps to `invest_capacity` or `invest_knowledge` (routing rate).
  - (b) The amount is in EUR million, within a plausible range relative to firm size, and matches the stated move within ±10%.
  - (c) No expenditure or growth effect restates configured growth.
  - (d) The status-quo scenario has zero firm multipliers.
  - (e) No `mul 1.0` no-op effects.
  - (f) No direct price or cost changes justified by "price war".
  - (g) The scenario set contains at least one adverse outcome per moving firm.
  - (h) The JSON parses with no fallback.
  
  Report a per-check pass rate and a pass-all rate.
- **[Inference] Metamorphic relations to test, none of which need labels:**
  - Label-swap symmetry: swap F1 and F2 identities and data, and the effects should swap.
  - Monotonicity: doubling an R&D amount should not lower the `invest_knowledge` amount or the expected effect.
  - Irrelevance: renaming the company or reordering moves in the prompt should leave effects unchanged.
  - Null move: if no firm acts, firm-specific effects should be about zero.
  - Unit invariance: "EUR 20M" and "EUR 20,000k" should give the same amount.
  - Additivity sanity: two firms making the same move should get symmetric effects.
  
  Run each relation on 5 to 10 base fixtures with 3 seeds. A violation is a binary fail.
- **[Inference] Where an LLM judge fits:** narrative plausibility of scenarios, neutrality of titles, and whether a strategist's rationale is coherent with its private data. Keep each judge binary and specific to one failure mode.
- **[Inference] Human spot-checks:** one person reads 20 to 30 logged rounds per prompt version. This is the "benevolent dictator" model, and is realistic in a hackathon.

### Gaps
- I found no published eval methodology specific to LLM "effect evaluators" that map narratives to numeric simulation parameters. The design above is extrapolation.
- I did not retrieve the per-relation failure rates from arXiv 2511.02108.

---

## 2. LLM-as-judge pitfalls and mitigations

### Takeaway
LLM judges can match human-human agreement (about 80 to 85% on pairwise preferences with GPT-4). They also show strong position bias, verbosity bias and possible self-preference, and weaker or cheaper judges are much worse. Mitigations:
- Swap the order of the two answers and count a win only if it is consistent across both orders.
- Use binary, failure-specific criteria with a reference answer.
- Validate the judge against human labels by reporting its true positive rate (TPR) and true negative rate (TNR) on a held-out labelled set.

### Cited Findings
- **[Empirical]** Zheng et al. 2023 (MT-Bench / Chatbot Arena, NeurIPS 2023). These figures exclude ties.
  - GPT-4 pairwise judge agreement with humans: 85% (first and second turn), versus 81 to 82% human-human agreement.
  - When ties and inconsistent votes are counted as ties: 66% GPT-4-human vs 63 to 67% human-human. — [arXiv 2306.05685](https://arxiv.org/html/2306.05685v4)
- **[Empirical]** Position bias (consistency when the answer order is swapped): GPT-4 65.0%, GPT-3.5 46.2%, Claude-v1 23.8%. Claude-v1 favoured the first position 75% of the time. — [arXiv 2306.05685](https://arxiv.org/html/2306.05685v4)
- **[Empirical]** Verbosity bias, "repetitive list" attack (23 answers): Claude-v1 and GPT-3.5 failed 91.3% of the time, GPT-4 8.7%. — [arXiv 2306.05685](https://arxiv.org/html/2306.05685v4)
- **[Empirical]** Self-enhancement: GPT-4 rated its own answers about 10% higher than humans did, and Claude-v1 about 25% higher. The authors say their data was too limited to establish self-enhancement bias firmly. — [arXiv 2306.05685](https://arxiv.org/html/2306.05685v4)
- **[Empirical]** Mitigations:
  - Swap positions and declare a win only if the verdict is consistent across both orders; otherwise call it a tie.
  - Few-shot judge examples raised consistency: GPT-4 from 65.0 to 77.5%, Claude-v1 from 23.8 to 63.7%, GPT-3.5 from 46.2 to 55.0%.
  - On math questions, judge failures were 14/20 by default, 6/20 with chain-of-thought and 3/20 with reference-guided grading. — [arXiv 2306.05685](https://arxiv.org/html/2306.05685v4)
- **[Practitioner]** Validating a judge:
  - Label 100 to 200 examples per failure mode.
  - Split them roughly 10 to 20% train (few-shot examples for the judge prompt), 40 to 45% dev and 40 to 45% test, with 30 to 50 passes and 30 to 50 fails in each of dev and test.
  - Report TPR and TNR, not raw agreement.
  - Inspect disagreements by hand before tuning the judge automatically. Automated tuning can take hundreds to thousands of judge calls, so a cheaper judge saves money.
  - Using the same model family as the application is "often acceptable". — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)
- **[Empirical]** LLM-generated evaluators must themselves be checked against human grades; EvalGen keeps the evaluator implementations that best match a small set of user grades. — [Shankar et al. 2024](https://arxiv.org/abs/2404.12272)
- **[Empirical, ABM]** In LLM-ABM papers, "human(-like) judgment" (often an LLM rating believability) was a primary validation technique in 12 of 35 papers. The review calls this weak evidence and warns against treating LLM evaluation as a substitute for human judgement. — [Larooij & Törnberg, arXiv 2504.03274](https://arxiv.org/html/2504.03274v1)

### Inferences
- **[Inference]** Pointwise vs pairwise:
  - Use pointwise binary checks for absolute properties ("is the status quo clean?").
  - Use pairwise judging, with both orders, only when comparing two prompt versions on fuzzy qualities (e.g. "which scenario set is more plausible and diverse?").
  - Pairwise judging costs 2 calls per comparison because of the order swap.
- **[Inference]** With a cheap OpenRouter model such as mistral-nemo, do not use the same weak model as judge. Its position and verbosity bias are likely closer to the GPT-3.5 or Claude-v1 figures above than to GPT-4's. Use a stronger model for the few fuzzy judges, or keep everything rule-based.
- **[Inference]** Self-preference matters if the judge's model family is the same as the generator's. Use a different family where possible.

### Gaps
- I did not retrieve newer (2024 to 2026) quantitative judge-bias benchmarks such as JudgeBench or CALM. The Zheng et al. numbers are from 2023-era models and may overstate the biases of current frontier judges.

---

## 3. Calibration: (a) replay and backtesting, (b) probability calibration, (c) distributional realism, (d) validity of LLM agent simulations

### Takeaway
"Calibration" means four different things here:
- (a) **Historical replay:** feed the evaluator real 2025 Vireon or industry events (tariffs, deals, margin shifts) and score the sign and order of magnitude of its effects against what actually happened. This is the closest thing to ground truth available.
- (b) **Probability calibration:** score probabilities with the Brier score or expected calibration error (ECE) against outcomes. LLM verbal probabilities are known to be overconfident.
- (c) **Distributional realism:** check that scenario sets include base-rate failure outcomes, not only success stories.
- (d) **Validity of the whole simulation:** the generative-ABM literature shows most studies validate only "believability". Operational validity requires comparison against real data plus sensitivity analysis across many runs.

### Cited Findings
**(d) Validity literature, strongest evidence**
- **[Empirical, systematic review]** Larooij & Törnberg 2025 reviewed 35 LLM-ABM papers (Scopus search, March 2025).
  - Fifteen were validated only by subjective validation.
  - Primary techniques: comparison with known social patterns 14, human(-like) judgement 12, human-generated data 12, other models 1, internal consistency 1.
  - Few ran sensitivity analyses, none did the sensitivity analysis needed to assess reliability, and most relied on a single run despite stochastic outputs.
  - Even quantitative comparisons often validated superficial features such as text style rather than mechanisms.
  - Recommendations: demonstrate operational validity (accurate enough for the intended purpose). Either calibrate and validate rigorously for realism, or frame the model as a simple, generalisable thought experiment. Use side-by-side comparison with real data. Justify the added value of using LLMs at all. — [arXiv 2504.03274](https://arxiv.org/html/2504.03274v1); published version: [Artificial Intelligence Review, Springer](https://link.springer.com/article/10.1007/s10462-025-11412-6)
- **[Empirical]** Horton 2023, "Homo silicus":
  - LLMs are framed as "implicit computational models of humans" that can be given endowments, information and preferences.
  - Simulations of Charness & Rabin (2002), Kahneman et al. (1986) and Samuelson & Zeckhauser (1988) gave "qualitatively similar" results to the originals.
  - Horton proposes using such simulations as cheap pilots, and treats divergences from human results as informative. — [arXiv 2301.07543](https://arxiv.org/abs/2301.07543v2); [NBER w31122](https://www.nber.org/papers/w31122)
- **[Empirical]** Argyle et al. 2023 (Political Analysis), "Out of One, Many":
  - Defines "algorithmic fidelity": the model's biases are "fine-grained and demographically correlated", so proper conditioning on backstories can emulate subgroup response distributions.
  - Silicon samples were conditioned on thousands of real survey respondents' backstories and compared with the human responses.
  - Only models with "sufficient algorithmic fidelity" are useful. — [arXiv 2209.06899](https://arxiv.org/abs/2209.06899); [Cambridge](https://www.cambridge.org/core/product/035D7C8A55B237942FB6DBAD7CAA4E49)
- **[Empirical]** Park et al. 2024, "Generative Agent Simulations of 1,000 People":
  - Two-hour interviews with 1,052 US adults.
  - Accuracy on General Social Survey (GSS) items: demographic-only agents 60.4%, interview-based 69.4%, survey-based 69.3%, combined 72.8%. Participants' own two-week test-retest agreement was 79.5%.
  - Surveys and interviews improved prediction of personality, but not of incentivised economic choices.
  - Combined agents closed a median 53.5% of eight distortion gaps, but did not reduce hyper-rationality in economic games. — [arXiv 2411.10109](https://arxiv.org/abs/2411.10109)
  - Conflict note: the widely quoted headline is "85% as accurately as participants replicate their own answers two weeks later". The version of the abstract I retrieved gave the raw figures above instead, and those do not reproduce 85% by simple division (72.8/79.5 ≈ 0.92). The 85% is presumably a per-participant normalised average. Cite the raw numbers if unsure.
  - Key methodological point: use human test-retest reliability as the ceiling for agent accuracy.

**(b) Probability calibration**
- **[Empirical]** Xiong et al. 2023/ICLR 2024, "Can LLMs Express Their Uncertainty?":
  - Verbalised confidence is overconfident, possibly imitating human expressions of confidence.
  - Calibration improves with model capability.
  - Consistency across multiple samples and better aggregation help.
  - White-box methods beat black-box ones, but only narrowly (AUROC 0.522 to 0.605).
  - No single method wins, and all struggle on tasks that need professional knowledge. — [arXiv 2306.13063](https://arxiv.org/abs/2306.13063)

### Inferences
- **[Inference] (a) Historical replay or backtest for the effect evaluator.** Build about 10 to 15 cases from the Vireon 2025 history and comparable public events: a tariff announcement, an acquisition, a cost programme, a margin squeeze. Each case has a known direction and a rough magnitude band. Score:
  - Sign accuracy.
  - Magnitude within band (e.g. within a factor of 2).
  - Lag plausibility (effect in month 1 vs month 6+).
  
  Warning: the history is "real-ish" and partly fictional, and the LLM may have memorised similar real events. Treat this as a sanity check, not validation.
- **[Inference] (a) Stylised facts for the whole simulation,** checked across many seeds:
  - Margins stay within an industry range.
  - Firm asymmetry emerges from asymmetric moves.
  - Investments take months before they show up in stocks.
  - Shocks persist as predicted. The repo's 8 shock tests already do this for the code layer; extend them to LLM-driven runs.
- **[Inference] (b) Probability calibration.** If the decision model, or later the scenario generator, emits scenario probabilities, the outcome happens only once per round inside a fictional world. Ground truth therefore only exists in replay cases or synthetic cases with known base rates. Practical options:
  - Brier score and a reliability plot on replay cases. Note that at n of about 20, ECE is very noisy.
  - Sanity rules: probabilities sum to 1, the status quo is not under-weighted, and the failure scenario carries a probability above a floor such as 0.1.
  - Sample-consistency (ask k times) instead of trusting a single verbal number, per Xiong et al.
- **[Inference] (c) Distributional realism of scenario sets.** Metrics per round over N seeds:
  - Share of scenarios with an adverse outcome for the moving firm (target: something like real project-failure base rates, e.g. ≥20 to 30%, set by judgement).
  - Distinct effect-target coverage (entropy over targets).
  - Pairwise semantic or embedding diversity of narratives.
  - Wildcard share.
  - "Success-word" rate in titles (code check on words like "pays off" or "bears fruit").
- **[Inference] (d) Positioning.** Given Larooij & Törnberg, a hackathon simulation should frame itself as a "thought experiment / plausible-dynamics" tool. It should report its invariance and consistency checks plus multi-seed spreads, rather than claim predictive validity.

### Gaps
- I found no peer-reviewed reference base rates for "strategic initiative failure" for the scenario-realism target. Such numbers need a separate search (e.g. M&A failure-rate literature).
- I did not fetch LLM forecasting-tournament Brier results (e.g. ForecastBench, Halawi et al. 2024) for concrete Brier numbers.

---

## 4. Automated prompt optimisation (DSPy BootstrapFewShot/MIPROv2, GEPA, OPRO, APE, TextGrad, PromptBreeder)

### Takeaway
Every optimiser needs two things: a programmatic metric and a train/validation set. Reported gains are typically 6 to 15 points over baseline prompts, with "up to" gains much larger on narrow benchmarks. Budgets run to roughly 700 to 7,000 rollouts. GEPA (ICLR 2026) is the current best-documented choice for small data: it uses LLM reflection on traces plus Pareto selection, needs about 100 to 150 train examples, and produces short instruction-only prompts. For this simulation, the rule-based checks from section 1 are a ready-made metric. The main risk is Goodhart's law: the optimiser satisfies the checks (e.g. always emitting `invest_*`) while scenario realism degrades. Hold out situations and keep human review.

### Cited Findings
**GEPA (Agrawal et al., 2025, ICLR 2026 oral)**
- **[Empirical]** Headline: outperforms GRPO (reinforcement learning) by about 6 to 10% on average and up to about 20%, using up to 35x fewer rollouts. Outperforms MIPROv2 by over 10%, including +12% accuracy on AIME-2025. — [arXiv 2507.19457](https://arxiv.org/abs/2507.19457); [ICLR 2026](https://iclr.cc/virtual/2026/oral/10009494)
- **[Empirical]** Setup:
  - Models: Qwen3 8B, with GRPO trained via LoRA, and GPT-4.1 mini at temperature 1.0.
  - Splits (train/val/test): HotpotQA 150/300/300, IFBench 150/300/294, HoVer 150/300/300, PUPA 111/111/221. — [arXiv 2507.19457 HTML](https://arxiv.org/html/2507.19457v1)
- **[Empirical]** Budgets:
  - GRPO: 24,000 rollouts.
  - MIPROv2: about 2,270 to 6,926 rollouts.
  - GEPA: matched to MIPROv2's budget. It matched GRPO's best validation score after only 306 to 1,179 rollouts. — [arXiv 2507.19457 HTML](https://arxiv.org/html/2507.19457v1)
- **[Empirical]** Aggregate improvement over baseline prompts:

  | Model | MIPROv2 | GRPO | GEPA | GEPA+Merge |
  |---|---|---|---|---|
  | Qwen3 8B | +6.26 | +2.29 | +12.44 | +8.78 |
  | GPT-4.1 mini | +7.04 | n/a | +14.29 | +16.02 |

  — [arXiv 2507.19457 HTML](https://arxiv.org/html/2507.19457v1)
- **[Empirical]** Method details:
  - GEPA's prompts are mostly instructions; MIPROv2's are dominated by few-shot demonstrations. GEPA's are much shorter: the paper says both "up to 9.2x" and "around 33%", which is internally inconsistent.
  - GEPA showed a smaller validation-to-test generalisation gap than MIPROv2's few-shot prompts.
  - Pareto-frontier candidate selection (keep any candidate that is best on at least one instance) beat greedy best-candidate selection: 61.28 vs 54.89 aggregate on Qwen3 8B. — [arXiv 2507.19457 HTML](https://arxiv.org/html/2507.19457v1)

**OPRO (Yang et al., ICLR 2024)**
- **[Empirical]** An LLM proposes new instructions given previous instructions and their scores. Optimised prompts beat human-designed ones by "up to 8% on GSM8K and up to 50% on Big-Bench Hard". These are maxima across models and tasks, not typical gains. — [arXiv 2309.03409](https://arxiv.org/abs/2309.03409)

**Judge tuning cost**
- **[Practitioner]** Automated tuning of a prompt (including a judge prompt) can take hundreds to thousands of evaluation runs, so a cheaper evaluator matters for cost. Inspect disagreements by hand first. — [Hamel Husain, AI Evals FAQ](https://hamel.dev/blog/posts/evals-faq/)

**Sensitivity of optimised prompts**
- **[Empirical]** Prompt format alone can swing accuracy by up to 76 points (LLaMA-2-13B), and format rankings correlate only weakly across models. An optimised prompt may therefore not transfer to a different model. — [Sclar et al., arXiv 2310.11324](https://arxiv.org/abs/2310.11324)

### Inferences
- **[Inference] Fit for this project.**
  - The metric already exists: a weighted pass-all score over the rule checks plus metamorphic checks.
  - The bottleneck is the train set. With about 20 situations you are below GEPA's 111 to 150 train examples, so overfitting is likely. Generating about 100 synthetic situations from the tuple grid in section 1 is cheap.
  - Cost estimate: the evaluator call is about 3,500 tokens in and 750 out. At mistral-nemo-class prices (the run review measured about USD 0.0008 for 15 calls, so roughly USD 0.00005 per call), 2,000 rollouts cost about USD 0.10 to 0.20 for the task model. The reflection or proposal model (ideally stronger) dominates the cost, perhaps a few USD. This is affordable even in a hackathon, but takes hours of wall-clock time because of rate limits.
- **[Inference] Goodhart risks specific to this simulation:**
  - Optimising "invest_* routing rate" may push the evaluator to route everything, including marketing, into `invest_knowledge`.
  - Optimising "adverse scenario share" may yield formulaic failure scenarios.
  - Mitigations:
    - Keep a held-out set of situations.
    - Include counter-cases where a non-investment move must not produce `invest_*`.
    - Track diversity metrics alongside the target.
    - Read 20 optimised outputs by hand before adopting a new prompt.
    - Re-check metamorphic relations.
- **[Inference] Recommendation for a hackathon.** Code guards plus a handful of manual prompt iterations, scored on the eval set, will capture most of the gain, because the failures are structural (units, routing, status quo). These are better fixed by validation code and worked examples than by search. If time permits, run GEPA (available through DSPy as `dspy.GEPA`) on the evaluator only, with a stronger reflection model, then compare against the hand-tuned prompt on the held-out set. Lock the model: an optimised prompt is tied to its model (Sclar et al.).

### Gaps
- I could not retrieve the DSPy optimiser docs page (it redirected). From memory and not re-verified, the docs suggest:
  - BootstrapFewShot for about 10 examples.
  - BootstrapFewShotWithRandomSearch for 50 or more.
  - MIPROv2 for about 200 or more and longer runs.
  
  Verify at dspy.ai before citing.
- I did not fetch primary numbers for the MIPROv2 paper (Opsahl-Ong et al. 2024), APE (Zhou et al. 2022), TextGrad (Yuksekgonul et al. 2024, Nature 2025) or PromptBreeder (Fernando et al. 2023). Their gains and costs are not reported here.
- I found no study of automated prompt optimisation for simulation or agent-based modelling prompts specifically, where the metric is a validity proxy rather than task accuracy.

---

## 5. Consistency metrics (run-to-run variance, test-retest, sensitivity to prompt wording)

### Takeaway
LLM outputs vary across samples and are highly sensitive to formatting. Any prompt comparison must therefore:
- Run each fixed situation several times (k ≥ 3 to 5 seeds or samples).
- Report the spread, not just the mean.
- Include a few semantically equivalent rewordings or formats, so that a "better prompt" is not just a lucky format.

LLM-ABM studies rarely do this.

### Cited Findings
- **[Empirical]** Sclar et al. (ICLR 2024):
  - Several open LLMs are "extremely sensitive to subtle changes in prompt formatting" in few-shot settings, with accuracy differences of up to 76 points for LLaMA-2-13B.
  - Sensitivity persists with larger models, more few-shot examples and instruction tuning.
  - Format performance correlates only weakly between models.
  - Recommendation: report a performance interval across plausible formats (their FormatSpread tool, which works with closed models). — [arXiv 2310.11324](https://arxiv.org/abs/2310.11324)
- **[Empirical]** Most LLM-ABM papers rely on a single model run despite stochastic outputs, and none did adequate sensitivity analysis. — [Larooij & Törnberg 2025](https://arxiv.org/html/2504.03274v1)
- **[Empirical]** Human test-retest agreement (79.5% over two weeks on GSS) was used as the reliability ceiling for agent accuracy, which is a useful framing for "how consistent is consistent enough". — [Park et al. 2024](https://arxiv.org/abs/2411.10109)
- **[Empirical]** Agreement across multiple sampled responses is a usable black-box confidence signal. — [Xiong et al.](https://arxiv.org/abs/2306.13063)
- **[Empirical]** For judges, order-swap consistency is itself a consistency metric: 65% for GPT-4 in 2023. — [Zheng et al.](https://arxiv.org/html/2306.05685v4)

### Inferences
- **[Inference] Consistency metrics for this simulation:**
  - (1) **Test-retest at fixed input.** Run each evaluator fixture 5 times and measure agreement on the target set (Jaccard over effect targets), the coefficient of variation of numeric multipliers and amounts, and the variance of the routing-rate pass or fail.
  - (2) **Wording sensitivity.** Make 3 paraphrases or formats of the same move ("Invest 20M in R&D" vs "EUR 20m to R&D" vs "allocate €20 million to research") and require the same routing and amount ±10%.
  - (3) **Prompt-format sensitivity.** Make 2 to 3 variants of the system prompt layout (bullets vs JSON schema first) and report the spread of eval-set scores. A prompt version "wins" only if its worst-case format beats the baseline's.
  - (4) **Simulation-level spread.** Run 10 or more seeds per configuration and report the distribution of NPV, price and profit paths, not one run.
- **[Inference] Sample-size arithmetic.** 20 situations × 5 repeats × 3 calls is about 300 calls per prompt version. At about USD 0.00005 per call on mistral-nemo, that is about USD 0.015. Variance estimation is affordable, which makes the review doc's "0.03 USD for 5 versions" an underestimate once repeats are included, though still trivially cheap. Wall-clock time and rate limits are the real constraint.
- **[Inference]** With binary checks on n = 20 situations, a single version's pass rate has a 95% confidence interval of about ±20 points at p = 0.5. Distinguishing prompt versions needs either more situations (about 100 synthetic) or paired comparisons on the same fixtures, e.g. a McNemar-style count of situations that flip.

### Gaps
- I found no published benchmark of run-to-run variance for cheap OpenRouter models (e.g. mistral-nemo) at temperature 0 vs 0.7. Measure it directly.
- The 2025 "Semantic Invariance in Agentic AI" paper (arXiv 2603.13173) surfaced in search but was not read.
