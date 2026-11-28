# Prompt design for "judge/translator" LLMs (free-text scenario -> structured numeric effects)

Scope: how to structure the effect evaluator's prompt, schema, call decomposition and code guards so it maps scenarios onto the fixed target vocabulary accurately and consistently. Read 2026-11-28 against `sim-backend/sim/agents.py` (EVAL_SYSTEM), `sim/effects.py` (validate_effect) and `docs/llm-run-review.md`.

**Not repeated here (see sibling notes in `research_notes/Pricing strategic moves and stocks/`):** `llm_numeric_estimation.md` already covers LLM magnitude estimation (Fermi, forecasting), anchoring strength by model size, Tam et al. 2024 headline numbers, MT-Bench position/verbosity numbers, judge prompt-injection attacks, the "classify into enum + code catalogue prices it" proposal, and Concordia's grounded-variables pattern. `context_current_sim.md` covers the architecture and observed failures. This file adds only: the rebuttals to Tam et al., schema/field-order design, few-shot selection and copying biases, decomposition into calls, validator/re-ask and post-processing patterns, broader judge bias taxonomies, and instruction-load / model-strength evidence.

Labels: **[Empirical]** = measured in a paper or benchmark; **[Practitioner]** = vendor docs or experienced-practitioner advice, not controlled tests; **[Inference]** = my reasoning for this sim.

Observed diagnostic points in the current prompt (from reading agents.py), used below:
- D1. The output schema is `{firm_id, market_id, target, op, value, note}`: the number (`value`) is emitted *before* the justification (`note`), and there is no field that states the mechanism (what kind of thing happened) before a target is chosen.
- D2. The prompt lists all 16 targets with docs, plus ~10 rules, mostly as prohibitions ("Never use wildcard for...", "not a free 'capacity' or 'appeal' multiplier"). There are no worked examples. The rule about invest_* sits near the end of the rule block.
- D3. Nothing tells the model that configured growth (3%/yr) is already applied, nor what unit a firm's stated "EUR 50k" or "20M" means relative to "EUR million".
- D4. One call does everything: read state + moves + 5 scenarios, decide mechanisms, choose targets, invent magnitudes, for all scenarios at once (~3,500 tokens in, ~750 out).
- D5. Validation (effects.py) is accept/clip/reject only. Rejections are logged but never fed back to the model; there is no re-ask, no reclassification and no unit normalisation.

---

## 1. Structured outputs / constrained decoding: accuracy vs format, and field order

### Takeaway
The "JSON hurts reasoning" result (Tam et al. 2024) is largely an artefact of weak prompts and parsing: with matched prompts and a reasoning field placed before the answer, constrained JSON matches or slightly beats free text on 8B models, while some losses persist on some tasks for some models (GPT-4o-mini on state tracking). For a classification-heavy translator, use schema-constrained output with free-text reasoning fields *first*, enums for every categorical field, and treat schema compliance as necessary but not sufficient (values can still be wrong).

### Cited Findings
- **[Empirical] Rebuttal by .txt (Outlines authors).** Re-running Tam et al.'s tasks on Llama-3-8B-Instruct with identical prompts across conditions, structured generation was ahead on all three: GSM8K 0.77 -> 0.78, Last Letter 0.73 -> 0.77, Shuffled Objects 0.41 -> 0.44. They attribute Tam et al.'s losses to: different prompts for NL vs JSON conditions; a JSON prompt that never showed the schema; conflating "JSON mode" (no guarantees) with constrained generation; and an LLM answer-parser that was itself error-prone (Last Letter: strict regex 0.35, LLM parser 0.57, tuned regex 0.61). Their recommendations: same prompt for both, a one-shot example in the target format, reasoning field before the answer field, verify the schema is in the prompt. — [dottxt, "Say What You Mean"](https://blog.dottxt.ai/say-what-you-mean.html)
- **[Empirical, independent replication] Castillo, "Say what you mean... sometimes".** Llama-3-8B (3-shot, fixed prompts): unstructured vs structured GSM8K 79.98 vs 79.45, Last Letter 74.00 vs 78.00, Shuffled Objects 42.68 vs 43.90 (rebuttal holds). GPT-4o-mini: GSM8K all formats within ~2 points (NL 94.3, JSON-schema 93.5); but Shuffled Objects NL 95.1 vs function-calling 79.7 / JSON-mode 81.7 / JSON-schema 89.8 (0-shot), and at 3-shot 92.7 vs 69.5/62.6/65.9. Function calling needed up to 3 retries for parse errors. Conclusion: effect depends on task x model x prompt; run your own eval. — [Castillo 2024/25](https://dylancastillo.co/posts/say-what-you-mean-sometimes.html)
- **[Empirical] "Thinking Before Constraining" (arXiv 2601.07525, 2026).** Let the model reason unconstrained until a trigger token (e.g. `{`), then switch to schema-constrained decoding for the answer. Reported gains vs the two-step NL-to-Format baseline: Llama-3-8B DDXPlus 12.0 -> 30.0, Gemma2-9B DDXPlus 22.9 -> 50.1, Gemma2-9B MultiFin 70.0 -> 86.9; cost ~10-20 extra tokens. Failure mode: premature trigger (a brace inside reasoning forces an early answer), worst for small models; on Qwen3-1.7B GSM8K it underperformed NL-to-Format (59.0 vs 73.8). — [arXiv 2601.07525](https://arxiv.org/html/2601.07525v1)
- **[Empirical/vendor] OpenAI Structured Outputs.** gpt-4o-2024-08-06 with strict schemas: 100% schema adherence on OpenAI's complex-schema eval vs <40% for gpt-4-0613; training alone gave 93%, constrained decoding closed the rest. Explicit limitation: "the model can still make mistakes within values". Supports enums, `anyOf`, nullable types, `additionalProperties: false`. Their examples include a separate `reasoning_steps` field ahead of the final answer, stated to improve answer quality. — [OpenAI, Introducing Structured Outputs](https://openai.com/index/introducing-structured-outputs-in-the-api/)
- **[Practitioner] Anthropic prompting docs.** For manual chain-of-thought, have the model put the final answer in a separate tag (`<answer>`) after its reasoning so it can be extracted; use structured formats (JSON) to make schema requirements explicit. — [Anthropic, Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/multishot-prompting)

### Inferences
- **Fix D1 cheaply: reorder fields so the justification precedes the number.** Autoregressive models commit token by token; with `value` before `note`, the note rationalises an already-chosen number. Proposed per-effect order: `evidence` (quote from narrative) -> `mechanism` (enum) -> `firm_id` -> `target` (enum) -> `op` -> `amount_text` (verbatim money string if any) -> `value`. Same tokens, different order; consistent with every source above.
- **Use enums for `target`, `op`, `firm_id`, `market_id`, and the new `mechanism` field** via provider JSON-schema mode where available. The sim's target choice is a classification problem, exactly the regime where Tam et al. *and* their critics agree constraints help.
- Keep magnitudes out of free reasoning where possible (sibling note's tier/catalogue proposal); if the LLM must output a number, give it a bounded enum of allowed multipliers (e.g. 0.9, 0.95, 0.98, 1.02, 1.05, 1.1) rather than a free float, which also makes "mul 1.0" filler impossible to express (problem 7).
- Run the eval set (~20 situations, per llm-run-review.md) in both "schema-constrained" and "JSON-in-prompt + parse" modes; Castillo shows the direction can flip by model.

### Gaps
- I did not verify which OpenRouter providers serving mistral-nemo honour `response_format: json_schema` strictly (vs JSON mode only). This decides whether enums are enforced by decoding or only by the validator.
- No study found on field order *within* numeric-effect schemas specifically; the reasoning-first rule is supported by general reasoning tasks and vendor advice, not a direct test on this task type.

---

## 2. Few-shot worked examples: how many, which, in what order, and over-copying

### Takeaway
Examples are the most reliable lever for format and mapping behaviour, but in-context models copy labels and values from examples, favour the most frequent and the most recent example answers, and are highly sensitive to order. For this translator: 3-5 short, contrastive examples that each demonstrate a *different mapping rule*, include at least one "no effect" and one "investment -> invest_*" case, balance target labels, and use example magnitudes that are visibly derived from the state (so the model learns the rule, not the number).

### Cited Findings
- **[Empirical] Calibrate Before Use (Zhao et al., ICML 2021).** Three biases: *majority label* (in 4-shot LAMA, 50.2% of predictions repeated one of the example answers vs 24.7% correct repeat rate); *recency* (prompt P P P N -> ~90% "Negative" predictions; over-prediction of an example's answer rose from 8.5% for the first example to 16.1% for the fourth); *common token* (frequent tokens favoured). Permuting the same 4 examples moved SST-2 accuracy from 54.3% to 93.4% (GPT-3 2.7B); variance stayed high at 16 shots. Contextual calibration gave up to +30 points. — [arXiv 2102.09690](https://ar5iv.labs.arxiv.org/html/2102.09690)
- **[Empirical] Copy bias.** "Most of the errors in these few-shot ICL tasks stem from copying" an example's label; pruning identified copying neurons raised 1-shot accuracy 0.24 -> 0.53 (GPT2-Small). Small models, so magnitude is indicative only. — [Ali et al., arXiv 2410.01288](https://arxiv.org/html/2410.01288v2)
- **[Empirical] Judge few-shot instability.** Luo et al. found evaluator few-shot performance unstable when changing labels, order, or count (summarised by Yan, no numbers). Zheng et al.'s judge consistency gains from few-shot are already in the sibling note. — [Eugene Yan, Evaluating LLM-evaluators](https://eugeneyan.com/writing/llm-evaluators/)
- **[Empirical] Castillo:** for GPT-4o-mini, 3-shot generally *lowered* GSM8K and Last Letter scores vs 0-shot. More examples are not automatically better. — [Castillo](https://dylancastillo.co/posts/say-what-you-mean-sometimes.html)
- **[Practitioner] Anthropic:** "Include 3-5 examples for best results"; make them relevant (mirror the real use), diverse ("cover edge cases and vary enough that Claude doesn't pick up unintended patterns"), and wrap them in `<example>`/`<examples>` tags so they are not confused with instructions. Explain *why* a rule exists ("Claude can generalize from the explanation"), and say what to do rather than only what not to do. — [Anthropic docs](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/multishot-prompting)
- **[Practitioner] .txt:** include a one-shot example matching the target format *and input size*. — [dottxt](https://blog.dottxt.ai/say-what-you-mean.html)

### Inferences
- **Problem 1 (never invest_*) is a textbook majority/common-label effect**: with no examples, the model falls back to the frequent, simple pattern (appeal/capacity `mul 1.1`). At least one example must show "firm spends EUR X on R&D -> `invest_knowledge add X`, *no* appeal multiplier", with the reason written next to it ("the stock produces appeal later").
- **Proposed example set (3-4, each one rule):**
  1. Investment with stated amount -> invest_* with converted amount; contrast line showing the rejected wrong mapping (appeal x1.1) and why. Use an odd amount (e.g. EUR 7.5m) so the model cannot treat a round number as the default.
  2. Unit trap: move says "EUR 50k" -> `amount_text: "EUR 50k"`, `value: 0.05` (EUR m). Teaches unit conversion explicitly (problem 4).
  3. Status-quo / demand scenario -> `effects: []`, with the reason "configured growth of 3%/yr is already applied; do not add expenditure effects for normal growth" (problems 2, 5, 7).
  4. A genuine exogenous shock (e.g. supplier outage -> capacity mul 0.9 for one firm) so the model sees when free multipliers *are* legitimate.
- **Guard against value copying:** vary magnitudes across examples, express them as derived ("~1/4 of monthly revenue = {rev/4}") and render the actual numbers from code at prompt-build time, so example values change with the calibration and are not a fixed anchor. Rotate or shuffle example order across eval runs to detect order sensitivity (cheap with mistral-nemo).
- Balance labels: across the examples, do not let one target dominate; put the most important case (investment routing) neither only first nor only last, and re-test with permutations.
- Rewrite prohibitions as positive routing rules with reasons (D2): e.g. "Money a firm chooses to spend on capacity or R&D goes to invest_capacity / invest_knowledge, because the simulation's stocks turn it into capacity/appeal after a lag; a multiplier would give the benefit for free."

### Gaps
- No study found specifically on numeric-value copying from examples in structured extraction (as opposed to label copying in classification). The anchoring evidence in the sibling note is the closest support.
- No evidence found on optimal example count for small (12B) models on structured mapping; 3-5 is vendor advice.

---

## 3. Decomposition: classify-then-quantify, mechanism-first schemas, CoT, one call vs several

### Takeaway
Judges are more accurate when each call judges one dimension with specific criteria, and when the categorical decision (what mechanism, which target) is made and checked before any magnitude. Instruction-following degrades with the number of simultaneous instructions and later instructions are dropped first, so the current single mega-call (16 targets, ~10 rules, 5 scenarios, all magnitudes) is in the regime where small models omit rules.

### Cited Findings
- **[Practitioner + Empirical] One dimension per prompt.** Yan: scoring one criterion per prompt usually beats scoring several at once; EvalLM (Kim et al., CHI 2024): specific, refined criteria had the highest agreement with human annotators, general criteria the lowest. — [Eugene Yan](https://eugeneyan.com/writing/llm-evaluators/)
- **[Empirical] CoT before judgment.** Constitutional AI (Bai et al.) found CoT improved evaluator accuracy; Doddapaneni et al. (2406.13439): simple direct scoring with CoT beat more elaborate rubric strategies; Verga et al.: GPT-4 "over-reasoned" and injected outside knowledge, mitigated by a "don't overthink" instruction. — [Eugene Yan](https://eugeneyan.com/writing/llm-evaluators/)
- **[Empirical] Instruction load (IFScale, arXiv 2507.11538, NeurIPS 2025).** Near 100% compliance at 10 instructions; at 500 instructions the best model (gemini-2.5-pro) reached 68.9%, gpt-4.1 48.9%, gpt-4o 15.4%, claude-3.5-haiku 8.5%, llama-4-scout 6.7%. Smaller/older models show *exponential* early decay. Primacy bias: later instructions violated more often; dominant error is omission, not modification. Caveat: single task, keyword-inclusion instructions. — [arXiv 2507.11538](https://arxiv.org/html/2507.11538v1)
- **[Empirical] "When Instructions Multiply" (arXiv 2509.21051)** also measures multi-instruction following (surfaced, not read). — [arXiv 2509.21051](https://arxiv.org/html/2509.21051v1)
- **[Empirical] Two-step reason-then-format matches unconstrained reasoning** (Tam et al.; numbers in sibling note) and the trigger-switch variant improves on it (Section 1). — [arXiv 2601.07525](https://arxiv.org/html/2601.07525v1)

### Inferences
- **Mechanism-first schema (single call, cheap first step).** Per scenario: `{scenario_id, reasoning, firm_events: [{firm_id, mechanism: enum[invest_capacity_spend, rd_spend, marketing_spend, cost_programme, external_shock_cost, external_shock_demand, external_shock_capacity, legal_or_contract_money, none], evidence, amount_text}], effects: [...]}`. Code then enforces mechanism -> allowed-target mapping (e.g. `rd_spend` may only produce `invest_knowledge`; `none` produces nothing). The model makes a classification (where it is relatively strong); the routing table lives in code.
- **Two-call split (if the eval set shows the single call still misroutes):** Call A (classifier, per move/scenario): mechanism + evidence + amount_text, enum-constrained. Call B (quantifier) or code: magnitude, ideally from the catalogue tiers proposed in the sibling note. Separate calls also shorten each prompt below the instruction-load danger zone. Cost is negligible at the observed 0.0008 USD per 3-round run.
- **Split by scenario** (one call per scenario, 5 calls instead of 1) is the other obvious decomposition: smaller context, no cross-scenario contamination (the same market_access x1.02 appearing in every scenario of round 3 looks like within-call copying). Trade-off: the model loses the contrast between scenarios. Test both on the eval set.
- **Move the most-violated rules to the top** (primacy bias): investment routing and "growth already applied" should precede the target glossary, not follow it (D2). Trim the target list shown to the evaluator: hide exogenous targets that the evaluator should rarely touch (interest rate, fx) unless the scenario is tagged as a macro shock.

### Gaps
- No controlled study found comparing one-call vs multi-call pipelines for structured numeric extraction at 7-12B scale; the recommendation rests on instruction-load and single-criterion-judge evidence.

---

## 4. Code-side guards: "LLM proposes, code disposes", validators with re-ask, deterministic post-processing

### Takeaway
Schema-level constraints guarantee shape, not meaning; semantic errors (wrong target, wrong unit, restated growth) need code validators. Best practice is a layered pipeline: constrained decoding -> deterministic normalisation and reclassification rules -> semantic validators that return *specific* error messages -> one or two re-asks with those messages -> deterministic fallback. Check-in-code anything checkable in code; reserve LLM validators for genuinely semantic checks.

### Cited Findings
- **[Practitioner/tooling] Instructor re-ask.** Pydantic validators raise `ValueError`; on failure Instructor appends the failed response plus a correction request listing the errors ("Please correct the function call; errors encountered: ...") and retries up to `max_retries`; the same loop catches JSON decode errors. Validators can receive runtime `context` (e.g. check that a quoted span actually occurs in the source text). LLM-based validators (`llm_validator`) cost extra calls; for format/substring rules use plain code validators. — [Instructor, Re-ask validation](https://python.useinstructor.com/concepts/reask_validation/)
- **[Empirical] Retries inflate apparent format scores**: function calling needed up to three retries for parse errors in Castillo's runs, which "may have helped its scores". Report first-pass and post-retry rates separately. — [Castillo](https://dylancastillo.co/posts/say-what-you-mean-sometimes.html)
- **[Empirical/vendor] Values can be wrong even when the schema is 100% satisfied.** — [OpenAI](https://openai.com/index/introducing-structured-outputs-in-the-api/)
- **[Practitioner] Parse with defined patterns, not another LLM**: a tuned regex beat an LLM parser (0.61 vs 0.57). — [dottxt](https://blog.dottxt.ai/say-what-you-mean.html)
- **[Practitioner] Binary/categorical checks over numeric scores**; EvalGen (Shankar et al.) implements criteria as code assertions or LLM prompts and observes "criteria drift", so the rules set should be refined from graded outputs. — [Eugene Yan](https://eugeneyan.com/writing/llm-evaluators/); [Hamel Husain, evals FAQ](https://hamel.dev/blog/posts/evals-faq/)

### Inferences (concrete guard list for effects.py, in pipeline order)
1. **Unit normaliser (deterministic, before validation):** regex over move text and `amount_text` for `(EUR|€)?\s*([\d.,]+)\s*(k|thousand|m|mn|million|bn|billion)?`; convert to EUR m; if the LLM `value` differs from the parsed amount by >=10x, overwrite with the parsed amount and flag `unit_fixed`. Out-of-range amounts (e.g. < 0.1 or > investment cap) flagged, not silently clipped. Fixes problem 4.
2. **Investment reclassifier (rule-based):** if a firm's move contains spend verbs + R&D/capacity keywords + an amount, and the scenario has `appeal`/`capacity`/`marginal_cost` multipliers > 1 for that firm with no `invest_*`, replace them with `invest_knowledge`/`invest_capacity` at the normalised amount (this is the review doc's "investment detector"). Log every rewrite so the eval set can measure how often code had to step in (a prompt-quality metric).
3. **Growth double-count guard:** reject `expenditure mul > 1` and `growth_pct_yr add > 0` unless the scenario's mechanism is `external_shock_demand` with evidence naming a non-trend cause; reason string fed back on re-ask.
4. **Status-quo guard:** the scenario flagged as status quo (generator should emit a flag, not rely on title matching) may carry no firm-level permanent multipliers.
5. **No-op filter:** drop `mul` within ±0.5% of 1 and `add` within ±1e-3 (problem 7). With an enum of allowed multipliers this disappears.
6. **Mechanism-target consistency:** reject effects whose target is not allowed for the declared mechanism.
7. **Re-ask once** with the concatenated specific reasons (the current `rejected[].reason` strings are already good feedback text), only for the affected scenario; on second failure keep the code-repaired version or `effects: []`, never an unchecked LLM output. Record first-pass validity separately.
8. Keep the existing clip limits and cash gate as the last line.
- This is the "LLM proposes, code disposes" pattern: the LLM supplies classification + evidence + raw amounts; code owns units, routing, growth, and limits. Concordia's grounded-variable components (sibling note) are the simulation-literature precedent.

### Gaps
- I found no published measurement of re-ask success rates for semantic (not format) failures with small models; Instructor docs describe the mechanism only. The eval set should measure it.

---

## 5. Consistency: sampling/self-consistency, and judge biases relevant to a translator

### Takeaway
Aggregating several samples (median on numbers, majority on categories) reduces variance cheaply, and numeric outputs from LLM judges cluster and plateau, so categorical labels are more stable than fine-grained numbers. Bias taxonomies beyond position/verbosity matter here: authority (fake citations, confident numbers), distraction (irrelevant content), sentiment, and bandwagon all have analogues in persuasive firm moves and success-biased scenario titles.

### Cited Findings
- **[Empirical] Self-consistency (Wang et al., ICLR 2023):** sampling multiple reasoning paths and majority-voting the final answer improved chain-of-thought accuracy substantially (e.g. GSM8K +17.9 points for PaLM-540B). — [arXiv 2203.11171](https://arxiv.org/abs/2203.11171)
- **[Empirical] Judge sampling in practice:** G-Eval weighted scores by token probabilities and, for GPT-4 (no logprobs), averaged 20 samples; Cohen et al.'s 3-round majority voting beat single-round; a panel of three smaller judges correlated better with humans than GPT-4 alone at ~1/7 the cost (Verga et al.). — [Eugene Yan](https://eugeneyan.com/writing/llm-evaluators/)
- **[Empirical] Numeric judge outputs are unstable:** Arize's 2024 and 2025 tests (GPT-5-nano, Claude Opus 4, Qwen3-235B, o3) found numeric scores plateau, jump discontinuously, and put very different inputs on the same value; changing scale (1-10, 0-1, -1..1) did not fix it; letter grades reduced variance but collapsed into a few bins; reasoning models (o3) were tighter but costlier. Recommendation: binary/categorical labels; look at distributions across repeated runs. — [Arize, Binary vs score evals](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/)
- **[Empirical] Leniency / low defect recall:** gpt-3.5 identified >95% of consistent summaries but only 30-60% of inconsistent ones (Luo et al.); Shepherd: GPT-4 gave alpaca-7b mean 4.7 vs humans' 2.9. Judges tend to say "fine". — [Eugene Yan](https://eugeneyan.com/writing/llm-evaluators/)
- **[Empirical] CALM bias taxonomy (Ye et al., "Justice or Prejudice?", arXiv 2410.02736):** 12 biases incl. authority, bandwagon, distraction, sentiment, self-enhancement, CoT, refinement-aware. Robustness rates: authority 0.66 (ChatGPT) to 0.87 (GPT-4-Turbo, Claude-3.5); distraction 0.713-0.878; sentiment ~0.65-0.80 (models prefer neutral content; fear/anger largest effects); position bias grows with more candidates, most models <0.5 robustness with 3-4 options. Claude-3.5 generally most resilient. — [arXiv 2410.02736](https://arxiv.org/pdf/2410.02736)
- **[Survey]** Gu et al. 2024, "A Survey on LLM-as-a-Judge", catalogues these biases and mitigations (surfaced, not read in full). — [arXiv 2411.15594](https://arxiv.org/html/2411.15594v4)

### Inferences
- **Self-consistency for the evaluator:** run the classifier step 3-5 times at temperature ~0.7, majority-vote the `mechanism` and `target` per firm-event, take the median of any residual numeric value; use the disagreement rate as an uncertainty flag (route high-disagreement cases to the code fallback or a stronger model). At ~750 output tokens per call this is still well under a cent per round with mistral-nemo.
- Self-consistency reduces variance, not bias: if all samples share the "appeal x1.1" habit, the vote locks it in. Bias fixes are Sections 2-4.
- **Translator-specific bias analogues:** *authority/anchoring* — confident numbers in moves ("EUR 50k") pull the value (mitigated by unit normaliser + code pricing); *sentiment/success framing* — titles like "R&D Bears Fruit" invite positive effects, so show the evaluator narratives without generator titles, or neutral IDs; *position/recency across scenarios* — shuffle scenario order between samples, which also exposes within-call copying; *leniency* — evaluator rarely produces negative or zero effects, so the eval set should include scenarios where the correct answer is `[]` or negative and score recall on those.
- Prefer categorical outputs (mechanism, tier, allowed-multiplier enum) over free floats, consistent with the Arize plateau findings.

### Gaps
- No study found on self-consistency specifically for structured multi-field extraction (how to vote over lists of effects); vote per (scenario, firm, mechanism) key is my proposal.

---

## 6. Cheap vs strong models: instruction-following degradation and one-role upgrades

### Takeaway
The evaluator is the role with the most simultaneous rules and the highest cost of error (its output moves the state), so it is the natural candidate for a stronger model while firm strategists and the generator stay cheap. Mistral-NeMo's published IFEval (~0.63) sits well below current mid-tier models, and multi-instruction benchmarks show small/older models decay fastest as rule count rises. A stronger model is not a substitute for guards: even frontier models drop rules at high instruction density.

### Cited Findings
- **[Empirical] Mistral-NeMo-12B-Instruct:** MT-Bench (dev) 7.84, IFEval-v5 0.629 (NVIDIA model card). — [Hugging Face, nvidia/Mistral-NeMo-12B-Instruct](https://huggingface.co/nvidia/Mistral-NeMo-12B-Instruct)
- **[Empirical] IFEval** (Zhou et al. 2023) measures verifiable instructions ("answer in JSON", "include keyword X"); it is the standard instruction-following benchmark. — [arXiv 2311.07911](https://arxiv.org/pdf/2311.07911)
- **[Empirical] IFScale decay shapes** (Section 3): small/older models (gpt-4o, claude-3.5-haiku, llama-4-scout) show exponential decay at low instruction density; reasoning models hold near-perfect to ~150 instructions. — [arXiv 2507.11538](https://arxiv.org/html/2507.11538v1)
- **[Empirical] Panels of small judges** can beat one large judge at lower cost (Verga et al.); finetuned small judges degrade sharply out of distribution (Huang et al.), while general GPT-class models did not. — [Eugene Yan](https://eugeneyan.com/writing/llm-evaluators/)
- **[Empirical] Bias robustness differs by model** (CALM: Claude-3.5 and GPT-4o generally more robust); small models anchor more (sibling note). — [arXiv 2410.02736](https://arxiv.org/pdf/2410.02736)
- **[Empirical] Reasoning models give tighter numeric judgments at higher cost; for categorical labels non-reasoning judges often perform similarly.** — [Arize](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/)

### Inferences
- **Decision rule:** upgrade the evaluator only if, after the schema/example/guard changes, the eval set still shows low invest_* routing or high code-rewrite rates. Compare (a) mistral-nemo + guards, (b) mistral-nemo x5 self-consistency + guards, (c) one mid-tier model + guards. Option (b) tests whether variance or bias is the problem; if (b) fails and (c) passes, bias/capability is the issue.
- **Cascade option:** cheap model first; escalate to a stronger model only for scenarios where samples disagree, the validator rejected effects, or the reclassifier had to rewrite. Most rounds stay cheap.
- If the classification-plus-catalogue design is adopted (sibling note), the evaluator's task becomes mostly enum classification, the regime where small models do best; the case for a stronger model then weakens.

### Gaps
- I did not find a recent, single-source IFEval leaderboard comparing mistral-nemo with current cheap alternatives on equal footing; cross-model numbers come from different reports and harness versions and should not be compared too precisely.
- No benchmark specific to "structured numeric translation" exists that I found; the project's own ~20-situation eval set is the only valid comparison.
