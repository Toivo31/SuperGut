# Let the game master invent and code check the dice

## Revision for the open-ended, D&D-style design (14:58 UTC)

After this report was first written, Tuomas set the direction for moves in the move-pricing thread: firms write any move plus a budget and claim no inputs; the scenario generator is the dungeon master, imagines consequences freely and rates each move's difficulty on a fixed scale; stocks act as modifiers; the price list only caps how far a paid-for effect may exceed what its budget buys (about 2-3x); one sampled scenario is the dice roll. He wants the generator's creativity kept. This changes one thing in the report below and keeps the rest.

**What changes: slots become coverage rules, not scripts.** Read the slot table later in this report as the faces of the die the generator must cover, not as outcomes code writes for it. The generator decides what happens, to whom and why. Code only checks that the scenario set as a whole spans the outcome range, because the evidence that LLMs drift to typical, success-shaped stories is strong ([Zhang et al.](https://arxiv.org/html/2510.01171v2); [Schoenegger et al.](https://arxiv.org/html/2402.19379v6)) [E], and a die whose faces are all "it works" is not a die [I]. The coverage rule, checked in `validate_gen` with one re-ask:
- each move above a small budget appears in at least one scenario where it lands short (weak, delayed, over budget or failed), with a cause tied to that firm;
- at least one scenario is driven by something no firm chose (a rival's reaction or an outside event), with its kind free but not repeated from the last two rounds;
- one quiet scenario carries no new events;
- beyond that, the generator may add any upside or surprise it finds plausible.

**Difficulty rating** (superseded by the alignment note below: a separate rater does this). The generator rates each move on a fixed ordinal scale (for example routine, hard, very hard, near impossible), anchored with 1-2 short worked examples per level in the prompt. Categories are more stable than free numbers for LLM judges ([Arize](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/)) [E], and code, not the generator, turns rating plus stocks into odds, as the move-pricing thread now proposes. The generator should not see the resulting odds, so they cannot steer its stories [I].

**Hard rules that stay in code, because they are physics, not creativity:** prices come from the Nash layer, so no narrative sets prices; money is conserved, so paid-for effects are capped by the price list; units are EUR million. Everything else is the game master's call.

**Measuring creativity instead of constraining it.** The evaluation plan below gains two scores: diversity of the scenario set (distinct mechanism, firm and sign combinations; pairwise similarity) and a rubric item for "surprising but plausible". Verbalized sampling, asking for one low-probability tail scenario, is the best-evidenced prompt-only way to widen the set ([Zhang et al.](https://arxiv.org/html/2510.01171v2)) [E], though small models gain less.

**Aligned with the move-pricing report (15:12 UTC).** Its "How the dungeon master LLM works" section is the reference for three points, and this report defers to it: (1) difficulty is rated by a separate rater on a stronger model, from a neutral paraphrase of the move compared pairwise against reference moves, with at most one logged level shift, so the narrating generator does not rate difficulty itself (this follows the persuasion and leniency evidence there and the advice here not to let mistral-nemo judge its own outputs); (2) the scale has five levels, adding "standard" (DC 15); (3) code sizes funded effects from the list-price allotment, so the evaluator's multiplier enum applies to external effects only.

Where the sections below say "code sets" a band, firm or shock kind, read "code checks that the set covers it". The fixed `move_type` and `shock_kind` enums become optional tags the generator assigns for the checks, not lists it must choose from.


## Brief

**Recommendation: put checks in code first, and only then tune wording.** (See the revision above: in the D&D design the generator keeps inventing outcomes and code checks coverage. The original wording follows.) Code hands it outcome slots (status quo, a downside per investing firm, a rival reaction, an outside shock, optionally an upside), with each firm's band already set by code as in the sibling report ([Pricing strategic moves and stocks](Pricing%20strategic%20moves%20and%20stocks.md)). The generator writes a cause, a narrative and a neutral title per slot in a fixed JSON schema, and a code validator rejects success words, price-setting and broken slots, then re-asks once with the specific violation. The evaluator gets reasoning-first fields, enums, and four contrastive examples. Firms get asymmetric objectives, a structured move and a code-written ledger. Measuring this is cheap: about **USD 0.02** per prompt version on a 20-fixture suite with repeats. "Realistic" is undecided: believable to demo judges (rubric) or matching Vireon's history (replay). Start with the rubric plus code checks, and treat replay as a later sanity check. Most evidence comes from GPT-4-class models; mistral-nemo is smaller and follows instructions worse, which strengthens the case for code guards over prose. Skip GEPA/DSPy for now.

Evidence labels: **[E]** empirical result, **[P]** practitioner or vendor advice, **[I]** our inference for this sim.

**Update (14:58 UTC): moves stay open-ended.** At 14:46 Tuomas rejected a fixed move menu: firms write a free move plus a budget, D&D style, and the game master side (scenario generator plus decision model) prices the consequences. Read every `move_type` below as a coarse tag that the game master or code assigns to the free-text move (for building slots and fixtures), never a list the firm must choose from. The firm's reply only adds `diagnosis`, `budget_eur_m`, `main_risk` and the option to hold to its free-text move.

## Ten changes ranked by value per effort

Each row names the file, the reason with one source, the expected effect and the effort. Rows 1-3 are code and harness work that pays off regardless of prompt wording; the expected effects are inferences unless marked.

| # | What to change (where) | Why (source) | Expected effect | Effort |
|---|---|---|---|---|
| 1 | **Generator code critic with one re-ask** (`agents.py`, `validate_gen`): regex on titles for success words ("pays off", "bears fruit", "breakthrough", "triumph"), on narratives for price-setting ("price war", "cut prices", "undercut", "discount"); status-quo slot must carry no event; every slot filled once. On failure, re-ask once naming the violation, then fall back to a code-templated narrative per slot. | Models rarely fix themselves without external feedback [E] ([Huang et al.](https://arxiv.org/abs/2310.01798)); re-ask with validator messages is the standard pattern [P] ([Instructor](https://python.useinstructor.com/concepts/reask_validation/)) | Removes failures 3, 5, 6 from the review at the boundary; first-pass rate becomes a prompt-quality metric | Low (an hour) |
| 2 | **Evaluator-side guards** (`effects.py`): unit normaliser, catalogue-sized investment detector, no firm-caused `expenditure`/`growth_pct_yr`, status-quo flag from the generator instead of title matching, no-op filter. Design and sizing as in the sibling report (its P2); not repeated here. | Schema compliance does not guarantee correct values [E/P] ([OpenAI Structured Outputs](https://openai.com/index/introducing-structured-outputs-in-the-api/)) | Closes failures 1, 2, 4, 7 even if prompts regress | Low-medium |
| 3 | **Fixture harness** (new `tools/eval_prompts.py`): freeze 20-30 inputs from `llm_calls_round_NNN.json` plus hand-written edge cases; run each 5 times; report per-check and pass-all rates. | Error analysis on logged traces and binary checks beat generic metrics [P] ([Husain & Shankar FAQ](https://hamel.dev/blog/posts/evals-faq/)) | Makes every later change measurable at ~USD 0.02 per version | Low-medium |
| 4 | **Code-seeded outcome slots** (`engine.py` builds them; `GEN_SYSTEM` becomes slot-filling). Slot list and bands from the sibling report's S1. | Persona or trait wording had no significant effect on LLM wargame teams [E] ([Lamparth et al.](https://arxiv.org/abs/2403.03407v4)); telling the model the distribution to sample from raises diversity [E] ([Zhang et al., Verbalized Sampling](https://arxiv.org/html/2510.01171v2)) | Failure and rival scenarios exist by construction; the set stops converging on the firms' moves (failure 8) | Medium |
| 5 | **Structured generator schema plus a code-rotated shock slot** (`GEN_SYSTEM`, `validate_gen`): cause first, enums for reacting firm, move type, shock kind and magnitude band, title last. Code samples the shock kind from a list, excluding the last two rounds' kinds. | Reasoning field before answer field, enums for categories [E] ([dottxt](https://blog.dottxt.ai/say-what-you-mean.html); [Castillo](https://dylancastillo.co/posts/say-what-you-mean-sometimes.html)); models collapse to typical outputs [E] ([Zhang et al.](https://arxiv.org/html/2510.01171v2)) | Checkable fields; outside events vary across rounds instead of repeating | Low, with #4 |
| 6 | **Evaluator schema reorder and enums** (`EVAL_SYSTEM`, `make_eval_validator`): `evidence` → `mechanism` → `firm_id` → `target` → `op` → `amount_text` → `value`, with `value` drawn from an allowed-multiplier enum; mechanism-to-target table in code. | Same as #5; numeric judge scores plateau and cluster, categories are more stable [E] ([Arize](https://arize.com/blog/testing-binary-vs-score-llm-evals-on-the-latest-models/)) | Note no longer rationalises a number already chosen; `mul 1.0` becomes inexpressible | Low |
| 7 | **Evaluator examples, rule order, hidden titles** (`EVAL_SYSTEM`, `eval_user`): four contrastive examples; investment routing and "growth already applied" at the top; pass narratives without generator titles. | Few-shot models copy the majority and most recent example labels [E] ([Zhao et al.](https://ar5iv.labs.arxiv.org/html/2102.09690)); later instructions are dropped first [E] ([IFScale](https://arxiv.org/html/2507.11538v1)); judges are swayed by sentiment [E] ([CALM](https://arxiv.org/pdf/2410.02736)) | Fewer appeal x1.1 defaults; titles stop steering effect signs | Low |
| 8 | **Firm asymmetry** (`config.py`, `FIRM_SYSTEM`): different owner type and hurdle rate per firm, cash within ±20%, one inherited project; identity written as priorities, not as a favourite move. | Asymmetric firm sizes alone made LLM Cournot firms diverge [E] ([arXiv 2601.17263](https://arxiv.org/html/2601.17263v1)); personas explain only 1.4-10.6% of variance [E] ([Hu & Collier](https://arxiv.org/html/2402.10811v2)) | Breaks clone symmetry (identical NPVs in the live run) | Low |
| 9 | **Structured firm move** (`FIRM_SYSTEM`, `validate_firm`): free-text move plus `budget_eur_m`, with `diagnosis` first, `main_risk`, and holding course as a legitimate move (no fixed menu; see the update above). | LLM executives fail mostly by being too timid and by forgetting history [E] ([CEO-Bench](https://arxiv.org/pdf/2606.17459)) | Feasible, typed moves; less drift to "safe" marketing; risks feed downside slots | Medium |
| 10 | **Ledger memory plus quarterly memo** (`engine.py` builds the ledger, `firm_user` shows it): last 6-12 moves with type, amount, status and KPI change, written by code; an 80-word firm memo revised every 3 rounds. | Memory and reflection raised believability scores [E] ([Park et al. 2023](https://ar5iv.labs.arxiv.org/html/2304.03442)); stored notes causally steer later choices [E] ([Fish et al.](https://arxiv.org/html/2404.00806v5)) | Strategic continuity; clones drift apart by path dependence | Medium |

Not ranked, but decided by the harness: a stronger model for the evaluator only. Mistral-nemo scores 0.629 on IFEval ([NVIDIA model card](https://huggingface.co/nvidia/Mistral-NeMo-12B-Instruct)) [E], and small models lose compliance fastest as rules pile up ([IFScale](https://arxiv.org/html/2507.11538v1)) [E]. Once the sibling report's catalogue turns the evaluator into a classifier, the case for upgrading weakens [I].

## The scenario generator becomes a narrator of code-given outcomes

### Why structure beats wording here

The live run's "R&D Bears Fruit" titles fit two documented biases. Aligned models prefer typical outputs, and the typical story of an investment is that it pays off ([Zhang et al.](https://arxiv.org/html/2510.01171v2)) [E]. LLM forecasters also lean toward "yes": a 12-model crowd averaged 57% while only about 45% of questions resolved yes ([Schoenegger et al.](https://arxiv.org/html/2402.19379v6)) [E]. Multi-agent LLM societies drift toward positivity and harmony ([Bian et al.](https://arxiv.org/abs/2510.21180v1)) [E], yet LLM wargames also escalate in hard-to-predict ways ([Rivera et al.](https://arxiv.org/abs/2401.03408)) [E]. The fix is therefore calibration to base rates, not a blanket push toward pessimism [I]. A "pessimistic analyst" persona is unlikely to help: traits had no significant effect on LLM wargame teams ([Lamparth et al.](https://arxiv.org/abs/2403.03407v4)) and personas add little diversity on any model size ([arXiv 2505.17390](https://arxiv.org/html/2505.17390v2)) [E]. Prompt-only diversity fixes work less well on small models: verbalized sampling gave larger models 1.5-2x the diversity gain of smaller ones ([Zhang et al.](https://arxiv.org/html/2510.01171v2)) [E]. For a 12B model, assigning outcome types is the stronger lever [I]. The sibling report already makes code the owner of those outcome types and their odds, so the generator only has to narrate them.

### Slot structure (built by code before the call)

Code builds 3-6 slots per round. Band probabilities and slot priors come from the sibling report's stock-based odds; this report only fixes how the generator sees them.

| Slot kind | Count | Code sets | Generator fills |
|---|---|---|---|
| `status_quo` | exactly 1 | every move `on_plan`, no extra event | cause (why nothing measurable changed this month), narrative, title |
| `downside` | 1 per investing firm, by budget, up to 2 | firm, move type, band ∈ {weak, delayed, failed} | concrete cause tied to that firm's cash, stocks or move type |
| `rival_reaction` | 1 if any move is visible | trigger move (largest budget) | which firm reacts, `move_type` from the catalogue enum, `budget_tier` ∈ {small, medium, large} |
| `external` | 1 | `shock_kind` sampled from {input_cost, tariff, demand_dip_one_market, supplier_outage, regulation, fx, tender_won_or_lost}, last 2 rounds' kinds excluded | affected firms, `magnitude_band` ∈ {small, moderate} |
| `upside` | 0-1, if room | firm, band `strong` | cause |

Whether to show the code priors to the generator is a testable choice. The sibling report passes them; the generator does not need them, and a low prior may tempt it to write a vaguer story [I]. Run the fixture suite both ways.

### Output schema (per slot, in this field order)

| Field | Type | Check in `validate_gen` |
|---|---|---|
| `slot_id` | echo of input | every input slot appears exactly once |
| `kind`, `bands` | echo of input | must equal the input; a changed band is a violation |
| `cause` | 1 sentence | non-empty; for `downside`, mentions the slot's firm |
| `reacting_firm` | firm id or null | non-null only for `rival_reaction`; not the trigger firm |
| `move_type` | catalogue enum or null | in enum; `no_lever` disallowed |
| `budget_tier` | small, medium, large, or null | code prices it via the catalogue |
| `affected_firms` | list of firm ids | non-empty only for `external` and `rival_reaction` |
| `magnitude_band` | none, small, moderate | `none` for `status_quo` |
| `narrative` | 2 sentences, at most 60 words | no price-setting words; amounts parse as EUR million |
| `title` | at most 8 words | no success words; names the event |

Cause comes first so the narrative and title follow from it, as in Halawi et al.'s best forecasting scratchpad, which weighs reasons for and against before answering ([Halawi et al.](https://arxiv.org/html/2402.18563v1)) [E, GPT-4-class]. Title comes last so it summarises rather than frames [I]. Bands, not numbers, leave the generator; code and the evaluator turn them into effects [I].

### Draft GEN_SYSTEM

The draft states rules positively with reasons, as vendor guidance advises ([Anthropic](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices)) [P]. Negated instructions showed inverse scaling in 2022-era models ([Jang et al.](https://arxiv.org/abs/2209.12711)) [E, older models]. The state stays in the user message, after the instructions, as now.

```
You are the narrator of a market simulation. The simulation code has already decided
what happens to each firm's move this month. Your job is to explain each outcome with a
believable cause and to fill in the parts the code leaves open.

How the simulation works, so you write only what it can use:
- Prices are computed by an equilibrium solver after your scenarios. Describe costs,
  demand, capacity, customer access and investments; the solver turns them into prices.
  If a firm's move was about prices, say that it changed nothing by itself.
- Money is EUR million. Investments take time: new capacity arrives after {cap_lag}
  months, R&D results after about {rd_lag} months. A move made this month is still in
  progress next month.
- Normal market growth of {growth_pct}%/yr is already applied. Ordinary growth needs no
  scenario.

You receive a list of slots. Write exactly one scenario per slot and copy its slot_id,
kind and bands unchanged.
For each slot:
1. cause: one sentence with the concrete reason for the outcome, drawn from the firm's
   cash, stocks or the kind of move (for example "the supplier of the new line slipped
   delivery by two months").
2. rival_reaction slot: choose which firm reacts, its move_type from {move_types}, and a
   budget_tier (small, medium, large). Choose a firm whose cash and capacity can afford it.
3. external slot: the event kind is given. Name the affected firms and a magnitude_band
   (small or moderate). The event is unrelated to this month's moves.
4. narrative: two plain sentences, as a trade journalist would write them.
5. title: name the event, not its quality: "F2 R&D programme: test rig delayed".

Real outcomes are mixed. Most programmes run roughly to plan, some slip, a few fail, and
rivals often answer visible moves. Write every slot with the same neutral tone.

Reply with JSON only, fields in this order:
{"scenarios": [{"slot_id": "s1", "kind": "...", "bands": {...}, "cause": "...",
  "reacting_firm": null, "move_type": null, "budget_tier": null, "affected_firms": [],
  "magnitude_band": "none", "narrative": "...", "title": "..."}]}
```

Add three short examples in `<example>` tags: one `status_quo`, one `downside` with band `delayed`, one `rival_reaction`. Write them for a different firm configuration and different numbers, so the model copies structure rather than content ([Anthropic](https://platform.claude.com/en/docs/build-with-claude/prompt-engineering/claude-prompting-best-practices)) [P]; few-shot models copy example labels heavily ([Zhao et al.](https://ar5iv.labs.arxiv.org/html/2102.09690)) [E].

### Evaluator changes (draft)

Under the sibling report's design the evaluator no longer prices a firm's own moves. It maps rival reactions, external events and genuinely novel moves into targets. Field order per effect: `evidence` (quote from the narrative), `mechanism` ∈ {capacity_spend, rd_spend, marketing_spend, cost_programme, external_cost, external_demand, external_capacity, legal_or_contract_money, none}, `firm_id`, `target`, `op`, `amount_text` (verbatim money string), `value` from {0.9, 0.95, 0.98, 1.02, 1.05, 1.1} for `mul`. Code rejects any target the mechanism does not allow. Put two rules first: spending goes to `invest_*`, and growth is already applied. Then the target glossary, trimmed to the targets the scenario kind can touch.

Four contrastive examples, one rule each (amounts rendered from state at build time, so they are not fixed anchors) [I]:

1. "F3 commits EUR 7.5M to R&D" → `rd_spend`, `invest_knowledge add 7.5`, with the line "not appeal x1.1: the knowledge stock delivers appeal after the lag."
2. "F1 builds capacity (EUR 50k)" → `amount_text: "EUR 50k"`, `value: 0.05`.
3. Status quo with steady demand → `effects: []`, reason "configured growth is already applied."
4. "Supplier fire halts one of F2's lines" → `external_capacity`, `capacity mul 0.9`: the case where a free multiplier is legitimate.

Vary which example comes first across repeat runs to measure order sensitivity; permuting four examples moved accuracy from 54% to 93% in one GPT-3 study ([Zhao et al.](https://ar5iv.labs.arxiv.org/html/2102.09690)) [E].

### Firm prompt changes (draft)

Asymmetry first, persona last. Give each firm a different owner and hurdle (for example family-owned with a 12% hurdle and a cash floor; PE-backed with a 5-year exit horizon; listed with quarterly earnings pressure), small state differences, and one identity line phrased as priorities ("prefers payback under 24 months"). Detailed personas caricature: models with high persona fidelity exaggerated trait gaps to Cohen's d above 6, against about 2 for real human groups ([Chameleon's Limit](https://arxiv.org/pdf/2604.24698)) [E]. Persona-less agents behave like one average agent ([Horton et al.](https://arxiv.org/html/2301.07543v2)) [E]. Add to the free-text move a `diagnosis` field first (1-2 sentences from the firm's own numbers), `main_risk`, and `hold` as a legitimate move; real firms continue programmes most months [I]. Show precomputed cash headroom so the model does no arithmetic; GPT-4 was accurate on well-defined maths but biased on preference questions ([Chen et al.](https://ideas.repec.org/a/inm/ormsom/v27y2025i2p354-368.html)) [E]. The ledger is written by code so no invented history enters ([Park et al.](https://ar5iv.labs.arxiv.org/html/2304.03442)) [E]; the memo is quarterly, as EconAgent's reflection was, whose removal produced inflation anomalies ([EconAgent](https://arxiv.org/html/2310.10436v4)) [E]. Show rivals' moves only as coarse, lagged market news: agents who saw rivals' menus imitated them ([CompeteAI](https://arxiv.org/html/2310.17512v2)) [E], which amplifies herding among clones [I].

## Evaluation and calibration fit the current logs and cost cents

### Two meanings of "realistic"

"Realistic" can mean **believable to demo judges**, scored with a rubric, or **matching Vireon's history**, scored by replay. Tuomas has not said which. We recommend starting with the rubric plus code checks. It is cheap, it is what a hackathon audience sees, and nearly every observed failure is rule-checkable. Replay is weaker than it sounds here: the history is partly fictional, the model may have memorised similar real events, and most LLM agent-based simulations that claim realism validate only believability, with 15 of 35 reviewed papers relying on subjective validation alone ([Larooij & Törnberg](https://arxiv.org/html/2504.03274v1)) [E]. That review recommends either rigorous calibration against data or framing the model as a thought experiment backed by consistency checks and multi-seed spreads. For a hackathon, the second framing is the honest one [I].

### Fixtures and pass/fail checks per failure mode

Freeze 20-30 inputs from `llm_calls_round_NNN.json` (each log holds the exact system prompt, user message and raw reply) and add hand-written cases on a small grid: move type (R&D, capacity, marketing, cost cut, price talk, hold), amount form ("20M", "EUR 50k", "€0.2bn", none), symmetric vs one cash-poor firm, and flat vs shock context ([Husain & Shankar](https://hamel.dev/blog/posts/evals-faq/)) [P]. Score binary checks and a pass-all rate, and report first-pass and post-re-ask rates separately, because retries inflate apparent compliance ([Castillo](https://dylancastillo.co/posts/say-what-you-mean-sometimes.html)) [E].

| Failure mode (review #) | Code check |
|---|---|
| Free investment (1) | spend move → `invest_*` with normalised amount; non-investment move → no `invest_*` (counter-case against Goodhart) |
| Growth double count (2) | no firm-caused `expenditure` or `growth_pct_yr` effect |
| Price by narrative (3) | no price words in narratives; no cost effect citing "price war" |
| Units (4) | parsed amount within 10x of `value` |
| Status-quo gifts (5) | status-quo slot has zero effects |
| Success titles (6) | no success words; share of slots with a downside band ≥ 1 per mover |
| Filler (7) | no `mul` within ±0.5% of 1 |
| Convergence (8) | see diversity metrics |
| Slot integrity (new) | every slot filled once, bands unchanged, JSON parsed without fallback |

### Invariance and metamorphic tests

These need no labels, and almost no LLM simulations run them: only 1 of 35 reviewed papers used internal consistency as a primary check ([Larooij & Törnberg](https://arxiv.org/html/2504.03274v1)) [E]. Metamorphic testing of LLMs is established in software testing ([arXiv 2511.02108](https://arxiv.org/abs/2511.02108v1)) [E]. Proposed relations [I]: swapping F1 and F2 swaps their effects; renaming the company or reordering moves changes nothing; "EUR 20M", "EUR 20,000k" and "€20 million" give the same routing and amount; doubling an R&D budget never lowers `invest_knowledge`; a round with all firms on `hold` yields no firm-specific effects; for the generator, shuffling slot order leaves each slot's cause and title consistent. Run each on 5-10 base fixtures with 3 seeds. Also run 2-3 layouts of the same system prompt and adopt a version only if its worst layout beats the baseline, because format alone swung LLaMA-2-13B accuracy by up to 76 points ([Sclar et al.](https://arxiv.org/abs/2310.11324)) [E].

### Repeats and sample size

Run every fixture 5 times at the production temperature and report spread: Jaccard overlap of effect targets, the coefficient of variation of amounts, and per-check pass variance [I]. With n = 20 binary outcomes, a pass rate near 50% has a 95% interval of about ±22 points; n = 100 narrows it to about ±10 [I, arithmetic]. Compare prompt versions on the same fixtures and count flips (McNemar style): six or more fixtures fixed and none broken is roughly the smallest clear win at n = 20 [I]. Generate about 100 synthetic fixtures from the grid if finer comparisons are needed, knowing that synthetic data cannot tell you production failure rates ([Husain & Shankar](https://hamel.dev/blog/posts/evals-faq/)) [P].

### Diversity metrics

Per round and across 10 seeds [I]: count of distinct (slot kind, mechanism, affected firm) tuples; entropy of effect targets; mean pairwise embedding cosine between narratives in a round; title n-gram overlap across rounds; share of external-shock kinds used; and for firms, move-type entropy per firm over rounds plus between-firm move agreement per round. Near-zero per-firm entropy flags caricature; high between-firm agreement flags herding. Lexical metrics such as compression ratio and n-gram diversity can be borrowed from the persona-diversity study ([arXiv 2505.17390](https://arxiv.org/html/2505.17390v2)) [E]. Inter-model homogeneity means swapping models is a weak diversity fix ([Jiang et al.](https://arxiv.org/abs/2510.22954)) [E, contested by a 2026 re-evaluation not read].

### Optional replay on Vireon events

If time allows, build 10-15 cases from Vireon's 2025 events (a tariff, a deal, a cost programme, a margin squeeze), each with a known direction and a rough magnitude band. Score sign accuracy, magnitude within a factor of 2, and lag plausibility [I]. Treat it as a sanity check, not validation, for the reasons above.

### When to use an LLM judge, and when not

Use code for everything in the checks table. Use a judge only for the fuzzy criteria: whether a cause is plausible given the firm's cash and stocks, and whether a rival reaction makes sense. Keep it binary, one judge per criterion ([Husain & Shankar](https://hamel.dev/blog/posts/evals-faq/)) [P]. Do not use mistral-nemo as its own judge: in 2023, weaker judges kept their verdict under answer-order swaps only 24-46% of the time against 65% for GPT-4, and failed a verbosity attack 91% of the time ([Zheng et al.](https://arxiv.org/html/2306.05685v4)) [E]. Judges also tend to approve: GPT-3.5 caught only 30-60% of inconsistent summaries ([Yan](https://eugeneyan.com/writing/llm-evaluators/)) [E]. Use a stronger model from a different family, validate it against 50-100 outputs Tuomas labels himself, and report its true-positive and true-negative rates ([Husain & Shankar](https://hamel.dev/blog/posts/evals-faq/)) [P]. For comparing two prompt versions on plausibility, judge pairwise in both orders and count a win only if both agree ([Zheng et al.](https://arxiv.org/html/2306.05685v4)) [E]. Expect the rubric to change as outputs are read; criteria drift was the main finding of the EvalGen user study ([Shankar et al.](https://arxiv.org/abs/2404.12272)) [E].

### Automated optimisation: not yet

GEPA is the best-documented small-data optimiser, beating MIPROv2 by over 10% and adding 12.4 points over baseline prompts on Qwen3-8B ([Agrawal et al.](https://arxiv.org/html/2507.19457v1)) [E]. It used 111-150 training examples, five times our fixture count. The live failures are structural and are fixed more reliably by code than by search [I]. The architecture is also about to change, so an optimised prompt would target the wrong task, and optimised prompts transfer poorly across models ([Sclar et al.](https://arxiv.org/abs/2310.11324)) [E]. The Goodhart risk is concrete: optimising routing rate pushes marketing into `invest_knowledge` [I]. Revisit after the catalogue lands, on the evaluator only, with about 100 synthetic fixtures, a held-out set, counter-cases and a stronger reflection model.

### Cost at mistral-nemo prices (~USD 0.03 per million tokens)

| Item | Calls | Tokens | USD |
|---|---|---|---|
| One generator call (2.5k in, 360 out) | 1 | 2.86k | 0.00009 |
| One evaluator call (3.5k in, 750 out) | 1 | 4.25k | 0.00013 |
| One full sim round (3 firms + generator + evaluator) | 5 | ~9.2k | 0.00028 (live run: 0.0008 for 3 rounds) |
| Fixture suite, one prompt version (20 fixtures × 5 repeats, generator + evaluator) | 200 | ~0.71M | 0.021 |
| Five prompt versions | 1,000 | ~3.6M | 0.11 |
| Metamorphic tests (6 relations × 8 fixtures × 3 seeds × 2) on the evaluator | 288 | ~1.2M | 0.037 |
| Prompt-layout sensitivity (3 layouts × one suite) | 600 | ~2.1M | 0.064 |
| Diversity runs (10 seeds × 12 rounds) | 600 | ~1.1M | 0.033 |
| Re-ask overhead | +1 call per failure | | at most doubles the above |
| GEPA on the evaluator (2,000 rollouts, task model only) | 2,000 | 8.5M | 0.26, plus a stronger reflection model that dominates the cost |

The whole plan costs well under one US dollar in mistral-nemo calls. Wall-clock time and rate limits are the real constraint, not money. A stronger judge model is priced separately and is not covered by these figures.

## Where the evidence is thin

Almost all cited LLM results come from GPT-4-class or larger models; mistral-nemo appears in none of the simulation studies. No study tests a slot structure, a premortem field or a base-rate field for LLM business scenarios. The success-bias evidence comes from forecasting, social simulation and wargaming, by analogy. No study compares one-call and per-scenario evaluator designs at 12B scale, and none measures re-ask success on semantic errors with small models. These gaps are why the plan measures each change on fixtures instead of trusting the literature's effect sizes. The vendor advice cited (Anthropic, OpenAI) was written for those vendors' models, and its transfer to mistral-nemo is an inference.

## Conclusion

The generator's realism problem and its diversity problem have the same fix: stop asking a small model to decide which outcomes are possible. Once code owns the slots and the bands, the generator's remaining job (cause, narrative, rival choice, neutral title) is narrow enough to check line by line, and the checks double as the evaluation suite. Prompt wording then becomes a second-order lever, worth tuning only where the fixture suite shows first-pass failures that re-asks keep catching.

The one decision only Tuomas can make is what "realistic" is for. If it is the demo, the rubric and code checks are the finish line. If it is a claim about Vireon, replay becomes necessary, but it then needs real event data and a stated tolerance before any prompt is tuned against it.
