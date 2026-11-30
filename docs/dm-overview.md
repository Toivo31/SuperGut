# How the DM works

*This repo file is the current version. The online Claude Doc [How the DM works](https://claude.ai/artifact/LTscmMwZNcL6ynYZfKpXv9) is an older snapshot. Checked against the code on 2026-11-29.*

**Brief.** The DM (dungeon master) is the referee. Each month it turns the firms' free-text moves into a small set of possible futures. First a rater LLM gives every move a difficulty class (DC), as in D&D. Then code rolls a d20 for each move against its DC, which decides whether the move succeeds, succeeds at a cost, partly succeeds or fails. Knowing those outcomes, a narrator LLM writes **4 scenarios** of what happens next: how the outcomes play out, how the moves collide, how rivals react, the outside events drawn from a sourced pool, and small side consequences. One scenario is always quiet and one is always a tail event (a dramatic shock). The decision model ([Project CALM](project-calm.md), or equal odds when it is off) gives each scenario a probability, and code draws one. LLMs write moves, stories and difficulty judgements; code holds the dice, prices, effect sizes, caps and outside events. The economics then plays out in the Bertrand-Nash price game. This is the live setup in `sim-backend/configs/dm_dynamics.json`, which the main UI uses. For the mechanics with real numbers and a worked example, see [Inner logic, in detail](#inner-logic-in-detail).

## One month, step by step

This is the live flow (`dm.outcome_source: "d20"`, the roll-first design decided on 2026-11-28).

1. **Outside events** (code, `sim/events.py`). Code draws from a written pool of 5 sourced events: the tariff regime, an uncertainty shock, an anti-dumping petition, a supply disruption and EU retaliation. Their odds depend on the state; for example, a plant running hot is more likely to have a disruption. Events that fire are facts the stories must respect, and their effects apply in every scenario.
2. **Firms move** (firm LLMs). Each firm writes any move plus a budget in EUR M. It sees prices, shares, last month's moves and news, its own stocks and inputs, its cash headroom, a short list of what money buys at list price (for example, +10% capacity about EUR 20M), and its own last three moves with how each turned out (`my_recent_moves`). It is told to learn from them. In the main UI the player writes Vireon's move instead (default budget EUR 10M).
3. **Normalise** (code). It parses the budget and caps it at available cash. Moves under EUR 0.5M, or "hold" moves, need no roll and always succeed. It strips numbers and hype words ("easy", "guaranteed"), so the judges see a neutral paraphrase.
4. **Rate** (rater LLM, `sim/rater.py`). For each move the rater picks a level on the D&D ladder (routine DC 10, standard 15, hard 20, very hard 25, near impossible 30) and a price multiplier from a menu (0.33x to 3x). It rates the step this month's budget funds, and how far that step is from making and selling pumps and separators. It sees neither the budget nor which firm made the move, but it is told how many other firms try something similar. Code bounds the multiplier (a band plus a joint cap with the difficulty) and stores every ruling in a precedent book (`sim/precedents.py`), which is shown to the rater next time like case law.
5. **Roll** (code, `sim/rulebook.py`). d20 + modifier against the DC. The modifier is +4 for an average firm, adjusted from its stocks (knowledge or customer base relative to rivals, too-fast growth, a budget above headroom). Meet the DC = success; miss by 1-2 = success at a cost; miss by 3-4 = partial; miss by 5+ = failure. The roll is logged (`dm.moves[f].roll`: d20, modifier, DC, margin, outcome).
6. **Stories** (narrator LLM). Knowing the rolled outcomes, it writes 4 scenarios about the whole month. Code forces every mover's rolled outcome into every scenario, so the scenarios differ only in what happens next. Rules: one quiet scenario (nothing beyond the rolled outcomes), at least one driven by something no firm chose (an outside event or a rival's reaction), at least one tail event that is not the quiet one, and, when several firms chase the same thing, at least one scenario where they collide. Every narrative says what happens to every firm's move. Code checks these rules, asks again once, then repairs the set from templates.
7. **Map and price** (mapper LLM, then code). The mapper turns each story into input lines such as "F2 capacity +5%". Code sizes them. Each effect carries an `effect_class`:
   - `individual`: the move's own result. Code sizes it from the outcome, the budget and the yardstick's list prices ([dm-yardstick.md](dm-yardstick.md)): the full allotment for a success, half for a partial, a tenth of the budget for a failure. The budget is always paid.
   - `serendipity` and `side_cost`: a small consequence of a firm's own move (the mapper's "side" lines). A lucky gain is capped at +6% (`dm.serendipity_max_pct`), and a bad side effect at -15% (`dm.side_cost_max_pct`).
   - `interaction`: a hit from another firm's move, kept only for firms whose moves chase the same input that month, at most 15% (`dm.external_rule: collision`, `dm.collision_max_pct`).
   - `event`: from the pool.
8. **Pick** (decision model). The decision model receives the state, the moves and the 4 scenarios with their effects and impact previews, and returns a probability for each. It does not see the DCs, the rolls or the odds. Code draws one scenario. If the model is off or fails, every scenario gets equal odds.
9. **Market** (code). Effects enter the stocks and inputs with realistic lags. All multiplicative effects on one input in one month are capped together at 0.5x to 2x. The Bertrand-Nash solver then sets prices and shares, so competition between firms comes from the economics, not the stories.

**Other modes.** `dm.outcome_source: "scenarios"` (the code default when `dm_dynamics.json` is not used) is the earlier flow. There, no roll happens: the DC sets how many scenarios show each move working (with 6 scenarios: routine 5, standard 4, hard 2, very hard or near impossible 1), and the decision model's pick decides the outcome. A third mode lets the decision model return the outcomes instead of the d20 (`roll_outcomes(request)`). It falls back to the d20, with a note, when the model has no such method.

## Inner logic, in detail

This section explains how the numbers inside the DM are made, in the order the code runs them. It describes the live setup (`configs/dm_dynamics.json`: rater on, roll first, event pool on, 4 scenarios). Every number below was computed with the code at the starting state of the default config (three identical firms, cash EUR 131.7M, headroom EUR 92.2M). Code: `sim/dm.py` (`DungeonMaster.run`), `sim/rater.py`, `sim/rulebook.py`, `sim/yardstick.py`, `sim/precedents.py`, `sim/events.py`.

### The DC: how hard is the move?

The rater LLM gives each move one of five levels. Each level has a D&D difficulty class (DC):

| Level | DC | Meaning given to the rater |
|---|---|---|
| routine | 10 | Done often, little can go wrong |
| standard | 15 | Normal project risk, about even odds |
| hard | 20 | Ambitious, many things must go right |
| very_hard | 25 | Rarely achieved |
| near_impossible | 30 | Contradicts physics, markets or regulation |

The rater sees a neutral paraphrase of the move (numbers and words like "easy" or "guaranteed" stripped), the input it seems to aim at (guessed by keyword, for example "factory" means capacity), how many other firms aim at the same input this month, and up to 4 similar past rulings. It does not see the budget or which firm made the move. Moves are labelled A, B, C in a random order. If several firms chase the same input, the rater is told to make the level harder. If the rater call fails, every move is "standard". A cheap move (under EUR 0.5M) or a plain "hold" needs no roll and always succeeds.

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

These are the odds of the roll. They stay inside the DM: the decision model never sees them. They also set the stakes (the uplift, below).

### The roll, and the scenarios around it

Code rolls one d20 per move from its own random stream (`seed` + 31337), with the modifier from the stocks. The coverage of the budget does not enter the roll, because the aim and its price are only known after the stories are mapped. So spending more than the list price does not improve the roll. It only lowers the overrun risk (below).

The narrator then gets a plan: the rolled outcome of every move, which must appear in every scenario, plus the shape rules (4 scenarios, one quiet, one with an outside or rival driver, at least one tail that is not the quiet one, collisions shown when firms chase the same input). Every scenario except the quiet one gives every mover one concrete side consequence of its own outcome, different from scenario to scenario. Code checks the set. If a rule is broken, the narrator is asked once more and the set with fewer violations is kept. If it is still broken, code repairs it: it writes the rolled tags everywhere, adds a quiet or outside scenario from templates, marks a tail, and pads with stock outside scenarios (for example "Order postponed") if fewer than 4 are left.

**Earlier mode (`outcome_source: "scenarios"`).** No roll. The DC sets how many scenarios show each move working: round(P(works) × number of scenarios), at least 1 and at most all but one. The quiet scenario counts as a working one, so even a near-impossible move works in one scenario, and with equal odds it then works 1 time in 6. The roll-first design removes that quirk.

### Stakes: list price, uplift, allotment and overruns

After the stories, the mapper LLM turns each one into input lines, for example "F2 capacity +20% (funded)". Sizes snap to 1, 2, 5, 10 or 20%. The move's **aim** is the funded lines in its most ambitious success scenario. If the roll did not succeed, no scenario shows a success, so the aim is code's guess: the input named by the move's keywords ("factory" means capacity), sized to what the budget buys at list price. Then code prices it:

1. **List price** of the aim at the firm's current state, from the yardstick ([dm-yardstick.md](dm-yardstick.md)). For example, +20% capacity costs EUR 39.4M.
2. **Uplift u.** Harder moves fail more often, so a success must pay more per euro for the expected value to equal the list price. u = (1 + expected overrun − 0.1 × P(failure)) / (P(success) + P(success_with_cost) + 0.5 × P(partial)), capped at 3. With +4 points: routine 1.19, standard 1.61, hard 2.56, very hard and near impossible 3.0 (the cap).
3. **Price multiplier** M from the rater (below).
4. **List budget** L = list price × M / u. This is what the move "should" cost at this difficulty. **Coverage** c = budget / L.
5. **Allotment** V = min(list price of the aim, u × budget / M). This is the most the move can deliver, so a payoff can never exceed the aim, and an underfunded move gets less.
6. **What each outcome pays**: the table in the check section above. The budget is always spent.
7. **Overrun** (only in success_with_cost scenarios): code draws a multiplier X. It is lognormal with σ 0.2 for pure capacity moves and Pareto with α 2.3 for anything else (heavier tail). The extra cost is max(0, X × min(L, budget) − budget), paid from cash next round. A budget well above L absorbs the overrun.

### The price multiplier and the precedent book

The rater also says how this plan's real cost compares with the list price. It picks from a menu: 0.33, 0.5, 0.7, 1, 1.4, 2 or 3. Below 1 means a clever, specific plan, and above 1 means a vague or unproven one. It also says whether the move follows a past ruling, distinguishes itself from one, or is novel.

Code then bounds the multiplier:
- It blends the pick with the precedents in log space. A novel move uses 0.7 × the LLM's pick and no precedents. "Follow" uses 0.3 × the LLM's pick + 0.6 × the precedents. "Distinguish" uses 0.6 and 0.2. A "follow" whose pick is far from the precedents (more than 0.22 in log) is treated as "distinguish".
- It soft-clips the result to a band: ±ln 3 for a new kind of move, ±ln 1.7 once 3 or more similar precedents exist.
- It caps difficulty and price together at 1.5 logits. Each level step away from standard counts 1 logit. So a hard move keeps at most ±0.5 of price room, and a very hard or near-impossible move is always priced at 1×.

Every ruling goes into the precedent book. The 4 most similar rulings (by word overlap, same direction of change, fading with a 24-month half-life) are shown to the rater next time. 10% of new rulings are re-priced blind, without precedents. If the blind price differs too much, the ruling is marked "unverified" and is not shown again. The book starts with 24 human-levelled anchor moves from `sim/data/reference_moves.csv`, which never fade. After the draw, each ruling records how the move went.

The multiplier changes the list budget, the allotment and the overrun base. It does not change the roll.

### Outside events

Outside events do not come from the stories. Each month, before the narrator writes, code draws from a pool of five events with state-dependent odds:
- the tariff regime, a Markov chain over +0, +10 and +25 points on all EU firms;
- a policy-uncertainty shock that doubles the odds of a tariff change;
- an anti-dumping petition against a fast-growing firm, followed half the time by a 10–30 point duty 9 months later;
- a supply disruption, twice as likely above 90% utilisation, cutting capacity 10–40% and raising unit cost 5–15% for 1 to 6 months;
- EU retaliation after a US hike, which makes another hike likelier.

The events that fire are told to the narrator as facts, and the likeliest risks as worries. Their effects are applied by code **in every scenario**, whatever the decision model picks. The narrator's outside-event scenario only tells the story and changes no numbers. Probabilities and sources are in `sim/data/dm_params.json`. Every draw is logged in `events.json`.

### Side consequences and interactions

Beyond the move's own result, the mapper can write two kinds of extra lines:
- **Side lines** for a firm's own move, good or bad: a failed project's test rig draws a new customer (customer base up), or a public failure costs goodwill (customer base down). Lucky gains are capped at +6% per line and bad ones at -15%. An "external" line whose cause names only the firm's own move is reclassified as a side line, and an upward external line for a mover outside any collision counts as a lucky side gain (+6% cap).
- **External lines** caused by another firm or the market. Under `dm.external_rule: collision` (the default), code keeps them only for firms whose own moves chase the same input this month, only on that input, at most 15%. So if all three firms fund R&D, engineers can get scarce for all three, but a firm that did nothing related is never hit. In an outside-event scenario, external lines are dropped, because outside effects come only from the pool.

The quiet scenario has no side or external lines. One-off money (the wildcard) can never come from a funded or side line.

### What the decision model sees and does not see

| Sees | Does not see |
|---|---|
| The full public and private state, trimmed to fit CALM's 1,536-token input | The level, the DC, the modifier, the d20 roll and the odds |
| Each move's text and rationale | The code prior per scenario |
| Each move's paraphrase, aim, aim list value, allotment, budget and headroom | The price multiplier and the precedents |
| The 4 scenarios: story, outcome tag per firm (the same in every scenario), effects, tail label and impact preview | |

The hidden fields are still written to the run folder for the audit (`ratings.json`, the `dm_odds_*` columns of `decisions.json`, the round record's `dm.moves[f].roll`). With roll first, the dice decide each move's own outcome, and the decision model decides which consequences follow: which collision, rival reaction, tail and side effects happen. When the model is off or fails, each of the 4 scenarios gets equal odds.

### Worked example: a moon base and a second shift

Two average firms each spend EUR 30M in the same month. F1 writes "Build a pump factory on the moon to serve Earth from orbit". F2 writes "Add a second shift and extra equipment to raise capacity". Both aim at capacity, so the rater is told that one other firm tries something similar, and one scenario must show them colliding. Assume the mapper's success aim for F2 is **+20% capacity** (list price EUR 39.4M).

| | F2: second shift | F1: moon base |
|---|---|---|
| Rater level (DC) | standard (15) | near_impossible (30) |
| Rater multiplier, after bounds | picks 1.4, bounded to 1.26 | picks 3, bounded to 1.0 (the joint cap leaves no price room) |
| Modifier | +4 (capacity: no stock bonus, budget under headroom) | +4 |
| Roll odds | success 50%, at a cost 10%, partial 10%, failure 30% | failure 100% (the best total, 24, misses 30 by 6) |
| Uplift u | 1.61 | 3.0 |
| What it delivers | success: EUR 38.3M of capacity (+19.5%); partial: 19.2M (+9.7%); failure: 3.0M (+1.5%) | failure: 3.0M of capacity (+1.5%), a tenth of the budget |
| Overrun (success at a cost only) | lognormal; any draw above 1 adds cost (half the draws) | none (it never succeeds) |
| Paid | EUR 30M, plus any overrun | EUR 30M |
| Side consequences | at most +6% or -15% per line, in 3 of the 4 scenarios | the same caps; the narrator might write that the failure costs goodwill |

The moon base fails on every roll, so its owner pays EUR 30M for about 1.5% more capacity, plus whatever small side consequence the chosen scenario carries. The second shift succeeds 60% of the time. The decision model never sees these odds. It only chooses which of the 4 follow-on stories happens, for example whether the two capacity moves collide over technicians.

## Everything the code does on its own

Nothing in the DM happens silently. Every automatic step, fallback, clip and random draw is listed below, with where it shows up. "Round record" means `runs/<id>/round_NNN.json`. The other files are in `runs/<id>/export/`.

**LLM calls (all roles)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Retry | A call errors, times out or returns JSON that fails validation | Tries again up to `llm.retries` more times (default 1), waiting 1 s, 2 s, ... (at most 8 s) | `llm_calls.json`: `attempts`, `ok` |
| Fallback reply | Every attempt fails | Uses a fixed reply for that role (rows below) and carries on | `llm_calls.json`: `fallback: true`; `rounds.json`: `llm_fallbacks`; the report's health check |
| Budget stop | Spending reaches `llm.budget_usd_per_run` (default USD 0.50) | Stops the run | `manifest.status: failed` |
| Model per role | Always | Firms run on `llm.model` (default `anthropic/claude-haiku-5.5`). DM roles (`dm_`) run on `openai/gpt-4o-mini` through `llm.role_models`, unless a judge model is chosen (`llm.judge_model`, or the main UI's model picker, which defaults to Claude Haiku 5.5) | `llm_calls.json`: `model` |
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
| Snapping | Always | A level must be one of the five; a bad level counts as a failed call. The multiplier snaps to the nearest menu value (0.33 to 3) | `ratings.json`: `level`, `m_llm` |
| Bounding | Always | Blends the multiplier with similar precedents, squashes it into a band (± ln 3, or ± ln 1.7 once 3 or more precedents exist), and caps price and difficulty together at 1.5 logits. A "follow" outside ± 25% of the precedent is reclassified as "distinguish" | `ratings.json`: `m_final`, `audit` (`clipped`, `joint_cap_bound`, `reclassified`) |
| Rater fallback | The rater fails twice | Every move "standard" at 1×; nothing is added to the precedent book | `ratings.json`: `reason: fallback` |
| Blind re-check | 10% of new rulings (seeded draw) | Asks again without precedents; a ruling more than 25% off is marked `unverified` and not shown again | `ratings.json`: `blind_recheck`; `precedents.json`: `status` |
| Outcome memory | After each draw | Writes the drawn tag into that move's precedent | `precedents.json`: `outcome` |

**Scenarios (narrator and die check)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Narrator view | Always | Shows shares, last month's moves and human-control headlines; no prices, growth or market size | `llm_calls.json` (`user`) |
| Roll | Roll first (live) | One d20 per move from its own seeded stream; the outcome is written into every scenario, overriding whatever the narrator tagged | Round record `dm.log.rolls`, `dm.moves[f].roll` |
| DC mix target | `outcome_source: scenarios` only | Successes per move = d20 chance × number of scenarios, rounded, kept between the registry's minimum success and shortfall counts | Round record `dm.log.dc_mix` and `dc_mix_result` |
| Die check | Always | Checks: the scenario count (exactly 4 in the live config); at least one tail that is not the quiet scenario; a valid tag per roll move (with roll first: the rolled tag); exactly one quiet scenario; one outside or rival scenario that does not repeat a recent event type; in `scenarios` mode only, a shortfall scenario naming each roll firm and a success scenario for each funded move; no money, price or "success" words | `rounds.json`: `dm_die_check_first_pass` |
| Re-ask | The check fails | Asks once more, listing the violations, and keeps the set with fewer violations. The DC mix counts as a violation here but is never forced | `rounds.json`: `dm_die_check_passed`; round record `dm.log.reasks` |
| Template fill | It still fails | Code repairs the set: a missing tag becomes success in the quiet scenario and partial elsewhere; money words are removed and price words replaced; extra quiet scenarios become move scenarios; template scenarios are added ("A quiet month", "F2 falls short", "Component deliveries slip"); a tail is marked if none is left; with fewer than 4 scenarios, stock outside scenarios pad the set ("Order postponed", "New safety standard") | `rounds.json`: `dm_template_filled`; round record `dm.log.padded`; `scenarios.json`: `source: template` |
| Narrator fallback | The narrator fails twice | Templates build the whole set | Same as above |

**Effects (mapper and code)**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Size snapping | Always | Mapper sizes snap to 1, 2, 5, 10 or 20% | `scenarios.json`: `lines` |
| Rejected lines | Unknown firm or input, prices or growth, funded one-off money, a funded line that worsens the firm's own input, outside lines in the quiet scenario, outside lines in an `outside_event` scenario while the event pool is on | Line dropped, with a reason | `scenarios.json`: `rejected` |
| Aim | Always | The aim is the funded lines of the firm's most valuable clean-success scenario (duplicates merged). If the mapper found none, a keyword guess picks the input and sizes it to what the budget buys | Decision request and `decisions.json`: `dm_aim`; `aim_source` (`mapper` or `code_heuristic`) |
| Funded size | Always | Code resizes funded lines: full allotment in a success; full plus a drawn overrun in a success at a cost (lognormal for capacity-only moves, Pareto otherwise; seeded); half in a partial; 10% of the budget in a failure. The budget is paid next month in every outcome. Coverage counts at most 4× | `scenarios.json`: `overrun`; `effects_applied.csv` |
| Side and outside caps | Mapper side and external lines | Lucky side gain at most +6%, bad side effect at most -15%, collision hit at most 15% (30% under `external_rule: free`); all three caps were tripled by Tuomas on 2026-11-29; external lines for firms outside a collision are dropped; one-off money at most 12 months of revenue (`strategy.limits.wildcard_abs_max_months_revenue`, raised from 0.25 by Tuomas on 2026-11-29) | `effects_applied.csv`: `clipped`, `effect_class`; `scenarios.json`: `rejected` |
| Reclassification | An external line about the firm's own move | Treated as a side line | `scenarios.json`: `lines[].reclassified` |
| Joint clip | All multiplicative effects on one input in one month | Composed and clipped to 0.5× to 2× | Round record `dm.x_cap` |
| Ledger check | Every scenario | Funded euros equal the allotment share; nothing touches prices, growth, market size or tariffs; values are finite | `rounds.json`: `dm_ledger_ok`; the report's "Money adds up" |

**Decision model and draws**

| What | When | What the code does | Where it shows |
|---|---|---|---|
| Uniform swap | DM on and the model or fallback is `uniform` | Replaced by `prior`. With the rater on, the request has no priors, so it gives the 4 scenarios equal odds | `rounds.json`: `decision_model_id` |
| Model failure | Error, timeout, missing or unknown ids, negative values, or all zero | The fallback decides the round; probabilities that do not sum to 1 are renormalised | `rounds.json`: `decision_model_fallback_used`, `probability_warning` |
| `x_override` | DM on | Ignored with a warning | `rounds.json`: `probability_warning` |
| Hidden fields | Rater on | The DC, odds, coverage and code priors are left out of the request, but they are still computed and exported for the audit | `ratings.json`, `decisions.json` (`dm_odds_*`), `scenarios.json` |
| Random streams | Always | Separately seeded: scenario sampling and R&D noise (`seed`), DM overruns (`seed` + 7919), move rolls (`seed` + 31337), rater labels and re-checks (`seed` + 15485863), event pool (`seed` + 104729). The same seed and the same LLM replies give the same run | `config.json`: `seed`; `events.json`: every draw with its `p` |

## Who decides what

| Part | Decided by | Why |
|---|---|---|
| What firms try | Firm LLMs | Open-ended strategy |
| How the month reads | Narrator LLM | Creativity and texture |
| How hard a move is (DC), cost multiplier | Rater LLM, bounded by code | Judgement, on a checkable scale |
| Modifiers | Code, from the stocks | Like a character sheet: fixed rules with sources |
| Each move's own outcome | Code, a d20 roll against the DC | Dice you can audit |
| List prices, odds, effect sizes | Code | Reproducible and sourced |
| What follows (which of the 4 scenarios) | Decision model | Its job; it never sees the DC or the roll, so it is an independent estimate |
| Which scenario happens | Code samples from the model's probabilities | Reproducible |
| Outside events | Code, from the pool | Frequencies you can audit |
| Prices and shares | Bertrand-Nash solver | Economics |

## How you can audit it

- **Parameter registry** (`sim/data/dm_params.json`): every DM-dynamics number has a label (S sourced, S-dir direction only, U unverified lead, D design value) and a source. Each run writes `parameters_used.json`.
- **Logs**: every draw logs its probability and the random number (`events.json`). Every move logs its price, multiplier, rating, odds and outcome (`ratings.json`, `decisions.json`), and the precedent book is exported (`precedents.json`).
- **Run report**: "Can we trust this run?" checks that the money adds up, outcomes follow the odds, stories follow the rules, LLM fallbacks are counted and prices are solved.
- **Human checks**: Tuomas rates the 24 anchor moves and about 30 stories. Kappa ≥ 0.6 and ≥ 80% plausible are the pass bars (`tools/dm_label_tools.py`).

## Roadmap

- **Tier 1, built (PR #14):** parameter registry and logs; rater with multiplier and precedent book; D&D rulebook (DC ladder, d20 check, degrees of success); DC-shaped scenario mix (now the non-default `scenarios` mode) and move interactions; 5-event pool. Switched on with `sim-backend/configs/dm_dynamics.json` (`dm.odds_model: d20`, `dm.dynamics.rater`, `dm.dynamics.events`).
- **Roll first (built 2026-11-28, live):** code rolls each move's outcome, and the decision model picks the consequences. This reversed an earlier decision to leave every pick to the decision model. In progress on a separate branch: the decision model as the DC rater.
- **Dropped for the hackathon (2026-11-28, Tuomas: keep it safe and simple):** tier 2 (debt and distress, US-presence hysteresis, learning curves, lumpy capacity) and tier 3 (story assets, rival chains). They are researched and ranked in [research/Nonlinear dynamics for the DM.md](research/Nonlinear%20dynamics%20for%20the%20DM.md) for later.
- **Left out on purpose:** Red Queen erosion, business-stealing penalties and DM-written rival price moves, because the price game already produces those effects.
- **Open, not changed:** the capacity cost curve is idle at the 60% utilisation chosen for tariff pass-through. Raising utilisation (the calibration thread fitted 0.78) would make capacity bind but changes the calibration.

Sources: [research/Nonlinear dynamics for the DM.md](research/Nonlinear%20dynamics%20for%20the%20DM.md) and [research/Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md).
