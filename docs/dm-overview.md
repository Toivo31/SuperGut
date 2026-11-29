# How the DM works

*Snapshot of the online Claude Doc [How the DM works](https://claude.ai/artifact/LTscmMwZNcL6ynYZfKpXv9), 2026-11-28.*

**Brief.** The DM (dungeon master) is the referee; the decision model is the dice. Each month the DM turns the firms' free-text moves into a realistic set of possible futures: it rates each move's difficulty (a D&D difficulty class), writes scenarios whose mix of outcomes follows that difficulty, lets moves interact, and prices what each outcome costs and pays. **The decision model alone estimates how likely each scenario is**, and code samples one from its probabilities. Since 2026-11-29 it also rates each move's difficulty (`dm.rater_source: "decision_model"`, on in `configs/dm_dynamics.json`), with the LLM rater as the fallback. The DM's difficulty and odds stay inside the DM: they shape the scenarios and the stakes and are kept for the audit, but are never sent to the decision model. LLMs write moves and stories; the decision model judges difficulty; code holds prices, effect sizes, outside events and every number's source. The economics then plays out in the Bertrand-Nash price game. Status: everything marked built or tier 1 below is on main (Slice 1 in PR #9, tier 1 in PR #14), switched on with `sim-backend/configs/dm_dynamics.json`. Tiers 2 and 3 are dropped for the hackathon. For the mechanics with real numbers and a worked example, see [Inner logic, in detail](#inner-logic-in-detail).

**Roll first (default in `configs/dm_dynamics.json`, `dm.outcome_source: "d20"`, 2026-11-28).** A month now runs:
1. firms move;
2. the decision model sets each move's DC and price multiplier in one batched, blind call (the LLM rater takes over if it fails), judging both the step funded this month and how well it fits a pump and separator maker;
3. code rolls d20 + modifier against the DC for each move, giving success, success with cost, partial or failure (`dm.log.rolls`, `dm.moves[f].roll`: d20, modifier, DC, margin, outcome);
4. knowing those outcomes, the judge writes 3 to 6 scenarios of what happens next. Code fixes every mover's outcome in every scenario, so scenarios differ only in consequences: interactions, rival reactions, pool events, and inventive side consequences (a failed pump project leaves a test rig that draws an aerospace customer);
5. the mapper turns each scenario into effects. Every effect carries `effect_class`:
   - `individual`: the move's own result, sized by code from the outcome and the budget;
   - `interaction`: only for firms whose moves collide on that input, at most 5%;
   - `serendipity`: a small lucky gain from a firm's own move, at most 2% (`dm.serendipity_max_pct`);
   - `event`: from the pool;
6. the decision model (or equal odds) picks one scenario.

`outcome_source: "jev"` asks the decision model's `roll_outcomes(request)` for the outcomes and falls back to d20, with a note, if it has none. `"scenarios"` is the earlier tier 1 flow, where the DC shapes the scenario mix. Firms now see their own last three moves and how each turned out (`my_recent_moves`), and are told to learn from them. Funded cost cuts show a negative `pct_equiv`.

## One month, step by step

1. **Firms move** (LLM, built). Each firm writes any move plus a budget in EUR M. It sees prices, shares, last month's moves and news, its cash headroom, and a short list of what money buys on average at its current state (for example, +10% capacity about EUR 20M). These are the yardstick's list prices; the firm is told that moves can fall short. The game has no fixed end.
2. **Normalise** (code, built). This step parses the budget and caps it at available cash. Cheap or "hold" moves need no roll. It strips numbers and "easy, guaranteed" words, so the judges see a neutral paraphrase.
3. **Outside events** (code, tier 1, built; `sim/events.py`). Code draws from a written pool of 5 sourced events: the tariff regime, an uncertainty shock, an anti-dumping petition, a supply disruption and retaliation. Their odds depend on the state; for example, a hot plant is more likely to have a disruption. Events that fire are facts the stories must respect.
4. **Stories** (narrator LLM, built; DC plan tier 1, built). It writes 3 to 6 scenarios about the whole month ("given all the decisions, what happens next"), with an outcome tag for each firm: success, success with cost, partial or failure. With the rater on, it writes exactly 6, and **the DC sets how many of them show each move working**: the d20 chance times 6 (routine 5 of 6, standard 4, hard 2, very hard or near impossible 1). A hard project still gets its success scenario. When several firms chase the same thing (everyone expanding in the US), at least one scenario must show the moves colliding. Invented outside hits on numbers follow `dm.external_rule` (default `collision`, decided 2026-11-28): they are kept only for firms whose moves chase the same input that month, only on that input, at most 5% (`dm.collision_max_pct`). `pool_only` drops them all; `free` is the old behaviour (any firm, up to 10%). So if all three fund R&D, engineers can get scarce for all three, but a firm that did nothing related is never hit. Code checks the coverage rules (a quiet month, a falls-short case for each move, an outside driver), asks again once, then fills from a template. Each funded effect also carries `pct_equiv` (the % change, or access points, it buys at list price) and `lag_months`, so the UI can say "+2.4 points of market access in 3 months" instead of euros. With the event pool on, outside scenarios only narrate; their effects come from the pool. The narrator is asked to make at least one scenario a **tail event** (usually negative, sometimes positive, more than one allowed), labelled `tail: negative | positive | none` in `scenarios.json`. Tails obey the same rules, caps and event pool as any scenario, so the label changes no numbers. Every DM judging prompt (narrator, rater, mapper) has a neutrality rule: no firm is favoured over another, whether an LLM or a human plays it. *Planned:* a good, a mixed and a bad story per firm instead of shared scenarios.
5. **Map to inputs** (mapper LLM, built). It turns each story into lines like "F2 appeal +5% (funded)" or "F1 capacity −2% (external)".
6. **Price** (code yardstick, built). The list price of each input change comes from the calibrated stock laws. For example, +10% appeal through R&D costs about EUR 224M and takes 12 months. **Every price and its sources: [dm-yardstick.md](dm-yardstick.md).**
7. **Rate** (decision model since 2026-11-29, LLM rater as fallback; `dm.rater_source`; `sim/rater.py`, `rate_moves()` in `examples/decision_model/project_calm.py`). The decision model answers two multiple-choice questions per move (level, cost multiplier); details in [The DC](#the-dc-how-hard-is-the-move). The LLM rater, described next, is what runs with `rater_source: "llm"` or when the decision model fails. It runs before the stories. It doesn't see the budget or which firm wrote the move, but it is told how many other firms try something similar this month. It gives a difficulty class on the D&D ladder (routine DC 10, standard 15, hard 20, very hard 25, near impossible 30) and a price multiplier from a menu (0.33x to 3x), and says whether it follows or departs from similar past rulings. Code bounds the multiplier inside a band (±ln 3 for new kinds of move, narrower once 3 or more precedents exist) and caps difficulty and price together at 1.5 logits. *Without it, every move is rated "standard" at 1x.*
8. **Precedent book** (code, tier 1, built; `sim/precedents.py`). Every ruling is stored and the most similar ones are shown to the LLM rater next time, like case law. The decision model does not see precedents, so its rulings count as novel. Old rulings fade (half-life 24 months), and 10% are re-priced blind before they count. The 24 human-levelled anchor moves (`sim/data/reference_moves.csv`) are its frozen "constitution".
9. **Rulebook odds** (code, built; D&D form tier 1, built, `sim/rulebook.py`). The D&D check: d20 + modifier against the DC. The modifier is +4 for a competent professional (ability +2, proficiency +2), plus 5 points per logit of the economic score (ln coverage + stock bonus). Coverage for the odds is at least 1, because the success scenario only ever delivers what the budget buys: an over-ambitious aim (say market access 0.9 to 1.0 for EUR 6M) no longer drops the odds to 0%; its ambition shows in the rater's DC, and its payoff stays capped by spend (fixed 2026-11-28 after a live run). Meet the DC = success; miss by 1-2 = success at a cost; miss by 3-4 = partial; miss by 5+ = failure. These odds are the DM's own view: they shape the scenario mix and size the stakes (the uplift), and they are logged for the audit. They are not sent to the decision model.
10. **Pick** (decision model). The decision model receives the scenarios with their stakes (aims, allotments, impact previews) and returns a probability for each; code samples one. Decided 2026-11-28: with the rater on, the request carries no difficulty, odds or code priors. When the model is off, the stand-in picks uniformly, and because the DC shaped how many scenarios show each outcome, a uniform pick roughly follows the difficulty. (The earlier 64% vs 11% gap came from the old stand-in prior over shared scenarios; see [dm-results.md](dm-results.md).)
11. **Pay out** (code, built). Delivered value is at most what the money buys at list price × the band share (full, half or a tenth), with cost overruns from sourced distributions. Money is conserved.
12. **Market** (code, built). Effects enter the stocks and inputs with realistic lags. Multiplicative effects on one input in one month are capped together at 0.5x to 2x. The Bertrand-Nash solver sets prices and shares, so competition between firms comes from the economics, not the stories.

## Inner logic, in detail

This section explains how the numbers inside the DM are made, in the order the code runs them. It describes the live setup (`configs/dm_dynamics.json`: rater on, d20 odds, event pool on). Every number below was computed with the code on main at the starting state of the default config (three identical firms, cash EUR 131.7M, headroom EUR 92.2M). Code: `sim/dm.py` (`DungeonMaster.run`), `sim/rater.py`, `sim/rulebook.py`, `sim/yardstick.py`, `sim/precedents.py`, `sim/events.py`.

### The DC: how hard is the move?

The decision model gives each move one of five levels (the LLM rater does this when the decision model is unavailable). Each level has a D&D difficulty class (DC):

| Level | DC | Meaning given to the rater (the decision model sees the same wording as answer options) |
|---|---|---|
| routine | 10 | Done often, little can go wrong |
| standard | 15 | Normal project risk, about even odds |
| hard | 20 | Ambitious, many things must go right |
| very_hard | 25 | Rarely achieved |
| near_impossible | 30 | Contradicts physics, markets or regulation |

The rater sees a neutral paraphrase of the move (numbers and words like "easy" or "guaranteed" stripped), the input it seems to aim at (guessed by keyword, for example "factory" means capacity), how many other firms aim at the same input this month, and up to 4 similar past rulings. It does not see the budget or which firm made the move. Moves are labelled A, B, C in a random order. If several firms chase the same input, the rater is told to make the level harder. If the rater call fails, every move is "standard". A cheap move (under EUR 0.5M) or a plain "hold" needs no roll and always succeeds.

**With the decision model as rater (`dm.rater_source: "decision_model"`, the live setup since 2026-11-29).** The same blind information goes to the decision model's `rate_moves()`: the paraphrase, the aimed input and direction, and how many other firms chase the same input. It sees no budget, firm id, market state or precedents. All roll moves go in one `/predict` call with two questions each: "How hard is this move?" with the five levels as choices, and "How does its real cost compare with a typical project?" with the seven menu multipliers as choices. The model returns a probability per choice. The level is the one whose DC is nearest the expected DC Σ p·DC, and the multiplier is the menu value nearest the probability-weighted geometric mean. The decision model is not trained on difficulty, so these are its plausibility judgements, not calibrated odds. In a first live test on a MacBook Air (10 moves, cold cache, 109 s) ordinary moves landed at DC 14 to 17, a debt-funded acquisition at 20, a consumer smartphone brand at 23, and perpetual motion or a Mars plant at 29. If the call fails for any reason, the LLM rater runs instead and `ratings.json` records `rater: llm` with a `rater_note`. Check it on a running service with `python tools/try_dc_rater.py`.

### The modifier: what the firm brings

The modifier is the firm's "character sheet". Code computes it from the stocks, never an LLM. It starts as a score in logits:

m = proficiency 0.4 + stock bonus − growth penalty − financing penalty

- **Stock bonus**, clipped to ±1. For an R&D-type aim (appeal or unit cost): 0.5 × ln(own knowledge / rivals' average). For a customer or access aim: 0.5 × ln(own customer base / rivals' average). Capacity aims get no stock bonus.
- **Growth penalty**: 1 × (recent growth − 20%/yr), only above 20%/yr. Fast-growing firms stumble more.
- **Financing penalty**: 1 × ln(budget / headroom), only when the budget exceeds headroom (cash minus one month of operating cost).

The score is turned into d20 points: **points = 4 + 5 × (m − 0.4)**. An average firm gets +4 (a competent professional: ability +2, proficiency +2). Examples: twice the rivals' knowledge on an R&D move gives +5.7. A EUR 150M budget against EUR 92M headroom costs 2.4 points.

### The check: from DC and modifier to odds

The D&D check is d20 + points against the DC. The chance of reaching a target T is (21 − T + points) / 20, clipped to 0..1. The margin sets the degree of success:

| Roll result | Outcome tag | What the firm gets |
|---|---|---|
| Meets the DC | success | The full allotment V (see below) |
| Misses by 1–2 | success_with_cost | V, plus a cost overrun drawn at random |
| Misses by 3–4 | partial | Half of V |
| Misses by 5+ | failure | 10% of the budget, as "fail forward" (at most V) |

For an average firm (+4), the odds per level are:

| Level | success | success_with_cost | partial | failure | Works (first two) |
|---|---|---|---|---|---|
| routine | 75% | 10% | 10% | 5% | 85% |
| standard | 50% | 10% | 10% | 30% | 60% |
| hard | 25% | 10% | 10% | 55% | 35% |
| very_hard | 0% | 10% | 10% | 80% | 10% |
| near_impossible | 0% | 0% | 0% | 100% | 0% |

These odds stay inside the DM. They do two jobs: they set the scenario mix, and they set the stakes (the uplift, below).

### How the DC shapes the scenarios

The DC is set **before** the stories are written. Code then tells the narrator exactly how many of the 6 scenarios must show each move working:

works in = round(P(works) × 6), at least 1 and at most 5

So routine works in 5 of 6, standard in 4, hard in 2, and very hard or near impossible in 1. One of the 6 is always a quiet month in which every move succeeds, and it counts as one of the working ones. Each move therefore keeps at least one success scenario and at least one shortfall scenario. Other plan rules: one scenario has a driver no firm chose (an outside event or a rival's reaction). If several firms aim at the same input, at least one scenario must show them colliding.

Code then checks the narrator's set. The DC mix may be off by one. If it is further off, or a coverage rule is broken, the narrator is asked once more, and the set with fewer violations is kept. Templates can fill missing coverage slots, but the DC mix is never forced.

This mix is computed from the DC and the stock modifier only, because the aim and its price are not known until the stories are mapped. So spending more than the list price does not add working scenarios. It only lowers the overrun risk (below).

### Stakes: list price, uplift, allotment and overruns

After the stories, the mapper LLM turns each one into input lines, for example "F2 capacity +20% (funded)". Sizes snap to 1, 2, 5, 10 or 20%. The move's **aim** is the funded lines in its most ambitious success scenario. Then code prices it:

1. **List price** of the aim at the firm's current state, from the yardstick ([dm-yardstick.md](dm-yardstick.md)). For example, +20% capacity costs EUR 39.4M.
2. **Uplift u.** Harder moves fail more often, so a success must pay more per euro for the expected value to equal the list price. u = (1 + expected overrun − 0.1 × P(failure)) / (P(success) + P(success_with_cost) + 0.5 × P(partial)), capped at 3. With +4 points: routine 1.19, standard 1.61, hard 2.56, very hard and near impossible 3.0 (the cap).
3. **Price multiplier** M from the decision model, or the LLM rater as fallback (below).
4. **List budget** L = list price × M / u. This is what the move "should" cost at this difficulty. **Coverage** c = budget / L.
5. **Allotment** V = min(list price of the aim, u × budget / M). This is the most the move can deliver, so a payoff can never exceed the aim, and an underfunded move gets less.
6. **What each outcome pays**: the table in the check section above. The budget is always spent.
7. **Overrun** (only in success_with_cost scenarios): code draws a multiplier X. It is lognormal with σ 0.2 for pure capacity moves and Pareto with α 2.3 for anything else (heavier tail). The extra cost is max(0, X × min(L, budget) − budget), paid from cash next round. A budget well above L absorbs the overrun.

### The price multiplier and the precedent book

The rater (the decision model, or the LLM rater as fallback) also says how this plan's real cost compares with the list price. It picks from a menu: 0.33, 0.5, 0.7, 1, 1.4, 2 or 3. Below 1 means a clever, specific plan, and above 1 means a vague or unproven one. The LLM rater also says whether the move follows a past ruling, distinguishes itself from one, or is novel. Decision-model rulings are always novel.

Code then bounds the multiplier:
- It blends the pick with the precedents in log space. A novel move uses 0.7 × the LLM's pick and no precedents. "Follow" uses 0.3 × the LLM's pick + 0.6 × the precedents. "Distinguish" uses 0.6 and 0.2. A "follow" whose pick is far from the precedents (more than 0.22 in log) is treated as "distinguish".
- It soft-clips the result to a band: ±ln 3 for a new kind of move, ±ln 1.7 once 3 or more similar precedents exist.
- It caps difficulty and price together at 1.5 logits. Each level step away from standard counts 1 logit. So a hard move keeps at most ±0.5 of price room, and a very hard or near-impossible move is always priced at 1×.

Every ruling goes into the precedent book. The 4 most similar rulings (by word overlap, same direction of change, fading with a 24-month half-life) are shown to the LLM rater next time. 10% of new LLM rulings are re-priced blind, without precedents (decision-model rulings are skipped, because the model never sees precedents). If the blind price differs too much, the ruling is marked "unverified" and is not shown again. The book starts with 24 human-levelled anchor moves from `sim/data/reference_moves.csv`, which never fade. After the draw, each ruling records how the move went.

With the rater on, the multiplier changes the list budget, the allotment and the overrun base. It does not change the scenario mix.

### Outside events

Outside events do not come from the stories. Each month, before the narrator writes, code draws from a pool of five events with state-dependent odds:
- the tariff regime, a Markov chain over +0, +10 and +25 points on all EU firms;
- a policy-uncertainty shock that doubles the odds of a tariff change;
- an anti-dumping petition against a fast-growing firm, followed half the time by a 10–30 point duty 9 months later;
- a supply disruption, twice as likely above 90% utilisation, cutting capacity 10–40% and raising unit cost 5–15% for 1 to 6 months;
- EU retaliation after a US hike, which makes another hike likelier.

The events that fire are told to the narrator as facts, and the likeliest risks as worries. Their effects are applied by code **in every scenario**, whatever the decision model picks. The narrator's outside-event scenario only tells the story and changes no numbers. Probabilities and sources are in `sim/data/dm_params.json`. Every draw is logged in `events.json`.

### What the decision model sees and does not see

| Sees | Does not see |
|---|---|
| The full public and private state | The level, the DC, the modifier, the d20 odds |
| Each move's text and rationale | The code prior per scenario |
| Each move's paraphrase, aim, aim list value, allotment, budget and headroom | The price multiplier and the precedents |
| Each scenario's story, outcome tag per firm, effects and impact preview | How many working scenarios the DC asked for |

The hidden fields are still written to the run folder for the audit (`ratings.json`, the `dm_odds_*` columns of `decisions.json`, `scenarios.json`). So the DC influences the decision model only through which scenarios exist and how large their stakes are. The decision model's probabilities alone decide which scenario happens. When the model is off or fails, the stand-in picks uniformly. A move's chance of working is then simply its share of working scenarios, for example 4 in 6 for a standard move.

### Worked example: a moon base and a second shift

Two average firms each spend EUR 30M in the same month, and both aims map to **+20% capacity** (list price EUR 39.4M). F1 writes "Build a pump factory on the moon to serve Earth from orbit". F2 writes "Add a second shift and extra equipment to raise capacity". Both aim at capacity, so the rater is told that one other firm tries something similar, and one scenario must show them colliding.

| | F2: second shift | F1: moon base |
|---|---|---|
| Rater level (DC) | standard (15) | near_impossible (30) |
| Rater multiplier, after bounds | picks 1.4 → 1.26 | picks 3 → 1.0 (the joint cap leaves no price room) |
| Modifier | +4 (capacity: no stock bonus, budget under headroom) | +4 |
| d20 odds at list price (works) | 60% | 0% |
| Scenario mix (of 6) | works in 4, short in 2 | works in 1 (the quiet month), short in 5 |
| Uplift u | 1.61 | 3.0 |
| List budget L, coverage c | 30.9M, 0.97 | 13.1M, 2.28 |
| Allotment V | 38.3M (just underfunded) | 39.4M |
| Success / partial / failure pays | 38.3M / 19.2M / 3.0M of capacity | 39.4M / 19.7M / 3.0M of capacity |
| Overrun in success_with_cost | lognormal; any X above 1 adds cost (half the draws) | practically never (needs X > 2.3) |
| Chance it works with a uniform pick | 4 in 6 | 1 in 6 |

The DC changes the moon base in three ways. It works in only one of the six futures. That future is a big payoff, because the uplift is high. And the rater cannot also discount or mark up its price. The decision model sees both moves, their aims and stakes, and the six stories, but not the DCs. It has to judge for itself that a lunar factory is unlikely. If it puts 5% on the quiet month, the moon base works 5% of the time. Under the uniform stand-in, it works 1 time in 6, because every move keeps at least one success scenario.

## Everything the code does on its own

Nothing in the DM happens silently. Every automatic step, fallback, clip and random draw is listed below, with where it shows up. "Round record" means `runs/<id>/round_NNN.json`. The other files are in `runs/<id>/export/`.

**LLM calls (all roles)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Retry | A call errors, times out or returns JSON that fails validation | Tries again up to `llm.retries` more times (default 1), waiting 1 s, 2 s, ... (at most 8 s) | `llm_calls.json`: `attempts`, `ok` |
| Fallback reply | Every attempt fails | Uses a fixed reply for that role (rows below) and carries on | `llm_calls.json`: `fallback: true`; `rounds.json`: `llm_fallbacks`; the report's health check |
| Budget stop | Spending reaches `llm.budget_usd_per_run` (default USD 0.10) | Stops the run | `manifest.status: failed` |
| Model per role | Always | `llm.role_models`: DM roles (`dm_`) run on `openai/gpt-4o-mini`, firms on `llm.model` (mistral-nemo) | `llm_calls.json`: `model` |
| Mock mode | `--mock` | Canned, seeded replies; no network, no cost | `manifest.llm_mock` |

**Moves (code, before any judge sees them)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Firm fallback | The firm LLM fails twice | Move "Hold course this month." with budget 0, so no roll | `decisions.json`: `rationale: fallback`; `rounds.json`: `move_sources` (`llm`, `fallback` or `human`) |
| Budget parsing | Always | Takes the `budget_eur_m` field. If it is text or missing, takes the first money amount in the move text ("50k" = 0.05, "1.2bn" = 1200). If there is none, the budget is 0 | `decisions.json`: `budget_source` (`field`, `move_text` or `none`) |
| Cash cap | Budget above cash minus payments already due next month | Cuts the budget to what is available. There is no debt | `decisions.json`: `cash_capped`, `budget_requested_eur_m` |
| No roll | Budget under EUR 0.5M, or a hold-type move ("hold", "maintain", "wait", ...) with no budget | No check; the move succeeds in every scenario | `decisions.json`: `no_roll` |
| Text stripping | Always | Removes numbers, money amounts and hype words ("easy", "guaranteed", "bold", "massive", ...) before the rater and narrator see the move | `paraphrase` in the decision request and `ratings.json` |

**Rater (rater on)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Blind labels | Always | Shuffles the firms (seeded) and labels them A, B, C. The rater sees no budget and no firm id, only how many other firms try something similar | `ratings.json`: `label` |
| Who rates | `dm.rater_source` | `decision_model`: one batched `rate_moves()` call; any error, timeout or bad level falls back to the LLM rater for that round. `llm`: the LLM rater only | `ratings.json`: `rater` (`decision_model` or `llm`), `rater_note`, `dc_expected` |
| Snapping | Always | A level must be one of the five; a bad level counts as a failed call. The multiplier snaps to the nearest menu value (0.33 to 3) | `ratings.json`: `level`, `m_llm` |
| Bounding | Always | Blends the multiplier with similar precedents, squashes it into a band (± ln 3, or ± ln 1.7 once 3 or more precedents exist), and caps price and difficulty together at 1.5 logits. A "follow" outside ± 25% of the precedent is reclassified as "distinguish" | `ratings.json`: `m_final`, `audit` (`clipped`, `joint_cap_bound`, `reclassified`) |
| Rater fallback | The decision model and then the LLM rater fail (the LLM twice) | Every move "standard" at 1×; nothing is added to the precedent book | `ratings.json`: `reason: fallback` |
| Blind re-check | 10% of new rulings (seeded draw) | Asks again without precedents; a ruling more than 25% off is marked `unverified` and not shown again | `ratings.json`: `blind_recheck`; `precedents.json`: `status` |
| Outcome memory | After each draw | Writes the drawn tag into that move's precedent | `precedents.json`: `outcome` |

**Scenarios (narrator and die check)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Narrator view | Always | Shows shares, last month's moves and human-control headlines; no prices, growth or market size | `llm_calls.json` (`user`) |
| DC mix target | Rater on | Successes per move = d20 chance × 6, rounded, kept between the registry's minimum success and shortfall counts | Round record `dm.log.dc_mix` and `dc_mix_result` |
| Die check | Always | Checks: 3 to 6 scenarios; a valid tag per roll move; exactly one quiet scenario; one outside or rival scenario that does not repeat a recent event type; a shortfall scenario naming each roll firm; a success scenario for each funded move; no money, price or "success" words | `rounds.json`: `dm_die_check_first_pass` |
| Re-ask | The check fails | Asks once more, listing the violations, and keeps the set with fewer violations. The DC mix counts as a violation here but is never forced | `rounds.json`: `dm_die_check_passed`; round record `dm.log.reasks` |
| Template fill | It still fails | Code repairs the set: a missing tag becomes success in the quiet scenario and partial elsewhere; money words are removed and price words replaced; extra quiet scenarios become move scenarios; template scenarios are added ("A quiet month", "F2 falls short", "Component deliveries slip") | `rounds.json`: `dm_template_filled`; `scenarios.json`: `source: template` |
| Narrator fallback | The narrator fails twice | Templates build the whole set | Same as above |

**Effects (mapper and code)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Size snapping | Always | Mapper sizes snap to 1, 2, 5, 10 or 20% | `scenarios.json`: `lines` |
| Rejected lines | Unknown firm or input, prices or growth, funded one-off money, a funded line that worsens the firm's own input, outside lines in the quiet scenario, outside lines in an `outside_event` scenario while the event pool is on | Line dropped, with a reason | `scenarios.json`: `rejected` |
| Aim | Always | The aim is the funded lines of the firm's most valuable clean-success scenario (duplicates merged). If the mapper found none, a keyword guess picks the input and sizes it to what the budget buys | Decision request and `decisions.json`: `dm_aim`; `aim_source` (`mapper` or `code_heuristic`) |
| Funded size | Always | Code resizes funded lines: full allotment in a success; full plus a drawn overrun in a success at a cost (lognormal for capacity-only moves, Pareto otherwise; seeded); half in a partial; 10% of the budget in a failure. The budget is paid next month in every outcome. Coverage counts at most 4× | `scenarios.json`: `overrun`; `effects_applied.csv` |
| Outside caps | Mapper outside lines | At most 10% per input; one-off money at most 0.25 months of revenue | `effects_applied.csv`: `clipped` |
| Joint clip | All multiplicative effects on one input in one month | Composed and clipped to 0.5× to 2× | Round record `dm.x_cap` |
| Ledger check | Every scenario | Funded euros equal the allotment share; nothing touches prices, growth, market size or tariffs; values are finite | `rounds.json`: `dm_ledger_ok`; the report's "Money adds up" |

**Decision model and draws**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Uniform swap | DM on and the model or fallback is `uniform` | Replaced by `prior`. With the rater on, the request has no priors, so it picks uniformly | `rounds.json`: `decision_model_id` |
| Model failure | Error, timeout, missing or unknown ids, negative values, or all zero | The fallback decides the round; probabilities that do not sum to 1 are renormalised | `rounds.json`: `decision_model_fallback_used`, `probability_warning` |
| `x_override` | DM on | Ignored with a warning | `rounds.json`: `probability_warning` |
| Hidden fields | Rater on | The DC, odds, coverage and code priors are left out of the request, but they are still computed and exported for the audit | `ratings.json`, `decisions.json` (`dm_odds_*`), `scenarios.json` |
| Random streams | Always | Separately seeded: scenario sampling and R&D noise (`seed`), DM overruns (`seed` + 7919), rater labels and re-checks (`seed` + 15485863), event pool (`seed` + 104729). The same seed and the same LLM replies give the same run | `config.json`: `seed`; `events.json`: every draw with its `p` |

## Who decides what

| Part | Decided by | Why |
|---|---|---|
| What firms try | Firm LLMs | Open-ended strategy |
| How the month reads | Narrator LLM | Creativity and texture |
| How hard a move is (DC), cost multiplier | Decision model (LLM rater as fallback), bounded by code | Judgement, on a checkable scale |
| Modifiers | Code, from the stocks | Like a character sheet: fixed rules with sources |
| How many scenarios show each outcome | Code, from the DC | Difficulty shapes the options |
| List prices, odds, effect sizes | Code | Reproducible and sourced |
| How likely each scenario is | Decision model | Its job; it never sees the DC, so it is an independent estimate |
| Which scenario happens | Code samples from the model's probabilities | Reproducible |
| Outside events | Code, from the pool | Frequencies you can audit |
| Prices and shares | Bertrand-Nash solver | Economics |

## How you can audit it

- **Parameter registry** (`sim/data/dm_params.json`): every DM-dynamics number has a label (S sourced, S-dir direction only, U unverified lead, D design value) and a source. Each run writes `parameters_used.json`.
- **Logs**: every draw logs its probability and the random number (`events.json`). Every move logs its price, multiplier, rating, odds and outcome (`ratings.json`, `decisions.json`), and the precedent book is exported (`precedents.json`).
- **Run report**: "Can we trust this run?" checks that the money adds up, outcomes follow the odds, stories follow the rules, LLM fallbacks are counted and prices are solved.
- **Human checks**: Tuomas rates the 24 anchor moves and about 30 stories. Kappa ≥ 0.6 and ≥ 80% plausible are the pass bars (`tools/dm_label_tools.py`).

## Roadmap

- **Tier 1, built (PR #14):** parameter registry and logs; rater with multiplier and precedent book; D&D rulebook (DC ladder, d20 check, degrees of success); DC-shaped scenario mix and move interactions; 5-event pool. Switched on with `sim-backend/configs/dm_dynamics.json` (`dm.odds_model: d20`, `dm.dynamics.rater`, `dm.dynamics.events`).
- **Dropped (2026-11-28):** the per-firm code draw. It would take the pick away from the decision model.
- **Dropped for the hackathon (2026-11-28, Tuomas: keep it safe and simple):** tier 2 (debt and distress, US-presence hysteresis, learning curves, lumpy capacity) and tier 3 (story assets, rival chains). They are researched and ranked in [research/Nonlinear dynamics for the DM.md](research/Nonlinear%20dynamics%20for%20the%20DM.md) for later.
- **Left out on purpose:** Red Queen erosion, business-stealing penalties and DM-written rival price moves, because the price game already produces those effects.
- **Open, not changed:** the capacity cost curve is idle at the 60% utilisation chosen for tariff pass-through. Raising utilisation (the calibration thread fitted 0.78) would make capacity bind but changes the calibration.

Sources: [research/Nonlinear dynamics for the DM.md](research/Nonlinear%20dynamics%20for%20the%20DM.md) and [research/Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md).
