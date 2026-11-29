# Dungeon master spec

> **Status (2026-11-28):** Slice 1 is built (PR #9; results in [dm-results.md](dm-results.md)). The plan has since moved on: tier 1 (a rater with a bounded price multiplier and a precedent book, the d20 rulebook and an outside-event pool) is merged too (PR #14). Since 2026-11-28 the live setup also rolls each move's outcome in code before the stories are written, with 4 scenarios a month. For the DM as it works now, read [dm-overview.md](dm-overview.md). With the rater on, the DM's odds and code priors are no longer sent to the decision model. Where this spec and the overview differ, the overview is current. List-price derivations: [dm-yardstick.md](dm-yardstick.md).

Build-oriented spec for the simulation's dungeon master (DM): what it must do, what goes in, what comes out, and what success looks like. It decides behaviour, not implementation. The reasoning and sources are in [Research - Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md); prompt drafts are in [Prompt engineering for simulation LLMs.md](research/Prompt%20engineering%20for%20simulation%20LLMs.md). Version 1, 2026-11-28. Online copy: [Dungeon master spec](https://claude.ai/artifact/DGtCyyN8zwHTcBjqfksXTg).

## 1. In one paragraph

Each month, every firm writes any strategic move in free text with a budget. The DM turns the moves into 3 to 6 possible futures for next month. The LLMs imagine and classify; code holds the dice, the money and the prices. A rater judges how hard each move is. A narrator imagines what happens, freely. Code decides how likely each outcome is from the difficulty, the firm's stocks and how well the move is funded, and makes sure no effect is bigger than its money can buy. The decision model weighs the futures, one is sampled, and the market solver turns it into prices and profits.

## 2. Principles (non-negotiable)

1. **Moves are unlimited.** Firms never pick from a menu or name inputs. Any plausible business move is allowed.
2. **The narrator is free on content:** causes, mechanisms, side effects, rival reactions, outside events, surprising readings of a move.
3. **Code owns money and prices; trained models own the final odds.** No generative LLM (player, rater, narrator, mapper) sets a probability, a euro amount or a price. Code computes the prior odds, and the friend's trained decision model, a model fitted to data rather than a prompted LLM, turns them into the final probability of each scenario.
4. **Money is conserved.** On average, a firm gets what its budget buys at list price. Clever or well-placed moves can do better, by at most a capped factor. No effect appears without someone paying for it or a named outside cause.
5. **The die must be fair.** Every funded move can fail. Not every future is good news.
6. **Same input, same treatment.** The same move in the same state gets the same difficulty, whatever the firm's wording.

## 3. Roles

| Role | Who | Owns | Never does |
|---|---|---|---|
| Player | Firm LLM | One move per month: free text, budget in EUR M, one-line rationale | Name inputs, claim effects, set prices |
| Rater | LLM call on a stronger model | Difficulty level, which stocks matter, whether the move is in the firm's domain | See budgets, stocks or the firm's rationale; write euros |
| Narrator | LLM call (mistral-nemo) | 3-6 scenarios: what happens, to whom, why, with an outcome tag per move | See odds or difficulty; write money amounts; talk about prices |
| Effect mapper | LLM call (mistral-nemo) | Translating each narrative into input changes, marked funded or external | Set the size of funded effects outside success scenarios |
| Rulebook | Code | List prices, coverage, odds, effect sizes, priors, all checks | Write stories |
| Experienced DM | Friend's trained decision model | Final probability of each scenario | — |
| Physics | Code (Nash solver, stocks) | Prices, profits, stock updates: the reward and punishment | — |

## 4. What goes in

Each round the DM receives:

- **State**, read-only: each firm's stocks (capacity, knowledge, customer base), cash and headroom, open multi-month projects, last month's prices and shares, the growth already applied.
- **Moves**: per firm, the move text, the budget in EUR M and the rationale.
- **Reference moves**: a library of 20-30 example moves, each rated by the team on the difficulty ladder.
- **Rulebook**: list prices per input (section 7) and the default set parameters (section 10).

## 5. What happens in between

**Step 1. Normalise (code).**
- Parse the budget into EUR M; "50k" becomes 0.05.
- Mark trivial moves as **no roll**: holding course, or a budget under EUR 0.5M. A no-roll move always succeeds.
- Strip numbers, adjectives and claims of ease from the move text before any rating.

**Step 2. Rate (rater).**
- Rewrite each move as a neutral paraphrase: action, target, place, horizon.
- Compare the paraphrase with the 3-4 nearest reference moves: harder, same or easier.
- The comparisons give a baseline level. The rater may shift it by at most one level, with a stated reason that is logged.
- Mark which stocks help or hurt the move, and whether it is in the firm's domain.
- Run the comparison twice with the reference order reversed, and take the median.

**Step 3. Narrate (narrator).**
- Write 3-6 scenarios. Each one has a cause first, then an outcome tag for every move, then any mechanism, side effects and rival or outside driver, then a short narrative, and a neutral title last.
- Outcome tags: `success`, `success_with_cost`, `partial`, `failure`. No-roll moves are always `success`.
- No money amounts; the narrator may say "over budget" or "scaled back".

**Step 4. Die check (code).** The set must contain:
- for every move that needs a roll, at least one `partial` or `failure` scenario with a cause tied to that firm;
- for every funded move, at least one success-type scenario;
- at least one scenario driven by something no firm chose (a rival reaction or an outside event), not of the same kind as in the last two rounds;
- one quiet scenario with no new event and no effects.

The check also rejects titles with success words, price talk and money amounts. On failure there is one re-ask naming the gap; if that fails too, a code template fills the missing scenario.

**Step 5. Map effects (mapper).** Each narrative becomes lines of {firm, input, direction, size, funded or external, quote of the cause}.
- **Funded** means an improvement to the acting firm's own inputs that its move pays for. This is the default.
- **External** means caused by a named outsider, such as a supplier fire, a regulation or a rival's counter-offer. External lines follow the existing wildcard rules.
- Sizes for funded lines in success scenarios come from a fixed scale (+1, 2, 5, 10, 20%) and define the move's **aim**.

**Step 6. Price and weigh (code).**
- **Coverage** = budget ÷ list cost of the aim.
- **Odds** of the four outcomes come from one score: coverage + stock modifiers − difficulty + random noise, cut into four bands. Below 1.0 coverage, failure grows more likely. Above 1.0, extra cost and failure grow less likely, with diminishing returns. Money never buys certainty.
- **Funded effects are resized** to what the money buys:
  - full allotment in a success, and also in a success with cost, which additionally pays an overrun drawn from typical project overrun data;
  - half in a partial;
  - a small fail-forward share in a failure; the money is spent either way.
- **Each scenario's prior** comes from its tags and the code odds.
- **Ledger checks** run (section 8, test 2).

**Step 7. Decide and apply.** The decision model returns probabilities. One scenario is sampled, then code books cash, opens project clocks for multi-month moves and schedules effects. The Nash solver delivers the outcome next month.

## 6. Fixed scales

**Difficulty ladder.** It mirrors the D&D Difficulty Class ladder. Each step lowers the odds by roughly the same amount.

| Level | D&D DC | At list price, average firm, in its domain: chance it delivers | Example reference moves |
|---|---|---|---|
| No roll | 5 | always | hold course; small re-quote |
| Routine | 10 | ~80% | add a service team in an existing region |
| Standard | 15 | ~60% | upgrade the current product line; debottleneck one plant |
| Hard | 20 | ~35% | open a sales office in a new country; win a new OEM account |
| Very hard | 25 | ~17% | develop and certify a new product line in 9 months |
| Near impossible | 30 | ~7% | double market share in one year |

**Ability modifiers** (code-sized; the rater only says which apply):
- Knowledge stock above rivals helps R&D and product moves.
- Customer base helps cross-sell and service moves, and hurts moves that try to take rivals' customers.
- In-domain moves get a proficiency bonus.
- Growing faster than about 15-25% a year counts against.
- Spending beyond cash headroom counts against, and costs a financing premium of 5% rising to 10-15%.
- Advantage (code draws twice, keeps the better) comes only from a closed list of conditions: a rival short of capacity, the same move done in the last 12 months, a partner sharing cost. Disadvantage is the mirror.

**Outcome bands** at standard difficulty for an average firm:

| Coverage | Success | Success with extra cost | Partial | Failure |
|---|---|---|---|---|
| 0.25 | 12% | 15% | 23% | 50% |
| 0.5 | 22% | 21% | 24% | 33% |
| 1.0 | 35% | 24% | 20% | 20% |
| 2.0 | 52% | 23% | 14% | 11% |

## 7. List prices (rulebook)

These are the average realised cost of changing each input, derived from the engine's own stock laws so the rulebook and the engine cannot disagree.

| Input | List price | Arrives |
|---|---|---|
| Capacity | EUR ~2.0M per +1% | 1 month in the current engine |
| Appeal, with the same cut in marginal cost, via R&D | EUR ~13M per +1% | after 12 months, then decays 15%/yr |
| Marginal cost via restructuring | EUR 3.5-4.7M per −1% | 12-24 months |
| Fixed cost | EUR 2.1-2.8M per −1% | 12-24 months |
| Market access | rises steeply near full access; EUR ~6M a year opens one new region (Vireon data) | 3-12 months |
| Customer base | EUR ~3.2M per +1% | 1-3 months |
| Prices, market size, growth, tariffs | not purchasable from a firm budget | — |

A move that combines several aims is split into lines, each priced on its own. Doing something faster than normal costs a speed premium.

## 8. What comes out

**To the decision model** (additive fields; schema version 0.2, to agree with the model owner):
- **Per move:** paraphrase, difficulty level, modifiers, coverage, aim, list budget, allotment, band odds.
- **Per scenario:** code prior, outcome tag per firm, funded and external effect lines, the existing impact preview.
- **Per firm:** headroom, debt, open projects.

**To the engine after sampling:** the chosen scenario's effects, already resized; cash bookings, including any overrun; new project clocks.

**To the logs:** every LLM call, every check result, each re-ask, each rating shift with its reason, and the gap between the claimed and the granted effect.

## 9. What success looks like

The DM is done when these hold on the fixed test set: 20-30 frozen situations, each run 5 times.

| # | Criterion | Pass threshold |
|---|---|---|
| 1 | Engine round trip: list price into the engine gives the priced effect back | exact, every input |
| 2 | Ledger: funded effects equal allotments; quiet scenario empty; nothing touches prices, growth or market size; units valid | 100% |
| 3 | Die check passes, after at most one re-ask | ≥ 95% of rounds; template fallback under 5% |
| 4 | Difficulty stable across reruns | level changes in ≤ 6% of reruns |
| 5 | Persuasion-proof: same move written four ways (neutral, persuasive, authority, pseudo-logic) | same level in ≥ 90% |
| 6 | Symmetry: swapping firm names swaps outcomes; a bigger budget never lowers the odds | 100% |
| 7 | Agreement with the team's difficulty ratings on held-out reference moves | weighted kappa ≥ 0.6, and no worse than agreement between team members |
| 8 | Odds match base rates over many moves (e.g. standard-level, fully funded launches deliver ~60%) | within ±10 points per level |
| 9 | Sampled outcomes match the code odds over 50+ live rounds; tags not clustered on success | within ±10 points per band |
| 10 | Stories judged plausible by a judge validated against Tuomas's labels | ≥ 80% pass |
| 11 | Demo check: replaying the live-run moves ("EUR 20M R&D", "+10% capacity for EUR 50k") | no free effects; R&D gives ~+1.5% appeal on average after 12 months; EUR 50k buys ~0.03% capacity |
| 12 | Cost | ≤ USD 0.01 per round |

Tests 1-3 and 6 are proofs. Tests 4, 5 and 7-9 are strong evidence. Test 10 is a spot check of taste. Realism beyond that cannot be proven with our data, and the demo should say so.

## 10. Defaults the builder can use as they are

All of these are set parameters, to be tuned by tests 7-9.

| Parameter | Default |
|---|---|
| Scenarios per round | 3-6 |
| Band cuts on the score | −1 / 0 / +1 |
| One ladder step | 1 logit unit |
| Coverage counted up to | 4× list |
| Proficiency bonus | +0.4 |
| Stock modifier weights | 0.3-0.7, total clipped to ±1 |
| Partial delivers | 50% of the allotment |
| Fail-forward share | 10% |
| Best-case factor over list (clever moves) | 1.34 routine, 1.67 standard, 2.32 hard, 3.0 very hard and near impossible |
| Cash buffer before financing premium | 1 month of operating cost |
| Financing premium | 5%, rising to 10-15% |
| Overrun draws | lognormal, σ 0.2, for plant moves; heavy-tailed for R&D and novel moves |
| No-roll threshold | EUR 0.5M |

## 11. Build in this order

1. **Slice 1:** list prices plus the engine round trip; budget parsing; outcome tags, die check and ledger; code odds and priors with the defaults; test harness for criteria 1-3, 6 and 11; old flow kept behind a config switch.
2. **Slice 2:** separate rater with the reference library; criteria 4, 5 and 7; fitting the defaults to criteria 8 and 9.
3. **Later:** multi-month project clocks, debt and financing, contests when two firms chase the same target, advantage and devil's bargains, plausibility judge (criterion 10).

## 12. Open decisions for Tuomas

- **Decision model interface:** the new request fields need the friend's agreement. They are additive, so building can start.
- **Rater model and budget:** pick the model by criteria 4-7, not by leaderboard rank.
- **Calibration choices:**
  - capacity arrives after 1 month in the engine, against about 24 months in the literature;
  - utilisation is 60%, so capacity rarely binds;
  - the knowledge elasticity of 0.08 applies to both cost and appeal.
- **Fallback:** if criterion 9 fails (narrator too optimistic even with the die check), code assigns outcome tags and the narrator explains them. This narrows the narrator's freedom, so it stays a fallback.
