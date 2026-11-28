# How the DM works

*Snapshot of the online Claude Doc [How the DM works](https://claude.ai/artifact/LTscmMwZNcL6ynYZfKpXv9), 2026-11-28.*

**Brief.** The DM (dungeon master) is the referee; the decision model is the dice. Each month the DM turns the firms' free-text moves into a realistic set of possible futures: it rates each move's difficulty (a D&D difficulty class), writes scenarios whose mix of outcomes follows that difficulty, lets moves interact, and prices what each outcome costs and pays. **The decision model alone estimates how likely each scenario is**, and code samples one from its probabilities. The DM's difficulty and odds stay inside the DM: they shape the scenarios and the stakes and are kept for the audit, but are never sent to the decision model. LLMs write moves, stories and difficulty judgements; code holds prices, effect sizes, outside events and every number's source. The economics then plays out in the Bertrand-Nash price game. Status: everything marked built or tier 1 below is on main (Slice 1 in PR #9, tier 1 in PR #14), switched on with `sim-backend/configs/dm_dynamics.json`. Tiers 2 and 3 are dropped for the hackathon.

## One month, step by step

1. **Firms move** (LLM, built). Each firm writes any move plus a budget in EUR M. It sees prices, shares, last month's moves and news, but no price list. The game has no fixed end.
2. **Normalise** (code, built). This step parses the budget and caps it at available cash. Cheap or "hold" moves need no roll. It strips numbers and "easy, guaranteed" words, so the judges see a neutral paraphrase.
3. **Outside events** (code, tier 1, built; `sim/events.py`). Code draws from a written pool of 5 sourced events: the tariff regime, an uncertainty shock, an anti-dumping petition, a supply disruption and retaliation. Their odds depend on the state; for example, a hot plant is more likely to have a disruption. Events that fire are facts the stories must respect.
4. **Stories** (narrator LLM, built; DC plan tier 1, built). It writes 3 to 6 scenarios about the whole month ("given all the decisions, what happens next"), with an outcome tag for each firm: success, success with cost, partial or failure. With the rater on, it writes exactly 6, and **the DC sets how many of them show each move working**: the d20 chance times 6 (routine 5 of 6, standard 4, hard 2, very hard or near impossible 1). A hard project still gets its success scenario. When several firms chase the same thing (everyone expanding in the US), at least one scenario must show the moves colliding. Code checks the coverage rules (a quiet month, a falls-short case for each move, an outside driver), asks again once, then fills from a template. With the event pool on, outside scenarios only narrate; their effects come from the pool. *Planned:* a good, a mixed and a bad story per firm instead of shared scenarios.
5. **Map to inputs** (mapper LLM, built). It turns each story into lines like "F2 appeal +5% (funded)" or "F1 capacity −2% (external)".
6. **Price** (code yardstick, built). The list price of each input change comes from the calibrated stock laws. For example, +10% appeal through R&D costs about EUR 224M and takes 12 months. **Every price and its sources: [dm-yardstick.md](dm-yardstick.md).**
7. **Rate** (rater LLM, tier 1, built; `sim/rater.py`). It runs before the stories. It doesn't see the budget or which firm wrote the move, but it is told how many other firms try something similar this month. It gives a difficulty class on the D&D ladder (routine DC 10, standard 15, hard 20, very hard 25, near impossible 30) and a price multiplier from a menu (0.33x to 3x), and says whether it follows or departs from similar past rulings. Code bounds the multiplier inside a band (±ln 3 for new kinds of move, narrower once 3 or more precedents exist) and caps difficulty and price together at 1.5 logits. *Without it, every move is rated "standard" at 1x.*
8. **Precedent book** (code, tier 1, built; `sim/precedents.py`). Every ruling is stored and the most similar ones are shown to the rater next time, like case law. Old rulings fade (half-life 24 months), and 10% are re-priced blind before they count. The 24 human-levelled anchor moves (`sim/data/reference_moves.csv`) are its frozen "constitution".
9. **Rulebook odds** (code, built; D&D form tier 1, built, `sim/rulebook.py`). The D&D check: d20 + modifier against the DC. The modifier is +4 for a competent professional (ability +2, proficiency +2), plus 5 points per logit of the economic score (ln coverage + stock bonus). Meet the DC = success; miss by 1-2 = success at a cost; miss by 3-4 = partial; miss by 5+ = failure. These odds are the DM's own view: they shape the scenario mix and size the stakes (the uplift), and they are logged for the audit. They are not sent to the decision model.
10. **Pick** (decision model). The decision model receives the scenarios with their stakes (aims, allotments, impact previews) and returns a probability for each; code samples one. Decided 2026-11-28: with the rater on, the request carries no difficulty, odds or code priors. When the model is off, the stand-in picks uniformly, and because the DC shaped how many scenarios show each outcome, a uniform pick roughly follows the difficulty. (The earlier 64% vs 11% gap came from the old stand-in prior over shared scenarios; see [dm-results.md](dm-results.md).)
11. **Pay out** (code, built). Delivered value is at most what the money buys at list price × the band share (full, half or a tenth), with cost overruns from sourced distributions. Money is conserved.
12. **Market** (code, built). Effects enter the stocks and inputs with realistic lags. Multiplicative effects on one input in one month are capped together at 0.5x to 2x. The Bertrand-Nash solver sets prices and shares, so competition between firms comes from the economics, not the stories.

## Who decides what

| Part | Decided by | Why |
|---|---|---|
| What firms try | Firm LLMs | Open-ended strategy |
| How the month reads | Narrator LLM | Creativity and texture |
| How hard a move is (DC), cost multiplier | Rater LLM, bounded by code | Judgement, on a checkable scale |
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
