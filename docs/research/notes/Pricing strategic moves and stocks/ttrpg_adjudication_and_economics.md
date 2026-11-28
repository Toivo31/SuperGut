# TTRPG adjudication of free-form actions, mapped to economics (for the LLM market sim)

Verification legend: items with a [Source](URL) were checked against that page during this research (Nov 2026). Items marked **[UNVERIFIED, from memory]** were not confirmed online in this pass and need checking before they are quoted in a paper. Probabilities marked **[computed]** come from exact enumeration in Python in this session; anyone can reproduce them.

## 1. D&D 5e core resolution: DC table, ability checks, modifiers, advantage, crits, passive, Help, group checks, contests, improvisation, success at a cost, 4e skill challenges

### Takeaway
D&D 5e gives a ready-made, citable rule set for exactly our "DM rates difficulty, firm stocks are modifiers" design. The DC ladder runs 5/10/15/20/25/30 and the DM has the final say ("rulings over rules"). The roll is d20 + ability modifier + proficiency. Advantage is worth roughly +3 to +5, depending on the DC. The 2014 DMG adds optional "success at a cost" and "degrees of failure" bands, which match our four outcome bands. 4e skill challenges (N successes before 3 failures) are a direct template for multi-month projects.

### Cited Findings
**DC table and the D20 Test (2024 Free Rules / SRD 5.2 wording)**
- Typical DCs: Very easy 5, Easy 10, Medium 15, Hard 20, Very hard 25, Nearly impossible 30. Quote: "The rules provide DCs for certain checks, but the DM ultimately sets them." — [D&D Free Rules 2024, Playing the Game](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game). The same table appears in a 5e cheat sheet — [gist](https://gist.github.com/jbenner-radham/7825a386bf8a3d863a8c0e88d1aad89c).
- The D20 Test procedure: "Roll 1d20. You always want to roll high." … "If the total of the d20 and its modifiers equals or exceeds the target number, the D20 Test succeeds." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game)
- When to roll: "The DM and the rules often call for an ability check when a creature attempts something other than an attack that has a chance of meaningful failure." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game). This is the "only roll when the outcome is uncertain and failure matters" principle.
- DM authority and improvisation: "The Dungeon Master determines target numbers and tells players whether their rolls are successful"; "the Dungeon Master tells you whether that action is possible and what kind of D20 Test you need to make, if any"; "you can improvise other actions"; "The DM has the ultimate say on whether a skill is relevant in a situation." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game)
- "An ability check represents a creature using talent and training to try to overcome a challenge" — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game). Glossary: "A Difficulty Class (DC) is the target number for an ability check or a saving throw." — [Rules Glossary](https://www.dndbeyond.com/sources/dnd/free-rules/rules-glossary)

**Proficiency**
- "Add your Proficiency Bonus to an ability check when the DM determines that a skill or tool proficiency is relevant to the check." The bonus "can't be added to a die roll or another number more than once." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game)
- Proficiency bonus scale by character level: +2 (levels 1–4), +3 (5–8), +4 (9–12), +5 (13–16), +6 (17–20). Ability modifier = floor((score − 10)/2), so scores 3–18 give −4 to +4, and the cap of 20 gives +5. **[UNVERIFIED, from memory; standard in SRD 5.1 and 5.2. Not on the pages fetched.]** Ability scores "rang[e] from 3 to 18 for most adventurers" — [gist](https://gist.github.com/jbenner-radham/7825a386bf8a3d863a8c0e88d1aad89c).
- In 2014, Expertise doubles the proficiency bonus. **[UNVERIFIED, from memory]**

**Advantage and disadvantage**
- "Use the higher of the two rolls if you have Advantage, and use the lower roll if you have Disadvantage." Also: "If circumstances cause a roll to have both Advantage and Disadvantage, the roll has neither of them, and you roll one d20." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game). Glossary: "roll two d20s, and use the higher roll." — [Rules Glossary](https://www.dndbeyond.com/sources/dnd/free-rules/rules-glossary)
- Heroic Inspiration: "you can expend it to reroll any die immediately after rolling it, and you must use the new roll." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game)
- In 2014, passive checks give ±5 for advantage or disadvantage: passive = 10 + all modifiers that normally apply. **[UNVERIFIED, from memory; PHB 2014 ch. 7 / SRD 5.1 "Passive Checks"]**. In 2024, Passive Perception "is a score that reflects a creature's general awareness of its surroundings." — [Rules Glossary](https://www.dndbeyond.com/sources/dnd/free-rules/rules-glossary)

**Natural 20 and natural 1**
- On attacks, a natural 20 "hits regardless of any modifiers or the target's AC" and a natural 1 "misses regardless" — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game). The fetched page gives no such rule for ability checks.
- DMG 2014 optional rule (p. 242, "Resolution and Consequences"): "Rolling a 20 or a 1 on an ability check or a saving throw doesn't normally have any special effect," but "you can choose to take such an exceptional roll into account when adjudicating the outcome." — [Bell of Lost Souls summary of DMG p. 242](https://www.belloflostsouls.net/?p=332008)

**Help, group checks, contests**
- Help action: "Help another creature's ability check or attack roll" — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game). Glossary, "Assist an Ability Check": "Choose one of your skill or tool proficiencies and one ally…" (in 2024 the ally then gets Advantage) — [Rules Glossary](https://www.dndbeyond.com/sources/dnd/free-rules/rules-glossary)
- Group checks (2014 PHB / SRD 5.1): everyone rolls, and the group succeeds if at least half succeed. **[UNVERIFIED, from memory]**. "Group check" has no entry in the 2024 glossary — [Rules Glossary](https://www.dndbeyond.com/sources/dnd/free-rules/rules-glossary)
- Contests (2014): both sides make checks, the higher total wins, and a tie leaves the situation unchanged. **[UNVERIFIED, from memory, PHB 2014 ch. 7 "Contests"]**. The 2024 glossary has no "Contest" entry. 2024 mostly replaces contests with a check against a DC derived from the opponent (e.g., Grapple escape DC = 8 + Str mod + PB). **[UNVERIFIED, from memory]**
- Social improvisation in 2024: "the DM will typically ask you to take the Influence action"; Influence means making "a Charisma… or Wisdom (Animal Handling) check to alter a creature's attitude." — [Free Rules 2024](https://www.dndbeyond.com/sources/dnd/free-rules/playing-the-game)

**Success at a cost and degrees of failure (DMG 2014, p. 242)**
- "Sometimes a failed ability check has different consequences depending on the degree of failure"; example: a trapped chest springs only if the disarm check fails by 5 or more. — [Bell of Lost Souls, citing DMG p. 242](https://www.belloflostsouls.net/?p=332008)
- "Success at a Cost": when a check fails by only 1 or 2, the DM can allow success with a complication or hindrance. **[UNVERIFIED wording; the 1–2 point band is from memory. A forum thread confirms the "target, target−2, target−5" band structure players track]** — [EN World thread on DMG 242](https://www.enworld.org/goto/post?id=7116888)
- The "fail forward" alternative also appears in the 2014 Basic Rules **[UNVERIFIED]**, discussed in [EN World thread](https://www.enworld.org/goto/post?id=8274736).
- "Rulings over rules": 5e designer framing (Mike Mearls / Jeremy Crawford), cf. the DMG introduction "The rules don't account for every situation…" **[UNVERIFIED, from memory; no primary quote fetched]**

**D&D 4e skill challenges**
- Complexity table (successes needed before N failures):

| Complexity | DMG 2008 | DMG errata 2008 / DMG2 2009 | Rules Compendium 2010 |
|---|---|---|---|
| 1 | 4 / 2 | 4 / 3 | 4 / 3 |
| 2 | 6 / 3 | 6 / 3 | 6 / 3 |
| 3 | 8 / 4 | 8 / 3 | 8 / 3 |
| 4 | 10 / 5 | 10 / 3 | 10 / 3 |
| 5 | 12 / 6 | 12 / 3 | 12 / 3 |

  Source: [Adept Play, "Skill Challenges in D&D 4e: Changes over time"](https://adeptplay.com/wp-content/uploads/2023/08/Skill_Challenges_in_Dungeons__Dragons_4th_Edition__Changes_Over_Time_1.pdf)
- Revision history from the same source: the original failure counts scaled with complexity, and the errata fixed them at 3. Rules Compendium 2010: most checks at Moderate DC; Hard DC when the same character reuses a skill after a success; Easy DCs for group checks; "Advantages" (0, 0, 2, 4, 6) added; XP earned whether the challenge succeeds or fails. Gamma World 2011 "framed [failure] as success with a cost". — [Adept Play PDF](https://adeptplay.com/wp-content/uploads/2023/08/Skill_Challenges_in_Dungeons__Dragons_4th_Edition__Changes_Over_Time_1.pdf)
- Players showed the original 4e math was broken: with fixed failures, harder challenges became near-impossible — [EN World "Showing the math"](https://www.enworld.org/threads/showing-the-math-proving-that-4e%E2%80%99s-skill-challenge-system-is-broken-math-heavy.229919/page-4)

### Inferences
- The DC ladder steps by 5 points, which is 25 percentage points on a d20. Our "fixed difficulty scale" can copy it as six named bands. The DM LLM rates the move into a band; it never states a probability.
- The 2014 margin bands (pass; fail by 1–2 = success at a cost; fail by 3–4 = failure; fail by 5+ = failure with an added consequence) give us four outcome bands defined by margin. They map almost exactly onto our success / success with extra cost / partial / failure.
- Advantage/disadvantage is a clean way to encode "the firm has an informational or strategic edge" without a numerical modifier, for example a rival is capacity-constrained. Stacking is deliberately capped (no double advantage), which limits LLM modifier inflation.
- Proficiency is binary: it is added once or not at all. It is a natural analogue for "the firm has a relevant capability (related technology or prior entry experience) or does not", separate from the continuous stock level (the ability modifier).

### Gaps
- Exact SRD 5.1 (2014) text for Contests, Group Checks, Passive Checks and Working Together, and the verbatim DMG p. 242 "Success at a Cost" sentence, were not fetched. Check them against the SRD 5.1 PDF (CC-BY-4.0) and SRD 5.2 (CC-BY-4.0, released April 2025) **[license facts UNVERIFIED in this pass]**.
- The 2024 DMG's equivalent guidance (if any) on degrees of success was not confirmed.

## 2. Other systems: degrees of success, position/effect, clocks, fail forward (PbtA, Blades, Fate, GURPS, CoC, matrix games)

### Takeaway
The "story-game" systems (PbtA, Blades, Fate) make "success with a cost" the modal outcome and keep the consequence's severity separate from the probability of success. Blades in the Dark's position (risk of consequences) × effect (size of the gain) grid, plus progress clocks, is the closest existing analogue to our scenario set: difficulty, magnitude and multi-period progress are rated separately.

### Cited Findings
**Powered by the Apocalypse / Dungeon World (CC-BY)**
- Moves have outcome bands "On a 10+" and "On a 7–9". Defy Danger: "On a 7–9, you stumble, hesitate, or flinch: the GM will offer you a worse outcome, hard bargain, or ugly choice." Aid or Interfere: "On a 10+ they take +1 or -2… On a 7–9 you also expose yourself to danger, retribution, or cost." License: "CC-BY". — [Dungeon World SRD, Moves](https://acodispo.github.io/Dungeon-World-HTML-SRD/moves)
- General rule: roll 2d6 + stat (−1 to +3); 10+ full success, 7–9 success with a cost or choice, 6− miss, and the GM makes a move "as hard as they like". **[UNVERIFIED wording, from memory; Apocalypse World, Baker 2010]**. Reference: [Apocalypse World 3rd Ed preview moves sheet](https://lumpley.games/wp-content/uploads/2025/11/Apocalypse-World-3rd-Ed-Preview-Moves-Ref.pdf) (not fetched).

**Blades in the Dark (SRD, CC-BY 3.0 per publisher; license line not captured)**
- Action roll: roll dice equal to the action rating plus bonus dice and read the highest. "6: full success. 4/5: partial success with consequences. 1-3: bad outcome." Two or more 6s make a critical. With zero dice, roll two and take the lowest; "You can't roll a critical when you have zero dice." — [Blades SRD (markdown)](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md)
- Position (controlled / risky / desperate) reflects danger, and risky is the default. Effect (limited / standard / great) reflects how much the action accomplishes; factors can reduce it to zero or raise it to extreme. The factors are **potency, scale, quality/Tier**. A player may trade position for effect or the reverse. — [Blades SRD](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md). "The GM sets position and Effect… at the same time, after the player says what they're doing"; "Risky / Standard is the default"; "nine combinations". Example: a larger opposing force lowers position, and its scale reduces effect ("Desperate / Limited"). — [Roll20 BitD compendium](https://roll20.net/compendium/BITD/Rules:Setting%20Position%20and%20Effect)
- Bonus dice: Assistance (the teammate takes 1 stress, +1d); Push yourself (2 stress for +1d or +1 effect); **Devil's Bargain** (accept a cost for +1d; "the cost applies regardless of outcome"). At most two bonus dice. — [Blades SRD](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md)
- **Resistance**: reduce or avoid a consequence at a stress cost of 6 minus the highest die; each consequence can be resisted only once. — [Blades SRD](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md)
- **Progress clocks**: 4 segments for a complex obstacle, 6 for more complicated, 8 for daunting. "Clocks track obstacles, not methods." A basic long-term project is 8 segments. — [Blades SRD](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md)
- Ticks by effect: limited 1, standard 2, great 3 segments. **[UNVERIFIED, from memory; the Roll20 page did not show it]**
- **Fortune roll**: used "when the outcome is uncertain" and no action roll applies, or for events the PCs aren't driving. Use any relevant trait rating, or 1d for pure chance; for opposed parties, roll for each side and compare. — [Blades SRD](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md). This suits rival reactions in our sim.

**Fate Core (CC-BY 3.0)**
- "If you roll lower than your opposition, you fail"; "the same… you tie"; "higher… by 1 or 2 shifts, you succeed"; "by 3 or more shifts, you succeed with style." On a failure the GM may offer success at a cost. "A serious cost should make the current situation worse somehow"; "A minor cost should add a story detail that's problematic". The ladder includes Mediocre (+0), Average (+1), Fair (+2) and Great (+4). License: "Creative Commons Attribution 3.0 Unported". — [Fate SRD, Four Outcomes](https://fate-srd.com/fate-core/four-outcomes)
- Fate dice are 4dF (each −1/0/+1), giving a bell curve on −4..+4. The full ladder runs Terrible −2 … Legendary +8. **[UNVERIFIED, from memory]**

**GURPS and Call of Cthulhu**
- GURPS: roll 3d6 ≤ effective skill; margin of success = skill − roll; 3–4 always succeed and 17–18 always fail; criticals depend on skill level. **[UNVERIFIED, from memory, GURPS 4e Basic Set]**
- Call of Cthulhu 7e: d100 ≤ skill is a Regular success, ≤ skill/2 a Hard success, ≤ skill/5 an Extreme success, and 01 a critical. "Pushing" a roll allows a retry with a guaranteed worse consequence on failure. **[UNVERIFIED, from memory; Chaosium Quick-Start]**

**Fail forward**
- The design principle: a failed roll still moves the story forward, but with complications, rather than producing "nothing happens". It shows up in PbtA "GM moves", Fate's success at a cost, Gamma World's "failure… as success with a cost" — [Adept Play](https://adeptplay.com/wp-content/uploads/2023/08/Skill_Challenges_in_Dungeons__Dragons_4th_Edition__Changes_Over_Time_1.pdf) — and the D&D DMG p. 242 options — [BoLS](https://www.belloflostsouls.net/?p=332008).

**Matrix games (wargaming analogue of free-form adjudication)**
- Matrix games "emerged in the late 1980s, the brainchild of Chris Engle". Players "propose actions, explain their expected effects, and defend their reasoning"; others "challenge, refine, support, or complicate those arguments"; adjudication ranges from an expert judge to a vote; "most methods employ dice." — [ShadowBox Training](https://www.shadowboxtraining.com/?p=3861)
- The standard argument format is action, result and reasons. Typical dice are 2d6, succeeding on 7+, with ±1 per strong reason or counter-argument. Engle's original matrix game dates to about 1988. Curry & Price, *Matrix Games for Modern Wargaming* (2014), covers modern practice, and UK Dstl publishes a matrix-game handbook. **[UNVERIFIED, from memory]**
- Perla, *The Art of Wargaming* (1990), and related NPS/CNA material — [Perla slides, NPS](https://drift.nps.edu/wargaming/wp-content/uploads/2019/11/perlaPowerpointOnWargaming.pdf); [CNA "Conversations with Wargamers"](https://cna.org:443/reports/2009/Conversations-with-Wargamers.pdf); [CNA "Wargame Pathologies"](https://drift.nps.edu/wargaming/wp-content/uploads/2019/11/Wargame-Pathologies-D0010866.A1.pdf) (none fetched). Curry (2020), "Professional wargaming: a flawed but useful tool" — [Bath Spa repository](https://researchspace.bathspa.ac.uk/13197/1/13197.pdf) (not fetched). See also the sibling notes file `wargames_and_simulations.md`.

### Inferences
- Blades separates **probability** (position plus dice pool) from **magnitude** (effect level). This argues for keeping our difficulty rating (which drives success odds) separate from the effect mapper's magnitude (the size of the change to marginal cost or appeal). The trade "position for effect" equals "a riskier, bigger move", a mean-variance choice.
- A Devil's Bargain (a guaranteed cost for better odds) is an ex-ante side effect the firm accepts, for example "pay a rush premium for +1 effective die". This helps when the DM proposes optional side deals.
- "Clocks track obstacles, not methods" is good guidance for multi-month projects: define the project (a new plant, market entry) as a clock and let different monthly moves tick it.

### Gaps
- No verified primary text was obtained for GURPS, CoC 7e, or the PbtA generic 2d6 rule wording. All are widely published, but here they rest on memory.
- No peer-reviewed paper was found in this pass that links TTRPG resolution mechanics to economic decision models. Matrix-game and wargaming literature is the closest bridge.

## 3. Probability math: d20 vs DC, +2 shift, advantage, 2d6 / Blades / skill-challenge curves; which distribution suits our bands

### Takeaway
A flat d20 makes every +1 worth exactly 5 percentage points, which is linear and easy for an LLM to reason about but has fat extremes. 2d6 and dice pools give bell or skewed curves where modifiers matter most near the middle. That is closer to a logistic success function. For our four bands, a 2d6-style or logistic mapping of (stock modifier + coverage − difficulty) is the better fit; the d20 table is best kept as the human-facing scale.

### Cited Findings (all **[computed]** by exact enumeration in this session)
- d20: P(success) = (21 − N)/20, where N = DC − modifier, clipped to [0.05, 1] when natural-20 auto-success applies (not RAW for checks). A +2 modifier always adds exactly +10 pp, e.g. DC 15 with +0 goes 30% → 40%.
- Advantage gives 1 − (1−p)², disadvantage p². The gain over a flat roll:

| target N | flat p | advantage | disadvantage | gain from advantage |
|---|---|---|---|---|
| 5 | 0.80 | 0.96 | 0.64 | +16 pp |
| 8 | 0.65 | 0.8775 | 0.4225 | +22.75 pp |
| 10 | 0.55 | 0.7975 | 0.3025 | +24.75 pp |
| 12 | 0.45 | 0.6975 | 0.2025 | +24.75 pp |
| 15 | 0.30 | 0.51 | 0.09 | +21 pp |
| 18 | 0.15 | 0.2775 | 0.0225 | +12.75 pp |
| 20 | 0.05 | 0.0975 | 0.0025 | +4.75 pp |

  So "advantage ≈ +5" is only true near the middle (around +4 to +5 when N is 9–12, about 1 point at the extremes). The 2014 passive-check rule uses a flat ±5.
- PbtA 2d6 + mod (bands 10+ / 7–9 / 6−):

| mod | 10+ | 7–9 | miss |
|---|---|---|---|
| −1 | 8.3% | 33.3% | 58.3% |
| 0 | 16.7% | 41.7% | 41.7% |
| +1 | 27.8% | 44.4% | 27.8% |
| +2 | 41.7% | 41.7% | 16.7% |
| +3 | 58.3% | 33.3% | 8.3% |

  The middle band ("success with a cost") stays at 33–44% whatever the modifier, so mixed outcomes stay common.
- Blades (highest die of a pool):

| dice | 6 (crit) | 4–5 | 1–3 |
|---|---|---|---|
| 0d (lowest of 2) | 2.8% (no crit) | 22.2% | 75.0% |
| 1d | 16.7% | 33.3% | 50.0% |
| 2d | 30.6% (2.8%) | 44.4% | 25.0% |
| 3d | 42.1% (7.4%) | 45.4% | 12.5% |
| 4d | 51.8% (13.2%) | 42.0% | 6.2% |

- 4e skill challenge, k successes before 3 failures, per-check success p (negative binomial, P = Σ_{j<3} C(k−1+j, j) p^k (1−p)^j):

| p | 4 succ | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|
| 0.5 | 34.4% | 14.5% | 5.5% | 1.9% | 0.6% |
| 0.6 | 54.4% | 31.5% | 16.7% | 8.3% | 4.0% |
| 0.7 | 74.4% | 55.2% | 38.3% | 25.3% | 16.1% |

  This reproduces the community critique: a fixed failure budget makes long projects collapse unless per-step odds are high — [EN World](https://www.enworld.org/threads/showing-the-math-proving-that-4e%E2%80%99s-skill-challenge-system-is-broken-math-heavy.229919/page-4).

### Inferences
- Recommended band design for the sim: compute a latent score z = modifier(stocks) + effort(coverage) − difficulty + ε, with ε drawn from a bell shape (2d6-like, logistic or normal). Cut z into four bands: success / success-at-extra-cost / partial / failure. A bell ε gives diminishing returns to stock advantages at the extremes. That matches the Tullock/logit forms in section 4 and avoids d20 swinginess (5% even at extremes).
- Keep the d20 DC ladder as the DM-facing language ("Hard = DC 20") but map it internally to probabilities, e.g., the base success rates in section 4.
- Advantage ≈ two draws and keep the best. In the sim it can mean "the DM produces two scenario sets and the better one is used" or "sample two scenarios, keep the more favourable one", a cheap and principled edge mechanism.
- Multi-month projects: avoid a fixed failure budget with long chains, because success collapses toward 0. Use a Blades-style clock, where failures add cost or time but do not reset, or a hazard model (section 4).

### Gaps
- No empirical calibration links TTRPG bands to firm-level outcome frequencies. The cut points must be calibrated on economic base rates (section 4) or by the trained decision model.

## 4. Economic analogues for each element (difficulty, modifiers, effort, contests, degrees of success, cost, clocks, fail forward)

### Takeaway
Each TTRPG element has a well-established economic counterpart. Difficulty is a base rate of project success or overrun. Ability modifiers are firm capabilities and absorptive capacity. Effort/budget feeds a concave success function such as αx/(1+αx). Opposed checks are Tullock/Skaperdas contests. Progress clocks are time-to-build or hazard-rate R&D races. Success at a cost is an adjustment cost. Only Skaperdas (1996) was verified online in this pass; the other bibliographic details are from memory and marked as such.

### Cited Findings
**Opposed checks / rival reactions ↔ contest success functions**
- Skaperdas, S. (1996), "Contest success functions", *Economic Theory* 7(2): 283–290. It axiomatizes additive CSFs with "independence from irrelevant alternatives property as the key axiom", and characterizes two common forms: one where win probability depends on the **ratio** of efforts and one where it depends on the **difference**. — [IDEAS/RePEc](https://ideas.repec.org/a/spr/joecth/v7y1996i2p283-290.html)
  - Ratio form (Tullock): p_i = x_i^r / Σ_j x_j^r; with r = 1 and two players, p_i = x_i/(x_i + x_j).
  - Difference form (logit): p_i = e^{k x_i} / Σ_j e^{k x_j}.
  - Both forms **[UNVERIFIED exact statement; standard in the literature]**. See also Jia, Skaperdas & Vaidya on CSF foundations — [Skaperdas, Vaidya & Jia, IJIO](https://sites.socsci.uci.edu/~sskaperd/IJIOskap-vaidya-jia%20%281%29.pdf) (not fetched).
- Tullock, G. (1980), "Efficient rent seeking", in Buchanan, Tollison & Tullock (eds.), *Toward a Theory of the Rent-Seeking Society*, Texas A&M UP, pp. 97–112. **[UNVERIFIED, from memory]**
- Link to d20 math: the difference form equals the logistic version of "roll + modifier vs roll + modifier". A d20 contest is the piecewise-linear analogue (roughly the "difference" family). Fate's 4dF vs opposition is roughly normal-difference (probit). **[inference]**

**Difficulty ↔ base rates of success and overruns**
- Mansfield et al. (1971), *Research and Innovation in the Modern Corporation*: stage-wise R&D success probabilities. Technical completion is around 0.57, commercialization given completion about 0.65, and economic success given commercialization about 0.74, for an overall ~0.27. **[UNVERIFIED numbers, from memory]**
- PDMA (Griffin 1997; Markham & Lee 2013, *JPIM*): new-product commercial success rate about 59–61%. **[UNVERIFIED, from memory]**
- Flyvbjerg, Holm & Buhl (2002), "Underestimating costs in public works projects: error or lie?", *JAPA* 68(3): 279–295: average cost overrun ~45% (rail), ~34% (bridges/tunnels), ~20% (roads); 9 in 10 projects overrun. Flyvbjerg (2014) on the "iron law" of megaprojects. **[UNVERIFIED, from memory]**
- Dunne, Roberts & Samuelson (1988), *RAND JE* 19(4): 495–515: high entry and exit rates in US manufacturing, with low survival of entrants (≈60% exit within 5 years). **[UNVERIFIED numbers]**
- The sibling file `feasibility_and_execution_risk.md` likely has verified versions; cross-check.

**Ability modifiers ↔ capabilities**
- Cohen & Levinthal (1990), "Absorptive capacity: a new perspective on learning and innovation", *ASQ* 35(1): 128–152. The ability to exploit external knowledge depends on prior related knowledge, so the R&D stock is a modifier on knowledge-acquiring moves. **[UNVERIFIED citation details, from memory]**
- Teece, Pisano & Shuen (1997), "Dynamic capabilities and strategic management", *SMJ* 18(7): 509–533. The firm's ability to reconfigure competences is path-dependent: "paths, positions, processes". **[UNVERIFIED]**
- Barney (1991), *Journal of Management* 17(1): 99–120 (VRIN resources). Wernerfelt (1984), *SMJ* 5(2): 171–180. **[UNVERIFIED]**
- Penrose (1959), *The Theory of the Growth of the Firm*: the "Penrose effect", where managerial capacity limits the rate of growth. This argues for a cap on simultaneous moves, or rising difficulty with the number of concurrent projects. **[UNVERIFIED]**

**Effort / budget coverage ↔ investment success functions**
- Pakes & McGuire (1994, *RAND JE* 25(4)) and Ericson & Pakes (1995, *REStud* 62(1)): firms move up a state with probability αx/(1+αx) given investment x. This is concave, gives zero success at x = 0, and approaches 1 as x → ∞. That those papers are the base model and algorithms is confirmed — [Doraszelski & Satterthwaite 2003](https://www.kellogg.northwestern.edu/research/math/papers/1383.pdf). The exact αx/(1+αx) form was not visible in the fetched excerpt. **[formula UNVERIFIED in this pass; standard in Pakes–McGuire and Doraszelski–Pakes 2007 Handbook of IO chapter]**
- Note: αx/(1+αx) is identical to a Tullock contest against a fixed "nature" effort of 1/α. With coverage c = budget/list price and α = 1/x_list, P = c/(1+c), so coverage 1 gives 50%. That makes "list price" interpretable as the outlay that makes success a coin flip at the given difficulty. **[inference]**

**Progress clocks / multi-month projects ↔ time to build and R&D races**
- Kydland & Prescott (1982), "Time to build and aggregate fluctuations", *Econometrica* 50(6): 1345–1370: capital needs several periods (≈4 quarters) of investment before it becomes productive. **[UNVERIFIED]**
- Loury (1979), *QJE* 93(3): 395–410, and Lee & Wilde (1980), *QJE* 94(2): 429–436: memoryless R&D races in which a firm succeeds at hazard rate h(x), increasing and concave in spending x (Lee–Wilde: flow spending). The success time is exponential with mean 1/h(x). **[UNVERIFIED]**
- Clock mapping: a monthly tick probability h(x) gives a geometric completion time. A 4/6/8-segment clock is a negative-binomial completion time with less variance than a single hazard. **[inference]**

**Degrees of success / success at a cost ↔ real options, overruns, adjustment costs**
- Dixit & Pindyck (1994), *Investment under Uncertainty*, Princeton UP: staged investment, the option to abandon or continue, and sequential (Pindyck 1993 "uncertain cost") investment. "Partial" maps to completing a stage and keeping the option to continue. **[UNVERIFIED]**
- Adjustment costs (Lucas 1967; Gould 1968; Cooper & Haltiwanger 2006, *REStud*: convex plus non-convex costs of capital adjustment). "Success with extra cost" means the target is reached but the convex adjustment cost exceeds plan. **[UNVERIFIED]**
- Overrun distributions are right-skewed and fat-tailed (Flyvbjerg). This supports skewing "extra cost" draws, e.g., lognormal. **[UNVERIFIED]**

**Fail forward ↔ learning from failure**
- Organisational learning from failure: Madsen & Desai (2010), *AMJ* 53(3) (orbital launch failures produce more learning than successes); Cannon & Edmondson (2005), *Long Range Planning*; Sitkin (1992) on "intelligent failure"; Argote's learning-curve work. **[UNVERIFIED, from memory]**. In the sim, a failed move adds a small knowledge-stock increment, which is the 4e "XP whether or not you succeed" rule — [Adept Play](https://adeptplay.com/wp-content/uploads/2023/08/Skill_Challenges_in_Dungeons__Dragons_4th_Edition__Changes_Over_Time_1.pdf).

### Inferences: mechanism → economics → sim usage (summary table)

| TTRPG mechanism (source) | Economic analogue | Use in the sim |
|---|---|---|
| DC ladder 5–30, DM sets DC (D&D 2024 Free Rules) | Base rates: Mansfield stage probabilities, PDMA ~60%, Flyvbjerg overruns, DRS entry survival | DM LLM picks a band (Easy…Nearly impossible). Code maps each band to a calibrated base probability (e.g., Medium ≈ 50% at coverage 1, modifier 0) |
| Ability modifier, floor((score−10)/2) | RBV / absorptive capacity / dynamic capabilities | Stocks (knowledge, capacity, customer base, cash) → bounded modifiers (−4…+5), capped like D&D |
| Proficiency bonus (binary, added once) | Related-diversification / prior experience (relatedness) | +PB if the move is in the firm's existing domain; no stacking |
| Advantage / disadvantage | Information or strategic edge; rival constraints | Best/worst of two draws; never stacks |
| Help action / Assist (+1d, cost to the helper) | Alliances / JV (cost-sharing) | Partner move gives advantage but costs the helper's budget |
| Contest (opposed check), Blades fortune roll for opposing parties | Tullock/Skaperdas CSF, ratio or logit form | Rival reaction scenarios: the rival's counter-effort enters the CSF denominator |
| Coverage = budget ÷ list price | αx/(1+αx) investment success (Pakes–McGuire) | P(success) rises concavely in coverage; >1 also shrinks the overrun tail |
| Success at a cost (DMG fail by 1–2; PbtA 7–9; Fate tie; Blades 4/5) | Adjustment costs; cost overruns | Band 2: effect delivered, cash cost × (1 + overrun) |
| Partial / limited effect (Blades effect levels) | Staged investment / real options | Band 3: a fraction of the input change, with the option to continue |
| Degrees of failure (fail by 5+) | Abandonment and sunk costs; failed entry | Band 4: budget lost, possible side effect (reputation hit) |
| Devil's Bargain (accept a cost for +1d) | Pay a premium to cut risk (expediting, insurance) | DM offers optional trade-offs the firm can accept next month |
| Position ↔ effect trade (Blades) | Mean–variance / risk–return choice | Firm declares a cautious or aggressive variant; this changes both difficulty and magnitude |
| Progress clocks 4/6/8, long-term project 8 (Blades); skill challenge N before 3 failures (4e) | Time to build (Kydland–Prescott); hazard races (Loury; Lee–Wilde) | Multi-month projects as clocks; monthly ticks = effect level; failures add cost or time, not resets |
| Fail forward; 4e XP on failure | Learning from failure (Madsen & Desai) | Failed R&D still adds a small knowledge stock |
| "Rulings over rules"; DM can say no roll needed | Bounded rationality / expert judgement in wargames (matrix games) | DM can auto-succeed trivial moves (no roll) or refuse impossible ones; price list conserves money |

### Gaps
- Bibliographic details for Tullock 1980, Loury 1979, Lee & Wilde 1980, Cohen & Levinthal 1990, Teece et al. 1997, Barney 1991, Wernerfelt 1984, Kydland & Prescott 1982, Pakes & McGuire 1994, Ericson & Pakes 1995, Mansfield 1971, Flyvbjerg 2002, DRS 1988 and Madsen & Desai 2010 are from memory (high confidence on journal and year; page numbers less certain). Verify on RePEc/JSTOR before citing.
- No source was found that formally ties the "list price per 1% input change" to an equilibrium cost of capability change. The conservation-of-money price list has to be justified from benchmarks (see the sibling `investment_cost_benchmarks.md`).
- I found no academic paper on "role-playing games as simulations" that is specific to economic decisions. The wargaming literature (Perla 1990; Curry 2020; matrix games) is the closest, and those links were not fetched in this pass.
