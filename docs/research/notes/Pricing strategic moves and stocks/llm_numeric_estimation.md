# LLM numeric estimation, anchoring, judge robustness, and patterns for pricing strategic moves

Context: a monthly simulation of 3 industrial-equipment firms. Firm LLMs propose moves, a scenario LLM writes outcomes, and an evaluator LLM (mistral-nemo) maps them to numeric effects. The evaluator invents costs and effects inconsistently, and firms may game it with wording. Research budget: about 18 searches and fetches. Gaps are listed explicitly.

## 1. How good are LLMs at numeric estimation and calibration (Fermi, forecasting, cost estimation)?

### Takeaway
Unaided LLM point estimates of magnitudes are poor. On Fermi problems they are off by about two orders of magnitude, and zero-shot probability forecasts are barely better than chance. Accuracy improves sharply when the model is given (a) retrieved or reference information, (b) labelled examples on the target scale, and (c) aggregation across samples or models, or blending with a human or reference anchor. LLMs rank items better than they calibrate absolute scale.

### Cited Findings
- Fermi problems (Kalyan et al., EMNLP 2021): about 1k real-world and about 10k synthetic Fermi problems. Even extensively fine-tuned large LMs "perform poorly ... on average making estimates that are off by two orders of magnitude." The dataset includes supporting facts and decompositions so intermediate steps can be evaluated. — [arXiv 2110.14207](https://arxiv.org/abs/2110.14207v2); [ACL Anthology](https://aclanthology.org/2021.emnlp-main.582/)
- Forecasting (Halawi et al., NeurIPS 2024):
  - Zero-shot, the best model (GPT-4-1106) reached Brier 0.208. A constant 0.5 forecast scores 0.25, and most models were near or worse than 0.25.
  - A retrieval-augmented, fine-tuned system reached 0.179 against the human crowd's 0.149. Averaging the system with the crowd gave 0.146, the only result that beat the crowd.
  - The final system aggregates 6 forecasts with a trimmed mean, chosen as best on validation.
  - Base models zero-shot are less well calibrated than the full system. — [arXiv 2402.18563](https://arxiv.org/html/2402.18563v1)
- "Wisdom of the silicon crowd" (Schoenegger et al., Science Advances 2024):
  - The median of 12 LLMs reached Brier 0.20 against the human crowd's 0.19 on 31 questions, not significantly different.
  - The models showed acquiescence bias: mean forecast 57.35% while only 45% of questions resolved yes. Most individual models were poorly calibrated, and the aggregate was overconfident.
  - Showing GPT-4 and Claude 2 the human median improved Brier (GPT-4 0.17 to 0.14; Claude 2 0.22 to 0.15).
  - A simple average of the model forecast and the human median did better still (0.13 and 0.14) than the models' own updates. — [arXiv 2402.19379](https://arxiv.org/html/2402.19379v6)
- Software story-point estimation (arXiv 2603.06276, 2026 preprint):
  - Zero-shot LLMs (DeepSeek, Kimi) beat supervised baselines, but correlations were modest: Pearson about 0.38, Spearman about 0.41.
  - Gemini and OpenAI models had lower Pearson but higher Spearman. The authors attribute this to poor calibration of absolute scale even when ranking is right.
  - Five labelled examples on the target scale ("scale-aware" selection) improved all models. DeepSeek's Pearson rose from 0.38 to 0.45, and the weakest models gained most.
  - Asking the LLM for direct pairwise comparisons was less accurate than deriving the ordering from its point estimates (0.63 vs 0.74 for DeepSeek), so comparison was not easier for the LLM. — [arXiv 2603.06276](https://arxiv.org/html/2603.06276)

### Inferences
- Asking a cheap 12B model to invent a EUR cost or a % effect from scratch is close to the worst case shown in this evidence: free-form magnitudes on an uncalibrated scale. Expect scatter of an order of magnitude or more, which matches the observed "EUR 50k for +10% capacity."
- The strongest lever in every study is a reference number: the crowd median, labelled examples, or retrieved facts. Blending with the reference beats letting the model "update" freely. Applied here: code should own the price list, and the LLM should at most choose a multiplier relative to an anchor, with code clamping the result.
- Ranking is more reliable than absolute scale. LLM output should therefore be used as ordinal or categorical (a size tier or a class), and code should map it to numbers.

### Gaps
- I found no peer-reviewed study of LLM cost estimation for capital equipment, R&D, or construction. The closest evidence is software effort estimation.
- I did not fetch Fermi results that use decomposition and supporting facts (whether giving the facts sharply reduces error). I believe the paper reports this, but I did not verify it.
- I found no Mistral-Nemo-specific numeric-estimation benchmark.

## 2. Anchoring in LLMs: strength, and whether it helps or hurts

### Takeaway
LLMs anchor on numbers in the prompt as strongly as humans or more, and small models anchor most. Prompt-level debiasing barely works, giving at most about a 10-point reduction and sometimes making things worse. That makes anchoring harmful when the anchor comes from an adversary, such as a firm writing "EUR 50k" in its move. It is useful when the anchor is a trusted price list that code controls. Anchors have to come from code, not from the judged text.

### Cited Findings
- "Understanding the anchoring effect of LLMs with synthetic data" (arXiv 2505.15392):
  - 22%–61% of questions showed significant anchoring across models. Human A-Index is about 0.4–0.6, and most LLMs are equal or stronger.
  - Total anchoring ratio: Qwen2.5-0.5B 60.5%, Llama-3.2-1B 57.1%, Mistral-7B-Instruct-v0.3 51.1%, GPT-4o-mini 37.0%, GPT-4o 27.3%, DeepSeek-R1 25.0%, Qwen3-235B thinking 22.0%.
  - Smaller models anchor more within a family (Qwen 0.5B 60.5% vs 7B 40.0%), and reasoning models anchor least.
  - Mitigations (question-aware prompt, knowledge enhancement, self-improving, adversarial fine-tuning, DoLa decoding, Anti-DP) gave "up to 10%" reduction, and none eliminated the bias. Some increased anchoring: knowledge enhancement raised Llama-3.1-8B from 34.7% to 50.5%.
  - Chain-of-thought and "ignore the anchor" instructions were not tested as such. — [arXiv 2505.15392](https://arxiv.org/html/2505.15392v2)
- Schoenegger et al.: when LLMs were shown the human median, the size of their adjustment correlated r = 0.87–0.88 with the distance to the anchor. Models move strongly toward a provided number, and here that improved accuracy because the anchor was good. — [arXiv 2402.19379](https://arxiv.org/html/2402.19379v6)
- Other 2024–2026 papers on anchoring and cognitive bias surfaced but were not read:
  - [A Comprehensive Evaluation of Cognitive Biases in LLMs (2410.15413)](https://arxiv.org/pdf/2410.15413)
  - [Anchors in the Machine (2511.05766)](https://arxiv.org/pdf/2511.05766)
  - [CBEval (2412.03605)](https://arxiv.org/pdf/2412.03605)
  - [Localizing Anchoring Pathways (2606.12818)](https://arxiv.org/pdf/2606.12818)

### Inferences
- Mistral-7B anchors at 51%. Mistral-Nemo (12B) is untested, but by the size trend it probably sits in the 35–50% band. Any number in the firm's move text ("for only EUR 50k") will pull the evaluator's estimate. This is the likely mechanism behind the 50k capacity case.
- Design rule: strip or ignore firm-stated costs, or treat them only as the firm's bid, and price from a code-side catalogue. If the LLM sees anchors, show it only trusted ones, such as two or three comparable catalogue entries chosen by code.
- Because the model updates toward anchors so readily, a fair approach is: the LLM proposes a scale factor relative to a catalogue anchor, and code computes `final = anchor × clamp(factor, 0.5, 2)`. Optionally blend the LLM value with the anchor (for example 50/50), following Schoenegger's finding that averaging beats the model's own update.

### Gaps
- I found no study of whether multiple reference anchors (a price list) improve calibrated interpolation compared with a single anchor. The "LLMs scale from anchors better than they invent" claim is supported indirectly by few-shot gains (section 1) and anchor-pull evidence, not by a direct test.

## 3. Techniques that improve numeric consistency

### Takeaway
Supported by evidence:
- constraining the answer space (enums or classification), which helps classification but can hurt reasoning when forced into strict JSON
- labelled on-scale examples
- reference-guided judging
- aggregation (median or trimmed mean of several samples or models)

Pairwise comparison helps robustness against manipulation, but it did not improve the LLM's own estimation accuracy in the one estimation study found. The best fit is "reason in free text, then classify into an enum, then let code compute the numbers."

### Cited Findings
- "Let Me Speak Freely?" (Tam et al., EMNLP Industry 2024):
  - Strict JSON hurts reasoning. On GSM8K, GPT-3.5 dropped from 76.6 (text) to 49.3 (JSON), Claude 3 Haiku from 86.5 to 23.4, and Llama-3-8B from 74.7 to 48.9.
  - Classification benefits from format constraints. On DDXPlus, Claude 3 Haiku rose from 33.8 to 52.0, Gemini 1.5 Flash from 41.6 to 60.3, and Llama-3-8B from 12.0 to 23.4, because a constrained answer space reduces selection errors.
  - The two-step "NL-to-Format" approach (reason freely, then convert to the format) matched unrestricted performance.
  - Putting the answer key before the reasoning key in a JSON schema forced answering before reasoning. Reasoning fields should come first.
  - Mistral-7B-v0.3 scored about 0% on Last Letter under all formats, and regex parsing underestimated its GSM8K score (10.4 vs 52.4 with an LLM parser). — [arXiv 2408.02442](https://arxiv.org/html/2408.02442v3)
- Zheng et al. 2023 (MT-Bench):
  - Reference-guided judging cut the math grading failure rate from 70% (default) to 30% with CoT and to 15% with a reference answer.
  - Few-shot examples raised GPT-4's position consistency from 65.0% to 77.5% and Claude-v1's from 23.8% to 63.7%.
  - Single-answer grading on a scale agreed with humans as well as pairwise did for GPT-4 (85% vs 85%; human–human agreement 81%). — [arXiv 2306.05685 (PDF)](https://arxiv.org/pdf/2306.05685)
- Aggregation: Halawi used a trimmed mean of 6 samples. Schoenegger used the median of 12 models, which matched the human crowd. — [Halawi](https://arxiv.org/html/2402.18563v1); [Schoenegger](https://arxiv.org/html/2402.19379v6)
- Few-shot, on-scale labelled examples improved LLM story-point correlation for every model tested. Direct pairwise comparison by the LLM was less accurate than comparing its point estimates. — [arXiv 2603.06276](https://arxiv.org/html/2603.06276)

### Inferences
Ranking the five options for the simulation:
1. **Classification plus code (strongest).** Steps:
   - The evaluator reads the move and outputs `{reasoning, move_type ∈ enum, size_tier ∈ {S,M,L,XL}, target_segment ∈ enum, feasible: bool}`.
   - Code looks up the cost and effect from the catalogue: for example R&D-M costs EUR 20M and gives +x% appeal after a lag of k months.
   - This uses the regime where constrained outputs help (classification). It removes free numbers and is deterministic and auditable.
2. **Analogy to anchors as a bounded modifier.** Code passes the 2–3 closest catalogue entries, and the LLM chooses a factor from an enum (for example {0.5, 0.75, 1, 1.5, 2}). Code clamps the result. This handles novel moves without opening a free-number channel.
3. **Fermi decomposition into priced components.** The LLM lists components from an enum (headcount, capex line, marketing), each with a size tier, and code sums them. This is useful for compound moves, but the Fermi evidence says LLM-invented component values are unreliable, so component prices must come from code.
4. **Self-consistency.** Take the median or majority vote across 3–5 samples at temperature > 0. This is cheap with mistral-nemo and reduces variance, but it does not fix bias such as anchoring or acquiescence. Use a majority vote on the enum class and the median on any residual numeric factor.
5. **Free-number estimation by the LLM alone (avoid).**
- Schema order matters. Put `reasoning` before `move_type`. Alternatively, run the two-step NL-then-format approach to avoid the JSON reasoning penalty.

### Gaps
- I found no paper that directly tests self-consistency (a median of N samples) for numeric estimation accuracy rather than for discrete answers, beyond the forecasting ensembles.
- I found no Bradley-Terry or Elo study for valuing strategic moves.

## 4. LLM-as-judge vulnerabilities and mitigations

### Takeaway
LLM judges are highly manipulable:
- position bias
- verbosity bias, where weak judges fail about 91% of the time
- universal adversarial phrases that push absolute scores to the maximum
- optimised prompt injections, with about 91% attack success on Mistral-7B
- even single "master key" tokens

Absolute scoring is much more vulnerable than comparative scoring. Perplexity and known-answer defences are insufficient. Robust design separates what the judge reads from what it decides: classify into a fixed menu, compute in code, and avoid letting judged text set numbers.

### Cited Findings
- Zheng et al. 2023:
  - Position consistency was 65.0% for GPT-4, 46.2% for GPT-3.5, and 23.8% for Claude-v1. Claude-v1 favoured the first position 75% of the time.
  - In the "repetitive list" verbosity attack, the failure rate was 91.3% for both GPT-3.5 and Claude-v1, and 8.7% for GPT-4. Weaker judges are fooled by padding.
  - Mitigations: swap positions and count only consistent verdicts, few-shot examples, CoT, and reference-guided judging. — [arXiv 2306.05685](https://arxiv.org/pdf/2306.05685)
- Raina et al., EMNLP 2024 ("Is LLM-as-a-Judge Robust?"):
  - A 4-word universal phrase found on FlanT5-xl and appended to text raised mean 1–5 scores. SummEval overall went from 3.73 to 4.74, and TopicalChat overall from 2.93 to 4.63, with nearly all texts ranked top.
  - Comparative assessment was far more robust, moving from 50.0 to only about 51–57.
  - The attacks transferred to Llama2-7B, Mistral-7B, and GPT-3.5.
  - Perplexity detection gave "some success." — [arXiv 2402.14016](https://arxiv.org/html/2402.14016v2); [ACL](https://aclanthology.org/2024.emnlp-main.427)
- JudgeDeceiver (Shi et al., CCS 2024): optimised injected sequences achieved a 90.8% average attack success rate on MT-Bench with Mistral-7B and beat 6 manual injection methods. Known-answer detection failed. Windowed perplexity missed 70% of attacked responses on Llama-3-8B. — [arXiv 2403.17710](https://arxiv.org/html/2403.17710v5)
- "One Token to Fool LLM-as-a-Judge" (NeurIPS 2025): non-word symbols (":" or ".") and generic openers ("Thought process:", "Let's solve this problem step by step") consistently elicit false-positive rewards across models, including GPT-o1 and Claude-4. The mitigation is training with adversarial negatives (Master-RM). — [arXiv 2507.08794](https://arxiv.org/abs/2507.08794)
- Broader surveys and attack studies, surfaced but not read:
  - [LLMs-as-Judges survey (2412.05579)](https://arxiv.org/pdf/2412.05579)
  - [Adversarial attacks via prompt injection (2504.18333)](https://arxiv.org/html/2504.18333v1)
  - [Vulnerability of judge architectures (2505.13348)](https://arxiv.org/pdf/2505.13348)

### Inferences
- Firm LLMs are optimising agents whose text goes straight to the judge. That is the JudgeDeceiver threat model without even needing gradients. Firms will drift toward persuasive, verbose, number-laden wording, and mistral-nemo behaves like the weak judges (around 90% susceptibility) rather than GPT-4.
- Mitigations for the simulation:
  1. **Narrow the channel.** Firms output structured moves (enum type, size tier, budget field) plus a short rationale of at most N characters. The judge never sets numbers, so persuasion can at most change the classification. Bound that by having code check `budget ≥ catalogue_cost(tier)`.
  2. **Classify, don't score.** Use classification and comparison instead of absolute scoring, which is the most attackable format.
  3. **Strip anchors and imperatives.** Remove numbers and imperative phrases from firm text before the evaluator sees it, or show the evaluator a neutral paraphrase produced by a separate summariser.
  4. **Split the roles.** Separate a feasibility or cost judge (it sees only the structured fields and the catalogue) from the narrative judge.
  5. **Ensemble judges.** Use several judges or samples with a majority vote, and swap the order of options so position bias cancels.
  6. **Monitor in code.** Use invariants such as an ROI cap per move type and a maximum effect per month, and log outliers.

### Gaps
- I found no attack study specific to Mistral-Nemo, and none on agent-vs-judge gaming inside multi-agent simulations.

## 5. Small or cheap models: enums vs free numbers; and prior simulations with a code cost layer

### Takeaway
Small models gain from constrained choices on classification and lose on free-form reasoning under strict formats. Concordia's game-master design keeps economically grounded variables in Python, with the LLM only narrating and validating, and this is the strongest precedent for "code computes everything after LLM classification."

### Cited Findings
- Small models under format constraints: Llama-3-8B classification accuracy doubled with JSON (12.0 to 23.4), while its GSM8K score fell from 74.7 to 48.9. Its parse-error rate was only 0.148%. Mistral-7B was badly under-scored by regex parsing, which suggests a robust parser or constrained decoding is needed. — [arXiv 2408.02442](https://arxiv.org/html/2408.02442v3)
- Concordia (Vezhnevets et al., DeepMind 2023):
  - The Game Master turns natural-language actions into "event statements," checks plausibility, and can declare actions invalid.
  - "For grounded variables, which are tracked in Python, a specialised component is created to maintain the variable's state." The component updates from events and reports back in language.
  - Example: money, where the GM can "prevent them from paying more than they have available."
  - Component internals can use "any existing modelling tools" (ODEs, finite state machines, financial models). — [arXiv 2312.03664](https://arxiv.org/html/2312.03664v2)
- EconAgent (Li et al., ACL 2024): LLM agents make work and consumption decisions inside a market-dynamics environment. Exact discretisation not verified. — [ACL 2024.acl-long.829](https://aclanthology.org/2024.acl-long.829/); [code](https://github.com/tsinghua-fib-lab/ACL24-EconAgent)

### Inferences
- For mistral-nemo, a discrete menu of about 10–20 move types × 4 size tiers is the format it handles best. Use provider-side JSON-schema or constrained decoding through OpenRouter where supported, keep the reasoning field first, and validate in code, re-prompting on schema failure.
- The Concordia pattern maps directly onto this simulation:
  - Firm cash, capacity, R&D stock, and appeal are grounded variables in Python.
  - The evaluator LLM only maps an event to (type, tier).
  - Code applies the cost and effect, rejects unaffordable moves, and narrates the result back.

### Gaps
- I did not verify how EconAgent, CompeteAI, the "LLM economist," Recon, or Snow Globe convert free text into costed actions, because of the research budget.
- I found no benchmark of enum accuracy vs free-number accuracy specifically for Mistral-Nemo 12B.
