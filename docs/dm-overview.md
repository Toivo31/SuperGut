# How the DM works

*Snapshot of the online Claude Doc [How the DM works](https://claude.ai/artifact/LTscmMwZNcL6ynYZfKpXv9), 2026-11-28.*

**Brief.** The DM (dungeon master) turns the firms' free-text strategic moves into realistic consequences each month. Its rule is **code decides the numbers, LLMs decide the words**. LLMs write moves, stories and difficulty judgements. Code sets prices, odds and effect sizes, rolls the dice, draws outside events, and logs every number with its source. The economics then plays out in the Bertrand-Nash price game. Status labels below: **built** (in PR #9), **building now** (tier 1, branch `dm-dynamics`), **planned** (tiers 2 and 3).

## One month, step by step

1. **Firms move** (LLM, built). Each firm writes any move plus a budget in EUR M. It sees prices, shares, last month's moves and news, but no price list. The game has no fixed end.
2. **Normalise** (code, built). This step parses the budget and caps it at available cash. Cheap or "hold" moves need no roll. It strips numbers and "easy, guaranteed" words, so the judges see a neutral paraphrase.
3. **Outside events** (code, building now; `sim/events.py`). Code draws from a written pool of 5 sourced events: the tariff regime, an uncertainty shock, an anti-dumping petition, a supply disruption and retaliation. Their odds depend on the state; for example, a hot plant is more likely to have a disruption. Events that fire are facts the stories must respect.
4. **Stories** (narrator LLM, built). It writes 3 to 6 scenarios with an outcome tag for each firm: success, success with cost, partial or failure. Code checks the coverage rules (a quiet month, a falls-short case for each move, an outside driver), asks again once, then fills from a template. With the event pool on, outside scenarios only narrate; their effects come from the pool. *Planned:* a good, a mixed and a bad story per firm instead of shared scenarios.
5. **Map to inputs** (mapper LLM, built). It turns each story into lines like "F2 appeal +5% (funded)" or "F1 capacity −2% (external)".
6. **Price** (code yardstick, built). The list price of each input change comes from the calibrated stock laws. For example, +10% appeal through R&D costs about EUR 224M and takes 12 months. **Every price and its sources: [dm-yardstick.md](dm-yardstick.md).**
7. **Rate** (rater LLM, building now; `sim/rater.py`). It doesn't see the budget or which firm wrote the move. It gives a difficulty level on a 6-step ladder and a price multiplier from a menu (0.33x to 3x), and says whether it follows or departs from similar past rulings. Code bounds the multiplier inside a band (±ln 3 for new kinds of move, narrower once 3 or more precedents exist) and caps difficulty and price together at 1.5 logits. *Without it, every move is rated "standard" at 1x.*
8. **Precedent book** (code, building now; `sim/precedents.py`). Every ruling is stored and the most similar ones are shown to the rater next time, like case law. Old rulings fade (half-life 24 months), and 10% are re-priced blind before they count. The 24 human-levelled anchor moves (`sim/data/reference_moves.csv`) are its frozen "constitution".
9. **Odds** (code, built). Coverage = budget / (list price × multiplier). Score z = ln(min(coverage, 4)) + stock bonus − difficulty + logistic noise, cut into the 4 outcome bands. Underfunding or absurd ambition gives odds near zero.
10. **Roll** (code, built, fix planned). One scenario is drawn with code-computed weights. *Known problem:* with shared scenarios the draw doesn't follow each firm's odds: good outcomes 64% vs 11% expected ([dm-results.md](dm-results.md)). *Planned fix:* draw each firm's story with its own odds. The friend's trained model can later replace the odds formula.
11. **Pay out** (code, built). Delivered value is at most what the money buys at list price × the band share (full, half or a tenth), with cost overruns from sourced distributions. Money is conserved.
12. **Market** (code, built). Effects enter the stocks and inputs with realistic lags. Multiplicative effects on one input in one month are capped together at 0.5x to 2x. The Bertrand-Nash solver sets prices and shares, so competition between firms comes from the economics, not the stories.

## Who decides what

| Part | Decided by | Why |
|---|---|---|
| What firms try | Firm LLMs | Open-ended strategy |
| How the month reads | Narrator LLM | Creativity and texture |
| How hard a move is, cost multiplier | Rater LLM, bounded by code | Judgement, on a checkable scale |
| List prices, odds, effect sizes | Code | Reproducible and sourced |
| Which outcome happens | Code (dice) | Honest odds |
| Outside events | Code, from the pool | Frequencies you can audit |
| Prices and shares | Bertrand-Nash solver | Economics |

## How you can audit it

- **Parameter registry** (`sim/data/dm_params.json`): every DM-dynamics number has a label (S sourced, S-dir direction only, U unverified lead, D design value) and a source. Each run writes `parameters_used.json`.
- **Logs**: every draw logs its probability and the random number (`events.json`). Every move logs its price, multiplier, rating, odds and outcome (`ratings.json`, `decisions.json`), and the precedent book is exported (`precedents.json`).
- **Run report**: "Can we trust this run?" checks that the money adds up, outcomes follow the odds, stories follow the rules, LLM fallbacks are counted and prices are solved.
- **Human checks**: Tuomas rates the 24 anchor moves and about 30 stories. Kappa ≥ 0.6 and ≥ 80% plausible are the pass bars (`tools/dm_label_tools.py`).

## Roadmap

- **Tier 1, building now:** parameter registry and logs; rater with multiplier and precedent book; 5-event pool. Switched on with `dm.dynamics.rater` and `dm.dynamics.events`.
- **Next fix:** per-firm story draw, so outcomes follow the odds.
- **Tier 2:** debt with financing costs and distress risk; hysteresis in US presence (sunk entry, 34% resale loss on exit); learning curves on repeated moves; lumpy capacity (a debottleneck or a new line with a long lag).
- **Tier 3:** story assets (alliances, lawsuits, recalls) that change future odds and costs; rival chains (one firm's outcome opens an opportunity or threat for another).
- **Left out on purpose:** Red Queen erosion, business-stealing penalties and DM-written rival price moves, because the price game already produces those effects.
- **Open, not changed:** the capacity cost curve is idle at the 60% utilisation chosen for tariff pass-through. Raising utilisation (the calibration thread fitted 0.78) would make capacity bind but changes the calibration.

Sources: [research/Nonlinear dynamics for the DM.md](research/Nonlinear%20dynamics%20for%20the%20DM.md) and [research/Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md).
