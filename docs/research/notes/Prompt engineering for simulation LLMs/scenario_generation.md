# Prompting LLMs to generate realistic and diverse next-month scenarios

Scope: the scenario generator (GEN_SYSTEM in `sim-backend/sim/agents.py`) of a monthly market simulation run with mistral-nemo. The current prompt asks a "neutral game master" for kmin..kmax scenarios with "real mechanisms", one "mostly status quo" scenario, as `{title, narrative}` JSON with no probabilities. Problems seen in the live run (`docs/llm-run-review.md`): success-biased titles ("R&D Bears Fruit", "Pays Off"), a status-quo scenario that still carried permanent gifts, price-setting written into narratives ("price war" became a cost cut), investment lags and costs ignored, units mixed up, and scenarios that converge on whatever the firms did (in round 3 every scenario became a market_access multiplier).

Evidence labels: **[E]** empirical result, **[P]** practitioner advice or vendor guidance, **[I]** my inference. Nearly all of the LLM evidence below comes from GPT-4-class or larger models. Where a source says how model size matters, that is noted. mistral-nemo (12B) is smaller than every model these papers use.

## 1. Forecasting and scenario-planning practice as prompt structure (base rates, outside view, premortem, scenario planning, red teaming)

### Takeaway
The outside view (start from how similar ventures usually turn out) and the premortem (assume the plan has failed, then explain why) are the two practices with direct evidence against optimism. Both turn easily into required fields in a schema. The evidence for the premortem is thin, and it shows that people list *more* failure reasons, not that they forecast better. In LLM forecasting, the best scratchpad (Halawi et al.) has an explicit step that checks base rates and over- or under-confidence.

### Cited Findings
- [E/P] Inside view vs outside view: people underestimate costs, durations and risks and overestimate benefits, because they reason from the specific project rather than from how similar ventures turned out. Reference class forecasting has three steps: (1) pick a reference class of similar past projects, (2) get the distribution of the outcome within that class, (3) place the current project in that distribution — [Wikipedia: Reference class forecasting](https://en.wikipedia.org/wiki/Reference_class_forecasting). Practitioner background: [Flyvbjerg, "From Nobel Prize to Project Management"](https://arxiv.org/pdf/1302.3642); [PMI](https://www.pmi.org/learning/library/nobel-project-management-reference-class-forecasting-8068).
- [E, case] UK Department for Transport made the method official guidance in June 2004. It was later used on Crossrail and adopted in some form in the Netherlands, Denmark and Switzerland. Edinburgh Tram: the original forecast was £320M; the reference-class P80 was £400M; the actual cost was £776M (£628M in 2004 prices), three years late. So even the outside-view estimate was too optimistic. The article reports no measured accuracy gain — [Wikipedia](https://en.wikipedia.org/wiki/Reference_class_forecasting).
- [E] Premortem basis: Mitchell, Russo & Pennington (1989) found that imagining an outcome had *already happened* produced about 30% more reasons for it. They did not measure whether the reasons were good or correct. Klein's HBR (2007) retelling ("ability to correctly identify reasons ... by 30%") overstates the result — [J. Collins, "The premortem"](https://corporate.jcx.au/premortem).
- [E] Veinott et al. (2010): 178 students assessed an H1N1 plan. Imagining that the plan had failed lowered overconfidence about twice as much as pros/cons or cons-only methods. The outcome measured was confidence, not plan quality. The source says the academic evidence on premortems is thin overall — [J. Collins](https://corporate.jcx.au/premortem).
- [P] Klein's premortem procedure: brief the plan → state "it has failed" → each person writes reasons independently → reasons are shared round-robin → the plan is revised — [J. Collins](https://corporate.jcx.au/premortem).
- [E, LLM] Halawi et al. (2024, NeurIPS) built a retrieval-augmented LLM forecaster. Its best scratchpad: rephrase the question; argue why the outcome may *and* may not happen; weigh the arguments; give an initial forecast; then "check for over- or under-confidence and consider historical base rates" and adjust. Brier score 0.179 vs crowd 0.149; system plus crowd averaged 0.146. The system was slightly better than the crowd when the crowd was uncertain (0.238 vs 0.240). Best base model without retrieval: 0.208. Models used were GPT-4-class, plus a fine-tuned GPT-4 — [Halawi et al. 2024](https://arxiv.org/html/2402.18563v1).

### Inferences
- [I] Turn each practice into a required field of every scenario, not into advice in the prompt text. For example: `base_rate` (a short statement of how often moves like this deliver within one month, e.g. "R&D programs rarely change product appeal within a month"), `failure_mode` (at least one scenario per investing firm written premortem-style: "assume F2's R&D push has visibly failed by next month: why?"), and `rival_reaction` (which firm reacts, and how).
- [I] Halawi's step of arguing for and against before forecasting suggests a generator step: for each move, list one reason it works this month and one reason it does not, then write the scenarios. With a small model this may add more noise than signal. Test it on the eval set.
- [I] One base rate the simulation should state in the prompt itself: investments do not pay off inside the month they are made. The review notes that +10% appeal via R&D would cost about EUR 225M and take about 12 months. Without that fact the model has no reference class to use.
- [I] Shell/GBN-style scenario planning crosses two critical uncertainties to get a 2x2 of distinct futures. That maps onto making scenarios differ by design: pick two axes per round (e.g. demand side vs. cost side, rivals passive vs. aggressive) and assign one scenario to each quadrant. I did not fetch a primary source for this (see Gaps).

### Gaps
- I found no controlled study showing that a premortem or base-rate *field* in an LLM prompt reduces optimism in generated scenarios. Halawi's paper (as excerpted) gives no ablation of the base-rate step.
- I did not fetch primary sources on Shell/GBN 2x2 scenario planning (Wack, Schwartz) or on red teaming. The description above comes from general knowledge and is unsourced.
- Kahneman & Lovallo (1993), "Timid choices and bold forecasts", was not fetched directly. The inside/outside-view description comes via Wikipedia.

## 2. LLM diversity, mode collapse and outcome bias in simulations

### Takeaway
Aligned LLMs collapse toward "typical" outputs. They are also very similar *across* models, so swapping models adds less diversity than expected. In simulations they lean toward socially desirable, harmonious, yes-saying outcomes, although wargame studies also show the opposite skew (escalation), depending on the setup. Verbalized sampling (asking for several responses, each with a probability, sampled from the tails) is the best-evidenced prompt-only fix. Its gains are smaller on smaller models. Persona prompting gives only small diversity gains.

### Cited Findings
- [E] Zhang et al. (2025, ICML 2026), "Verbalized Sampling": they trace mode collapse to *typicality bias* in preference data, i.e. annotators prefer familiar text. Estimated typicality weight: 0.57±0.07 and 0.65±0.07 (p<10^-14) — [arXiv 2510.01171](https://arxiv.org/html/2510.01171v2); [PMLR](https://proceedings.mlr.press/v306/zhang26hy.html).
- [E] Verbalized-sampling prompt: "generate a set of five possible responses ... Responses should each include a <text> and a numeric <probability> ... sample at random from the [full distribution / tails of the distribution, such that the probability of each response is less than 0.10]." Creative writing: diversity 1.6–2.1x higher than direct prompting, human-rated quality +25.7%, and 66.8% of the base model's diversity recovered. In dialogue simulation the outcome distribution came closer to human data. The authors report no loss in factual accuracy or safety. Lowering the probability threshold raises diversity — [Zhang et al.](https://arxiv.org/html/2510.01171v2).
- [E] Model size: larger models (GPT-4.1, Gemini-2.5-Pro) gained 1.5–2x more diversity from verbalized sampling than smaller ones, and their quality dropped less — [Zhang et al.](https://arxiv.org/html/2510.01171v2). This matters directly for mistral-nemo.
- [E] Jiang et al. (2025, NeurIPS oral), "Artificial Hivemind": on 26K open-ended queries they find intra-model repetition (one model keeps giving similar answers) and stronger *inter-model homogeneity* (different models give strikingly similar answers) — [arXiv 2510.22954](https://arxiv.org/abs/2510.22954). A 2026 re-evaluation questions how strong this evidence is: [arXiv 2609.33936](https://arxiv.org/pdf/2609.33936) (not read, title only).
- [E] Persona prompting (2025, EMNLP Findings): it raises lexical diversity only modestly, mainly on larger models. On Llama-70B and Llama-1B self-repetition got worse with personas. Fine-grained personas scored the same as coarse ones. A length limit improved diversity more than personas did. Detailed prompts override the persona. Small models never reached human-level diversity — [arXiv 2505.17390](https://arxiv.org/html/2505.17390v2).
- [E] Bias toward an idealized world: multi-agent chat simulations across 8 LLMs from 3 families show social-role bias, primacy effect and positivity bias, producing a "Utopian" society that lacks the variability of real human interaction — [Bian et al. 2025, arXiv 2510.21180](https://arxiv.org/abs/2510.21180v1).
- [E] Wargames, Lamparth et al. (2024, AIES): 214 national-security experts vs LLM-simulated teams in a US-China crisis. The two broadly agreed at a high level but differed in individual actions. LLMs were sometimes more aggressive and very sensitive to how the scenario was worded. Simulated team discussions showed "farcical harmony". Giving players traits, even "pacifist" or "aggressive sociopath", had **no significant effect** — [arXiv 2403.03407](https://arxiv.org/abs/2403.03407v4).
- [E] Rivera et al. (2024, FAccT): all 5 off-the-shelf LLMs escalated, in hard-to-predict ways, fell into arms-race dynamics and in rare cases used nuclear weapons — [arXiv 2401.03408](https://arxiv.org/abs/2401.03408).
- [E] Forecasting skew: in Schoenegger et al. (2024, Science Advances), a 12-model crowd's mean forecast was 57.35% (median 60%), while only 14 of 31 questions (≈45%) resolved "yes". The authors call this *acquiescence* bias. The LLM crowd's Brier (0.20) did not differ significantly from the human crowd's (0.19). Individual models ranged from 0.15 (GPT-4) to 0.38. Showing the models human medians improved GPT-4 from 0.17 to 0.14 and Claude 2 from 0.22 to 0.15 — [arXiv 2402.19379](https://arxiv.org/html/2402.19379v6).

### Inferences
- [I] "R&D Bears Fruit" fits both typicality bias (the stock narrative arc of an investment is that it pays off) and acquiescence/positivity bias (the model goes along with the move it was given). Expect a small model to show this *more*, not less.
- [I] The bias does not always point to success. Wargames show escalation, so LLMs may also over-produce dramatic outcomes ("price war") because they are salient. The fix is calibration toward base rates, not a blanket push toward pessimism.
- [I] Verbalized sampling fits this pipeline well: ask for each scenario's rough likelihood band (e.g. "common / plausible / tail"), and require at least one tail scenario below 10%. An external model already assigns the probabilities, so keep the generator's numbers as diversity scaffolding only, or drop them after generation.
- [I] Lamparth's null effect for character traits suggests that persona-flavoured generators ("you are a pessimistic analyst") will do little. Structural constraints (assigned outcome types, quadrants, required fields) are more likely to move a small model.
- [I] Because of inter-model homogeneity, "one scenario per model from several models" buys less diversity than structured slot assignment.
- [I] A cheap diversity metric for the eval set: pairwise embedding cosine between scenario narratives within a round, plus counts of distinct (mechanism, sign, affected firm) tuples. The persona paper's metrics (compression ratio, n-gram diversity, homogenization) can be borrowed from [arXiv 2505.17390](https://arxiv.org/html/2505.17390v2).

### Gaps
- I did not recover the temperature ablation numbers from the verbalized-sampling paper (truncated fetch). I found no direct evidence comparing temperature with prompt-level diversity for scenario-style outputs.
- I found no study of LLM-generated *business* scenarios measuring optimism or success bias directly. The evidence comes from social simulation, wargaming and forecasting, so it is analogous, not direct.
- No source tested verbalized sampling on a 12B model like mistral-nemo. The smallest tested models still did benefit, but less.
- I did not review generate-many-then-select (e.g. over-generate 10 and pick a maximally diverse subset by embedding) against a source. It is a standard practice but unsourced here.

## 3. Grounding: real-case few-shot examples, historical analogues, structured schemas vs free narrative

### Takeaway
Retrieval of relevant evidence is the single biggest gain in LLM forecasting. For a simulation, the cheap analogue is a short, fixed library of real-world-style outcome patterns with known lags and magnitudes. Few-shot examples steer reliably but get copied, so they must vary along the dimensions you want copied and differ along the ones you don't. A structured schema turns the requirements (mechanism, lag, cost, magnitude band, affected firms) into checkable fields.

### Cited Findings
- [E] In Halawi et al., the retrieval system improved Brier from 0.208 (best base model, no retrieval) to 0.179. Results were best with 5+ retrieved articles (0.175) — [Halawi et al. 2024](https://arxiv.org/html/2402.18563v1).
- [P] Anthropic: examples are "one of the most reliable ways to steer ... output format, tone, and structure". Use 3–5 examples that are relevant and *diverse*, "vary enough that Claude doesn't pick up unintended patterns", and wrap them in `<example>` tags — [Anthropic prompting best practices](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices).
- [P] Anthropic: for state tracking use JSON so the "schema requirements [are] explicit"; separate instructions, context and examples with XML tags — [same](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices).
- [E] Outcome distributions from the outside view can still be too optimistic (Edinburgh tram ended above P80) — [Wikipedia](https://en.wikipedia.org/wiki/Reference_class_forecasting).

### Inferences
- [I] Proposed schema per scenario (replaces `{title, narrative}`):
  `{ "outcome_type": "on_plan|delayed|failed|rival_counter|external_shock|status_quo", "trigger": "...", "mechanism": "cost|demand|capacity|access|investment_in_progress|external", "affected_firms": [...], "timing": "this_month|builds_over_months", "magnitude_band": "none|small|moderate", "cost_paid": "EUR m or none", "base_rate_note": "...", "title": "<neutral description>", "narrative": "<2 sentences>" }`.
  Code can then check it: status_quo must have magnitude "none"; an investment move must have cost_paid set and timing "builds_over_months"; titles are checked against a success-word list.
- [I] Separate mechanism from magnitude: the generator writes the band only ("small", "moderate"); the effect evaluator or code turns bands into numbers. This matches the review's finding that the generator's narrative was steering effect sizes.
- [I] Few-shot examples should be a *set* covering one scenario of each outcome type (including a delayed R&D program and a status quo with no change), with neutral titles. Give them for a *different* firm configuration, so the model copies the structure rather than the content.
- [I] A small static "analogue library" (e.g. "capacity expansions: typically 6–18 months to come online; marketing campaigns: effect within weeks, decays; R&D: rarely visible within a quarter, often fails") is a cheap substitute for retrieval. These figures should come from the project's own calibration and are not sourced here.

### Gaps
- I found no study comparing a structured scenario schema with free narrative for plausibility or diversity in LLM simulations.
- I found no evidence on whether real-case few-shot examples improve calibration of *simulated* outcomes, as opposed to format.

## 4. Self-critique and critic loops for plausibility

### Takeaway
Self-refinement helps on tasks where quality is easy to judge, and with strong models. Self-correction of *reasoning* without external feedback often fails or makes answers worse. For this generator, a critic is worthwhile only if it checks against explicit, checkable rules, and code can do most of those checks for free.

### Cited Findings
- [E] Self-Refine (Madaan et al., NeurIPS 2023): about 20% absolute average improvement across 7 tasks with GPT-3.5, ChatGPT and GPT-4 — [arXiv 2303.17651](https://arxiv.org/abs/2303.17651v2). The abstract does not report results on weaker open models.
- [E] Huang et al. (ICLR 2024): LLMs "struggle to self-correct their responses without external feedback" on reasoning tasks, and performance sometimes gets worse after self-correction — [arXiv 2310.01798](https://arxiv.org/abs/2310.01798). (Only the abstract was read. The paper's comparison to self-consistency and debate was not verified here.)
- [E] Lamparth et al.: when the LLM simulated a team discussion before deciding, behaviour changed, but the discussion showed "farcical harmony", i.e. no real disagreement — [arXiv 2403.03407](https://arxiv.org/abs/2403.03407v4). This is a warning for debate-style critics built from one model.
- [E] Schoenegger et al.: giving models outside information (human medians) improved accuracy, but the updated forecasts were worse than simply averaging the model's and the humans' forecasts — [arXiv 2402.19379](https://arxiv.org/html/2402.19379v6). External signals help, but simple aggregation can beat model-driven updating.

### Inferences
- [I] Use **code as the critic** first: success-word regex on titles; price words ("price war", "cut prices", "undercut") flagged; status-quo scenario must have no effects; each investing firm must appear in at least one delayed or failed scenario; amounts are normalised to EUR million. On failure, re-prompt *with the specific violation* ("scenario s3 sets prices; prices are solved by the equilibrium layer; rewrite it as a cost or demand mechanism"). That is external feedback, which is the case Huang et al. do not cover.
- [I] An LLM-only "is this plausible?" critic with mistral-nemo is likely to approve its own output (acquiescence, typicality). If an LLM critic is used, give it a checklist rather than an open question, and consider a stronger model for that call only, as the review already suggests for the evaluator.

### Gaps
- I did not verify Constitutional-AI-style critique or multi-agent debate evidence for scenario plausibility specifically.
- I found no evidence on self-refine with ~12B models for structured generation tasks.

## 5. Role and constraint design: neutral game master, "do not" lists vs positive instructions, mechanism vs magnitude

### Takeaway
A role sentence helps but does not override deep biases (Lamparth: traits had no effect). Negations are processed poorly, and in older studies worse as models grew. Vendor guidance is to state what to do and *why*. For this generator: replace "never X" bans with positive slot assignments and stated reasons, and leave hard enforcement to code.

### Cited Findings
- [E] Jang et al. (2022): negated prompts showed *inverse scaling* across OPT/GPT-3 (125M–175B), InstructGPT and few-shot setups, with a large gap from human performance — [arXiv 2209.12711](https://arxiv.org/abs/2209.12711). This is pre-2023 and pre-modern instruction tuning, so it may overstate the problem for current models. See also [arXiv 2306.08189](https://arxiv.org/pdf/2306.08189) (not read).
- [P] Anthropic: "Tell Claude what to do instead of what not to do". Give the motivation behind rules: "Claude can generalize from the explanation". A role in the system prompt "focuses ... behavior", and "even a single sentence makes a difference" — [Anthropic prompting best practices](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices).
- [E] Persona and trait framing has weak effects on outcomes: [Lamparth et al.](https://arxiv.org/abs/2403.03407v4); [persona diversity study](https://arxiv.org/html/2505.17390v2) ("detailed prompts tend to override the persona").
- [E] LLM outputs are very sensitive to how the scenario is framed — [Lamparth et al.](https://arxiv.org/abs/2403.03407v4). Small wording changes in the state or moves can shift the whole scenario set.

### Inferences
- [I] Rewrite "never through luck, windfalls" and "Do not assign probabilities" as positive rules with reasons. For example: "Prices are computed by the equilibrium solver after your scenarios, so describe only costs, demand, capacity and access; the solver turns those into prices." And: "Investments spent this month are still being built next month; describe them as in progress, delayed or over budget unless the state shows they were started earlier."
- [I] Replace the single "include one mostly-status-quo scenario" with an **assigned slot list** for each call. For example, with k=5: (1) status quo: nothing measurable changes; (2) one investing firm's program is delayed or over budget; (3) a rival reacts to the most visible move; (4) an outside shock unrelated to the moves (cost input, regulation, demand dip); (5) one move works roughly as planned but small. Assigning outcome types is a stronger lever than asking for "distinct" scenarios, and it stops the set converging on the firms' moves.
- [I] Neutral titles: tell the model what a title is ("a title names the event, not its outcome quality: 'F2 R&D program, month 2'"), and back it with a code-side banned-word check. Don't rely on a "do not" list alone.
- [I] Keep the neutral game-master role. The evidence suggests it is not enough on its own, so pair it with the slot list and the schema.
- [I] Order of the prompt: put the long state JSON first and the instructions and slot list last. Anthropic reports that placing long data above the query improves quality ("up to 30%" in their tests, Claude-specific, [P]) — [Anthropic](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices). The current code sends instructions as the system prompt and the state as the user message, which is already compatible.

### Gaps
- I found no recent (2024–2026) controlled study of negative vs positive phrasing on modern instruction-tuned models of mistral-nemo's size. The inverse-scaling result is from 2022 base and early instruct models.
- I found no study isolating the effect of a "neutral game master" framing versus none in LLM simulations.
