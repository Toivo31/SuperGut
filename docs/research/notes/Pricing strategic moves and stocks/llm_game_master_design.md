# LLM game master / dungeon master design and evaluation (for the market-sim DM)

Scope note: these notes add literature and architecture evidence. The sibling report `/mnt/project-files/research/reports/Prompt engineering for simulation LLMs.md` already holds the generator prompt draft, the difficulty-scale idea with worked examples, the coverage rule (each funded move gets at least one shortfall scenario, at least one exogenous driver, one quiet scenario, the rest free), the fixture harness and the cost table. Where the evidence below supports or contradicts that report, it says so. Labels: [E] empirical result, [P] practitioner/position claim, [I] inference for our sim, [UNVERIFIED] not fetched this session (from prior knowledge; check the link before citing).

## 1. Research systems: how existing LLM game masters are built

### Takeaway
Every system that keeps an LLM narrator consistent with hard state does it the same way: the state lives in code, the LLM sees it rendered as text, and code (or a function call) validates or applies changes. Concordia is the closest analogue to our design, with grounded variables tracked in Python that the GM may not violate. The pure-narrative systems (Snow Globe, CALYPSO) report drift, invented actions and invented dice results as their main failures.

### Cited Findings
**Concordia (Vezhnevets et al. 2023, Google DeepMind)**
- The GM is responsible for "maintaining a consistent and grounded state of the world". It turns each agent's natural-language intention into an event statement, decides what each player observes, and decides the effect on grounded variables — [arXiv 2312.03664](https://arxiv.org/html/2312.03664v2)
- Grounded variables (e.g. money, inventory) are tracked in Python. The GM "determines the effect of the agents' actions on these variables, records them, and checks that they are valid". Invalid actions are rejected, e.g. a payment larger than the agent's funds — [arXiv 2312.03664](https://arxiv.org/html/2312.03664v2)
- GM components can use non-LLM tools (differential equations, state machines). The only requirement is that "they can represent their state in language" — [arXiv 2312.03664](https://arxiv.org/html/2312.03664v2)
- Component interface: `state`, `partial_state` (per-player view), `update`, `update_before_event`, `update_after_event`, `terminate_episode`. Call order per action: components update, then partial state goes to the agent as observation, then the agent acts, then `update_before_event`, then the GM reads `state` of all components, then a chain of thought writes the event statement, then `update_after_event` on all components — [arXiv 2312.03664, App. A.3](https://arxiv.org/html/2312.03664v2)
- Concurrent turn execution is faster but "often leads to inconsistencies". The paper gives no GM-specific validation tests; it recommends generalisation to real data as the gold standard, plus robustness checks and parsimony — [arXiv 2312.03664](https://arxiv.org/html/2312.03664v2)

**FIREBALL (Zhu et al., ACL 2023)**
- Nearly 25,000 unique D&D sessions from Discord recorded via the Avrae bot, pairing language, game commands and the underlying structured game state. Adding state information improved generation on automated metrics and human quality judgements; LLMs can generate executable Avrae commands, especially after fine-tuning — [ACL 2023.acl-long.229](https://aclanthology.org/2023.acl-long.229) / [arXiv 2305.01528](https://arxiv.org/abs/2305.01528v3)

**CALYPSO (Zhu et al., AIIDE 2023)**
- Three tools on Discord: Encounter Understanding (GPT-3 text-davinci-003, zero-shot), Focused Brainstorming (gpt-3.5-turbo private thread), Open-Domain Chat. Stat blocks and lore were pasted in as text; no live game state was read — [arXiv 2308.07540](https://arxiv.org/pdf/2308.07540)
- 71 players and DMs over four months. "Abstractive Understanding" prompt was judged helpful in 55 of 114 encounters vs. the conservative "Summarization" prompt helpful in 13 of 37 — [arXiv 2308.07540](https://arxiv.org/pdf/2308.07540)
- Failure modes: hallucinated mechanics (telepathic giant spiders, a winged frost salamander); summaries restating stat blocks; a repeated prompt phrase leaking verbatim into output (fixed by randomly varying wording); brainstorming thread inventing a stealth-check result instead of using the dice roller's output — [arXiv 2308.07540](https://arxiv.org/pdf/2308.07540)
- Conclusion: LLMs should assist rather than replace the DM; thematic commonsense must be explicitly prompted — [arXiv 2308.07540](https://arxiv.org/pdf/2308.07540)

**Function-calling GM, "You Have Thirteen Hours..." (Song et al., Wordplay 2024)**
- GPT-4 GM for *Labyrinth: The Adventure Game* with two function types: a dice-roll function (`activate_test`, resolves a test, no state change) and state functions (`create_npc`, `add_item`, `use_random_table`). Six variants compared — [arXiv 2409.06949](https://arxiv.org/html/2409.06949v1)
- Human ratings (7 raters, 1-5): consistency 4.388 with both function types vs 3.420 with no functions and 3.698 when GPT-4 updates state itself in text; interest 3.765 vs 2.795 — [arXiv 2409.06949](https://arxiv.org/html/2409.06949v1)
- State-update unit tests (30 tests) cut the other way: state-functions-only 0.461, both 0.422, LLM-written state 0.267. Authors attribute the drop to the model using a dice roll to resolve a challenge and then skipping the required state change — [arXiv 2409.06949](https://arxiv.org/html/2409.06949v1)

**Snow Globe (Hogan & Brennen, IQT Labs 2024)**
- Control LLM adjudicates each round with "Weave these plans into a cohesive narrative of what happens in the next month"; adding "Include unexpected consequences" made "nature" events easy to produce. State is just an ordered text history — [arXiv 2404.11446](https://arxiv.org/html/2404.11446v1)
- Reported failures: repeated output across moves, and narratives that drift from stated plans by inventing new player actions. No formal adjudication-quality evaluation; default model Mistral-7B-OpenOrca, zero-shot — [arXiv 2404.11446](https://arxiv.org/html/2404.11446v1)
- 20 runs per persona pairing: armed conflict in 1/20 (dove-dove), 4/20 (dove-hawk), 14/20 (hawk-hawk) — [arXiv 2404.11446](https://arxiv.org/html/2404.11446v1)

**Wargame literature**
- Lamparth et al. (AIES 2024): 214 national-security experts vs LLMs in a US-China crisis wargame. LLM responses can be more aggressive and are significantly affected by scenario changes; simulated team discussions "lack quality and maintain a farcical harmony"; no significant difference even for extreme traits ("pacifist", "aggressive sociopath") — [arXiv 2403.03407](https://arxiv.org/abs/2403.03407v4)
- Scoping review of 223 LM wargame studies: only 20 (about 9%) give LMs both creative-player and adjudicator roles; six recurring failure modes (escalation, unfaithful reasoning, prompt sensitivity, sycophancy, implicit world-state preferences, long-context incoherence), each said to "grow sharper when a single system can shape both the proposed action and its adjudicated consequence". Only 19 (8.5%) keep a human in the loop. In Cicero-style Diplomacy, negotiation "do[es] not affect adjudication, which can be automated" — [arXiv 2509.17192](https://arxiv.org/pdf/2509.17192)
- Epstein 2026 ("Thumb on the scale", unreviewed preprint): see section 3 — [arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)

**Benchmarks**
- RPGBench (NeurIPS 2025): Game Creation and Game Simulation tasks; objective checks on event mechanics and variable updates plus LLM-judge subjective scores. Finding: leading LLMs produce engaging stories but "struggle to implement consistent, verifiable game mechanics, especially in long or complex scenarios" — [arXiv 2502.00595](https://arxiv.org/abs/2502.00595)

**Not fetched this session [UNVERIFIED]**
- Callison-Burch et al. 2022, "Dungeons and Dragons as a Dialog Challenge for AI" (EMNLP 2022): D&D Beyond play-by-post corpus; game state helped next-utterance prediction — [arXiv 2210.07109](https://arxiv.org/abs/2210.07109) [UNVERIFIED]
- Zhou et al. 2023, "I Cast Detect Thoughts" (ACL 2023): theory-of-mind modelling of DM intents (G4C) — [arXiv 2212.10060](https://arxiv.org/abs/2212.10060) [UNVERIFIED]
- Gallotta et al. 2024, "Large Language Models and Games: A Survey and Roadmap" (IEEE Trans. Games): lists game master as an LLM role; flags hallucination and lack of state grounding — [arXiv 2402.18659](https://arxiv.org/abs/2402.18659) [UNVERIFIED]
- Hua et al. 2023, WarAgent: LLM country agents re-enacting WWI/WWII; not a GM design — [arXiv 2311.17227](https://arxiv.org/abs/2311.17227) [UNVERIFIED]
- Park et al. 2023, Generative Agents: memory stream, reflection, planning; no hard-state GM — [arXiv 2304.03442](https://arxiv.org/abs/2304.03442) (cited in sibling report)
- AI Dungeon, Hidden Door, Infinite Craft, ChatRPG: no primary design or evaluation documents found this session [gap].

### Inferences
- Our design (code computes odds from difficulty, stocks and budget coverage; a price list checks effects; Bertrand-Nash sets prices) is already the Concordia "grounded variable" pattern. What is missing is the Concordia step where code rejects an invalid change and tells the LLM why. Free effects, status-quo gifts and double-counted growth are all "grounded variable violations" that should be rejected at the boundary, not discouraged in prose [I].
- The Labyrinth result warns that giving the LLM a dice outcome can make it skip the state change it still owes. In our pipeline the equivalent is the effect mapper writing a "success" narrative without the paid cost. Keep a code check that every scenario's effects sum to no more than what the budget buys [I].
- Snow Globe's prompt ("weave plans into a narrative of next month, include unexpected consequences") is almost exactly our DM's job, run on a model of the same size class as mistral-nemo. Its reported failures (invented player actions, repetition) match ours [I].

### Gaps
- No primary sources found for AI Dungeon, Hidden Door or ChatRPG architecture or evaluations.
- Concordia's GM chain-of-thought prompt text is not in the paper; it lives in the GitHub code (`google-deepmind/concordia`), not read this session.

## 2. Architectural patterns: separating narrative from mechanics, outcome-first vs narrate-then-score, and fixing success bias

### Takeaway
The evidence favours "code decides, LLM narrates": LLM adjudicators are systematically lenient, and the more freedom the judge has, the less consistent and more generous its rulings. For our DM, the best-supported design is outcome-first: code samples or assigns the outcome band per move, and the LLM writes causes and side effects for that band. A free LLM-written set checked for coverage (the sibling report's revision) is a weaker version of the same idea.

### Cited Findings
- Leniency is systematic. On CoC-Seduce (22 models, zero-shot), LLM Keepers skipped a mandatory roll in about 1 in 10 cases (avg False Pass 9.26%) but almost never demanded an unnecessary roll (avg False Check 0.08%). "Models are systematically biased toward leniency." Persuasive framing raised failure: pseudo-logic 17.05% vs neutral 3.63%; GPT-5.4 reached 43.14% under pseudo-logic. Reasoning modes did not reliably help (DeepSeek-R1 16.48% FR) — [arXiv 2607.02802](https://arxiv.org/pdf/2607.02802)
- Adjudicators are more generous than players expect. On 378 replayed wargame actions with fixed dice, players' stated odds averaged 0.585 success; rulebook 0.743, four-judge panel 0.754, free-form Opus 0.745, free-form Gemini 0.672 — [Epstein 2026, arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)
- Freedom costs consistency. Re-running the same judge changed 2.9-6.1% of outcomes under Semi-Rigid (rulebook baseline, judge may adjust with stated reason) but 13.5-15.9% under Free (judge sets difficulty). A judge swap changed 7.9% (Semi-Rigid) vs 17.5% (Free) — [arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)
- Epstein's recommendations: choose the adjudication method before the model; split scoring into a deterministic ledger for checkable items plus a judge for the rest, and report the judge's share; use median-based panels and treat abstention as its own state; publish a noise floor from a repeat run — [arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)
- Negative content is under-produced. Moral RolePlay (800 characters): role-play fidelity falls monotonically from 3.21 (moral paragons) to 2.62 (villains); negative traits get the largest penalty; models replace subtle manipulation with "superficial aggression"; reasoning did not help (villains 2.59 to 2.57) — [arXiv 2511.04962](https://arxiv.org/html/2511.04962v2) (ACL Findings 2026)
- LLM multi-agent discussions show "farcical harmony", and persona traits do not change outcomes — [Lamparth et al.](https://arxiv.org/abs/2403.03407v4). This contradicts "tell the DM to be pessimistic" as a fix.
- But LLM wargame players can also be more aggressive than humans — [Lamparth et al.](https://arxiv.org/abs/2403.03407v4). The bias is toward the model's prior, not uniformly toward good news, so calibrate to base rates rather than invert the bias (agrees with the sibling report).
- When a single model controls both action and consequence, failure modes compound — [arXiv 2509.17192](https://arxiv.org/pdf/2509.17192)
- Dice as a function call prevents "dice roll deadlock" and raised human-rated consistency (4.388 vs 3.420) — [arXiv 2409.06949](https://arxiv.org/html/2409.06949v1)
- CALYPSO's LLM invented a dice result rather than using the roller's — [arXiv 2308.07540](https://arxiv.org/pdf/2308.07540). Never let the narrator write a number code owns.
- Vendor/practitioner: re-ask with validator messages is the standard pattern; models rarely self-correct without external feedback — see sibling report (Huang et al. [arXiv 2310.01798](https://arxiv.org/abs/2310.01798)).

### Inferences
- **Outcome-first is better supported than narrate-then-score for us.** Narrate-then-score asks the lenient model to both write and judge; the CoC and Epstein results say it will drift toward success. Recommended flow [I]:
  1. DM call A (rating): free-text move → difficulty level (ordinal) + list of relevant stocks with direction (+/-), with a short reason per item. No scenarios.
  2. Code: odds per move from difficulty, stocks and budget coverage; then build an outcome grid: for 3-6 scenarios, assign each move a band (success / success at extra cost / partial / failure) so the set's band frequencies roughly match the odds (stratified, e.g. at least one non-success per funded move), plus one rival-reaction slot and one exogenous slot. Code-weighted sampling over the set then matches the odds.
  3. DM call B (narration): for each slot, write cause, rival reactions and side effects consistent with the given bands. Title last, neutral.
  4. Effect mapper → code check against price list (no free effects, status quo has zero effects, no price or market-growth effects).
  5. Decision model weights; one is sampled.
- **Tension with the sibling report's revision:** the revision keeps the DM free to choose outcomes and only checks coverage. The CoC and Epstein findings say free adjudication is both more lenient and 2-5x less consistent run to run. A middle path matching Epstein's "Semi-Rigid": code assigns bands; the DM may flag one slot to change band only with a stated reason, which code logs and caps. This keeps creativity in causes, rivals and side effects, where it matters for the demo [I].
- **Hide odds from the narrator.** If the DM sees "failure: 70%", it may soften the failure. Pass bands, not probabilities (agrees with the sibling report) [I].
- **Price talk and market growth:** move them out of the DM's vocabulary entirely; Concordia-style, render the Nash prices and the growth already applied as read-only state text "already computed, do not change", and have code reject any effect on those inputs [I].
- **Persuasion resistance:** our firm LLMs write the moves, and their free text is persuasive ("this low-risk, proven initiative..."). CoC shows pseudo-logic and authority framing raise leniency 3-5x. Strip or summarise adjectives before the rating call, or rate a neutral paraphrase (move, budget, target) [I].

### Gaps
- No study directly compares outcome-first vs narrate-then-score for LLM story or scenario sets; the inference is from adjudication-leniency studies.
- No study measures leniency for business/strategy moves specifically, or for 12B models (CoC tested 22 models, all large commercial or open frontier families).

## 3. Giving the DM a difficulty-rating ability

### Takeaway
Anchored, few-category scales with a rulebook baseline that the judge may adjust with a reason (Epstein's "Semi-Rigid") give the most self-consistent rulings. Judge-to-judge agreement can be raised by clarifying contested rubric clauses, but that does not raise agreement with humans, so anchors must be validated against human labels.

### Cited Findings
- Semi-Rigid adjudication (rulebook baseline, judge adjusts with stated reason) changed 2.9-6.1% of outcomes across repeat runs vs 13.5-15.9% for Free; rulebook alone gave 0.743 success vs players' 0.585 — [arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)
- Four-judge median panel moved 40 of 378 rulings but the pass count only by 8, because changes ran both ways; aggregate pass rates hide rating instability — [arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)
- Label-free rubric clarification raised inter-judge Krippendorff's alpha on SummEval from 0.577 to 0.646 but left human agreement unchanged (Kendall tau 0.501 to 0.494); small judges from other providers agreed with each other less than Claude judges (weighted kappa 0.578 vs 0.707 before) — [arXiv 2610.13303](https://arxiv.org/pdf/2610.13303)
- Run-to-run instability ranged from near zero (Claude Haiku 4.5, temperature 0) to 0.246 (another small model) — [arXiv 2610.13303](https://arxiv.org/pdf/2610.13303)
- CoC adjudicators chose the wrong skill in 5.64% of correct roll decisions on average — [arXiv 2607.02802](https://arxiv.org/pdf/2607.02802). Relevant to our "which stocks are modifiers" step: expect a few-percent wrong-modifier rate even on strong models.
- Categories more stable than free numeric scores; pairwise judging in both orders; weaker judges inconsistent under order swaps — see sibling report ([Arize](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/); [Zheng et al.](https://arxiv.org/html/2306.05685v4))

### Inferences
- Build a **reference-move library** (15-30 moves, 3-5 per level) with fixed levels set by a human, e.g. "re-quote existing customers 2% off list" = routine; "open a sales office in a new EU country, EUR 3M" = hard; "develop and certify a new product line in 9 months, EUR 8M" = very hard. The rating call retrieves the 3-4 nearest anchors (embedding or tag match) and asks a pairwise question: "harder, same, or easier than anchor X?" Code turns comparisons into a level (median of comparisons). This is the "rulebook baseline" [I].
- Allow the DM to shift by one level with a stated reason (Semi-Rigid), and log shifts. A shift rate drifting up over a run is a leniency or persuasion signal [I].
- Stock modifiers: give a closed list of stocks (capacity, knowledge, customer base, cash) and ask for each one "relevant: yes/no; helps/hurts" — a constrained choice, not free text. Code applies the size of the modifier [I].
- Measure reliability before trusting it: rate the library's held-out anchors 5x each and compute weighted kappa vs the human level; repeat with move texts paraphrased in persuasive style (CoC-style) to test leniency [I].

### Gaps
- No study of LLM difficulty rating for business moves; no direct evidence on pairwise-to-anchors vs absolute ordinal rating for difficulty.
- No reliability numbers for mistral-nemo as a rater found.

## 4. Evaluation: metrics, test sets, LLM judge plus code checks

### Takeaway
GM evaluations split into objective state/rule checks (unit tests, rule adherence) and subjective quality (human or LLM judge Likert). The objective checks are where LLM GMs fail, and they are cheap to automate. Add two metrics the sibling report lacks: outcome-calibration (band frequencies vs code odds) and a repeat-run noise floor.

### Cited Findings
- RPGBench uses objective measures for mechanics and variable updates plus LLM-judge subjective scores (interestingness, action quality, role-play) — [arXiv 2502.00595](https://arxiv.org/abs/2502.00595)
- Labyrinth GM: 30 state-update unit tests plus 7 human raters on consistency, reliability, interest (1-5). The two disagreed on which variant was best — [arXiv 2409.06949](https://arxiv.org/html/2409.06949v1)
- CoC-Seduce metrics: False Pass, False Check, Failure Rate (target 0% "regardless of the narrative quality of the input"), Wrong Skill; adversarial rewrites in four rhetorical styles (neutral, omission, authority, pseudo-logic) — [arXiv 2607.02802](https://arxiv.org/pdf/2607.02802)
- Epstein's "adjudication statement": method, full judge configuration, rubric, agreement metrics, judge share of score, human audit, rulings behind each conclusion, noise floor from a repeat run — [arXiv 2610.32066](https://arxiv.org/pdf/2610.32066)
- Concordia: real-data generalisation is the gold standard; robustness checks and parsimony — [arXiv 2312.03664](https://arxiv.org/html/2312.03664v2)
- Wargame review: "validation has to be built into the experimental protocol, not checked only after a run"; "LM-judge errors need mitigation before models can grade these games" — [arXiv 2509.17192](https://arxiv.org/pdf/2509.17192)
- Snow Globe ran each persona pairing 20 times and reported outcome frequencies — [arXiv 2404.11446](https://arxiv.org/html/2404.11446v1)

### Inferences
Suggested additions to the sibling report's fixture suite [I]:
- **Persuasion fixtures (CoC-style):** each base move written four ways (neutral, omits the hard part, claims authority, pseudo-logic). Metric: difficulty level must not change; report the shift rate.
- **Calibration check:** over N rounds, share of sampled scenarios where move m is in band b vs code odds for m. With outcome-first, this is near-exact by construction; with free generation, measure the gap. Also count success-word titles and non-success bands per funded move.
- **Ledger checks (code, deterministic):** sum of paid effects ≤ budget times price-list cap; status-quo scenario has zero effects; no effects on Nash-priced or exogenous-growth inputs; every move appears in every scenario with a band.
- **Noise floor:** run each fixture 5x; report how often difficulty level and stock set change (Epstein: 3-6% is achievable for Semi-Rigid on frontier models).
- **LLM judge only for plausibility** of causes and rival reactions; stronger, different-family model; binary questions; validated against 50-100 human labels (agrees with sibling report).

### Gaps
- No published GM benchmark measures outcome-distribution calibration against declared odds; this is our own metric.

## 5. Cost and latency: which steps need a stronger model

### Takeaway
Small models can narrate (Snow Globe ran on Mistral-7B), but rating, persuasion resistance and rule-following degrade with model size and prompt length. Put the strong model on the short, high-leverage rating call, or replace it with anchor comparisons, and keep mistral-nemo for narration under code checks.

### Cited Findings
- Snow Globe chose Mistral-7B-OpenOrca so it could run locally; failures included drift from stated plans and repetition — [arXiv 2404.11446](https://arxiv.org/html/2404.11446v1)
- Model choice changes adjudication: rule-adherence failure ranged from 2.47% (DeepSeek-V3.2) to 18.17% (GPT-5.4) across 22 models, and newer or reasoning models were not reliably better — [arXiv 2607.02802](https://arxiv.org/pdf/2607.02802). Pick the rating model by testing it, not by its leaderboard rank.
- Villain role-play rank correlates weakly with general Arena rank — [arXiv 2511.04962](https://arxiv.org/html/2511.04962v2)
- Small judges agree with each other less and vary more run to run than larger ones — [arXiv 2610.13303](https://arxiv.org/pdf/2610.13303)
- Mistral-NeMo IFEval 0.629; small models lose compliance fastest as rules pile up — see sibling report ([NVIDIA card](https://huggingface.co/nvidia/Mistral-NeMo-12B-Instruct); [IFScale](https://arxiv.org/html/2507.11538v1))

### Inferences
- Per round: 3 rating calls (one per move, short; about 1k tokens each) on a stronger model costs little and is the step where errors are worst (leniency, wrong stocks) [I].
- Narration (call B) can stay on mistral-nemo once bands are code-given, because its job shrinks to "write a cause for this fixed outcome" and code catches the rest [I].
- The effect mapper is a classifier against the price list; a mid model plus code caps is enough [I].
- Split DM into two calls (rate, then narrate) instead of one long prompt: shorter rule lists per call help small models (IFScale) and stop the narrator from seeing its own ratings as odds [I].

### Gaps
- No cost/latency numbers for LLM GMs found in the papers; no small-vs-large model comparison for GM narration quality.
