# Pricing and adjudicating strategic moves: business simulations, wargames, economic ABMs, LLM game masters

Context for the report writer: the target system is a monthly 3-firm industrial-equipment simulation (Bertrand-Nash prices in code; firm LLMs propose free-text moves; GM LLM writes 3-6 scenarios; evaluator LLM maps scenarios to numeric effects on inputs and stocks; trained model weights scenarios). Two problems: (a) moves have no price, so the LLM invents costs and moves are randomly cheap / gameable; (b) firm stocks barely affect what outcomes are written or how likely they are. The notes below collect concrete mechanisms practitioners use.

## 1. How do business simulation games (Capsim/Capstone, Markstrat, Cesim) price R&D, capacity, marketing, automation?

### Takeaway
Commercial business simulations never let the player set the cost of an action: every lever is a numeric decision priced by a fixed, published cost function (e.g. Capsim capacity = $6 + $4 x automation per unit; R&D time drives R&D cost at roughly $1M per project-year; promotion has explicit diminishing returns), with time lags, depreciation, decay of stocks, and financing caps. The cost of an R&D project in Markstrat also depends on the firm's own experience (past projects with similar characteristics), which is a direct "stock affects cost" mechanism.

### Cited Findings
**Capsim / Capstone (Team Member Guide and Capstone English guide)**
- Capacity: "Each new unit of capacity costs $6.00 for the floor space plus $4.00 multiplied by the automation rating." Capacity increases take a full year (buy this year, use next year). — [Capsim Capstone 2013 guide, 4.3 Production](https://ww3.capsim.com/guides/capstone2013/the-guide/4-managing-your-company/43-production77ba.html)
- Selling capacity: can be sold at start of year for $0.65 per dollar of original investment; selling below depreciated value creates a write-off; re-buying later costs full price (asymmetric reversibility = cost of flip-flopping). — [Capsim 4.3 Production](https://ww3.capsim.com/guides/capstone2013/the-guide/4-managing-your-company/43-production77ba.html)
- Second shift: a line can produce up to 2x first-shift capacity; second-shift labour costs 50% more. — [Capsim 4.3 Production](https://ww3.capsim.com/guides/capstone2013/the-guide/4-managing-your-company/43-production77ba.html)
- Purchase limit: capacity and automation purchases are "mainly limited by the maximum capital you can raise through stock and bond issues plus excess working capital" (i.e., budget constraint from the balance sheet, not from the designer). — [Capsim 4.3 Production](https://ww3.capsim.com/guides/capstone2013/the-guide/4-managing-your-company/43-production77ba.html)
- Automation: scale 1.0-10.0; each point cuts labour cost about 10%; changing automation costs $4.00 per unit of capacity per point of change and takes a full year. — [Capstone English guide (PDF)](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Cross-lever trade-off: higher automation lengthens R&D projects for small repositioning moves (a 0.7 move takes noticeably longer at automation 8.0 than at 5.0); moves over 2.0 take 2.5-3.0 years regardless. — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- R&D cost is a function of project time: "a six-month project costs $500,000; a 12-month project costs $1,000,000"; project time ranges from 3 months to 3 years, driven by the size of the product change. — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Depreciation: "straight line depreciation method calculated over fifteen years." — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf); see also [Capsim FAQ: how is depreciation calculated](https://ww3.capsim.com/guides/capstone2013/-reports/291-how-is-depreciation-calculated-.html)
- Promotion (awareness) has explicit diminishing returns: "The first $1,500,000 buys 36% awareness"; $3,000,000 total gives about 50% (second $1.5M adds only ~14 pts). A third of existing awareness is forgotten each year; at 100% awareness ~$1.4M/yr maintains it. — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Sales budget (accessibility): diminishing returns at $3,000,000 per product and $4,500,000 per segment; ~$3.3M maintains 100%; accessibility falls by a third per year if budget is zero. — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Stocks enter demand multiplicatively: score multiplier = (1 + awareness or accessibility) / 2. — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Financing caps and penalties: new stock issues capped at 20% of outstanding shares (5% fee); bonds up to 80% of plant and equipment value (5% fee), new bond rate = current debt rate + 1.4 pts; current debt up to ~75% of receivables + 50% of inventory; cash shortfalls trigger an automatic emergency loan ("Big Al") at one year of current-debt interest plus a 7.5% penalty (example: $10M shortfall at 10% costs $1M + $750K) and the stock price drops. — [Capstone English guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)

**Markstrat (StratX)**
- R&D project budget is set by the simulator, not the player: "The budget depends on the requested physical characteristics"; "the more sophisticated the future product, the higher the budget"; it also depends on "the number of projects completed in the past with similar characteristics" (experience stock lowers cost) and on the base (unit) cost requested. Players can learn the required budget via an "online query" or a paid "feasibility study" before committing. — [Markstrat Handbook: Budget required for completion](https://www.stratxsimulations.com/latest_materials_markstrat_web/enu/Handbook-SM-B2B/DocToHelpOutput/NetHelp/WordDocuments/budgetrequiredforcompletion.htm); related pages [Project base cost](https://www.stratxsimulations.com/latest_materials_markstrat_web/enu/Handbook-SM-B2B/DocToHelpOutput/NetHelp/WordDocuments/projectbasecost.htm), [Feasibility studies](https://www.stratxsimulations.com/latest_materials_markstrat_web/enu/Handbook-SM-B2B/DocToHelpOutput/NetHelp/WordDocuments/feasibilitystudies.htm), [Project allocated budget](https://www.stratxsimulations.com/latest_materials_markstrat_web/enu/Handbook-SM-B2B/DocToHelpOutput/NetHelp/WordDocuments/projectallocatedbudget.htm)
- New products start production with a first batch of 100,000 units at the transfer cost shown in the R&D report. — [Markstrat Handbook](https://www.stratxsimulations.com/latest_materials_markstrat_web/enu/Handbook-SM-B2B/DocToHelpOutput/NetHelp/WordDocuments/budgetrequiredforcompletion.htm)

### Inferences
- Pattern for our sim: every move type should map onto a priced lever with a code-side cost function, a lag (months to take effect), a reversibility haircut (Capsim's 65 cents on the dollar), maintenance spend to hold a stock against decay (awareness decays 1/3 per year), and diminishing returns per period (concave response). The LLM should never be the source of the cost number.
- Markstrat's "required budget depends on ambition and on past experience" plus a "query the cost before committing" step is a direct template for making the knowledge stock change both cost and feasibility of R&D moves.
- Capsim's automatic emergency loan with a penalty is a clean way to let moves overspend without the GM having to reject them: overspend is allowed but priced.
- Cross-lever interactions (automation slows R&D repositioning) create genuine trade-offs that cannot be gamed by bundling.

### Gaps
- Cesim Global Challenge and Marketplace (Innovative Learning Solutions) cost rules: I found only marketing slide decks, no published cost tables. Harvard Business Publishing sims likewise not checked.
- Markstrat numeric R&D cost formula is not published in the handbook pages read (only qualitative drivers). Capsim TQM/HR initiative budget caps were in the truncated part of the PDF and were not read.

## 2. Professional wargaming: adjudication methods (free/rigid/semi-rigid, matrix games, committee), and how success probability is tied to resources

### Takeaway
Wargaming doctrine names four adjudication styles (rigid, semi-rigid, free, consensual) and recommends rigid rules anchored in data with adjudicator override (semi-rigid) when outcomes matter. Matrix games ask players for an action + result + reasons, start from a base probability (e.g. 7+ on 2d6 = 58%), and let the umpire apply plus/minus modifiers for argument strength, counter-arguments, difficulty and capabilities; successful/failed actions create lasting modifiers. Combat-style adjudication ties probability to resources via force ratios and lookup tables. Recent evidence (a 2026 preprint with LLM judges) shows semi-rigid adjudication is far more stable than free LLM adjudication.

### Cited Findings
**UK MOD Wargaming Handbook (2017)**
- Definitions (para 3.11): Free: "The results of interactions are determined by the adjudicators in accordance with their professional judgment." Rigid: "determined according to predetermined rules, data and procedures." Semi-rigid: "adjudicated by the rigid method, but the outcomes can be modified or overruled by the adjudicator." Minimal/consensual: "Adjudication is by the collective opinion of players and the adjudicators." — [UK MOD Wargaming Handbook (PDF)](https://assets.publishing.service.gov.uk/media/5a82e90d40f0b6230269d575/doctrine_uk_wargaming_handbook.pdf)
- Matrix games: "players provide several specific arguments for the success of a proposed action"; "If opposed, a short discussion leads directly to an adjudication outcome"; they "rely on an experienced facilitator/umpire." — [UK MOD Wargaming Handbook](https://assets.publishing.service.gov.uk/media/5a82e90d40f0b6230269d575/doctrine_uk_wargaming_handbook.pdf)
- Adjudication "should be applied with as light a touch as possible"; the risk of adjudicators becoming a "dominant player" must be mitigated. Moderation "has perils, since shifting towards average outcomes can all too easily sideline important conclusions." Games that "under- or over-state the consequences of an event or factor can lead to erroneous insights and false lessons." — [UK MOD Wargaming Handbook](https://assets.publishing.service.gov.uk/media/5a82e90d40f0b6230269d575/doctrine_uk_wargaming_handbook.pdf)
- Chance: "Commonly used random number generators include dice, computational methods and look-up tables." Wargames "can illustrate that something is plausible, but will not be able to definitively predict that it is probable." — [UK MOD Wargaming Handbook](https://assets.publishing.service.gov.uk/media/5a82e90d40f0b6230269d575/doctrine_uk_wargaming_handbook.pdf)
- Red team: "a red team that challenges assumptions and, in conjunction with the wargame controllers, can introduce friction." — [UK MOD Wargaming Handbook](https://assets.publishing.service.gov.uk/media/5a82e90d40f0b6230269d575/doctrine_uk_wargaming_handbook.pdf)
- Successor doc: [Defence Wargaming Handbook (gov.uk)](https://www.gov.uk/government/publications/defence-wargaming-handbook); also [Influence Wargaming Handbook](https://assets.publishing.service.gov.uk/media/6494481b9e7a8b00139329d8/Influence_Wargaming_Handbook_web.pdf) (not read in detail).

**CSIAC "Adjudication in Wargaming for Discovery"**
- Rigid: game system is "the final word," manual or computer; can run without a referee. Free: referee judges by expertise; handles unforeseen situations but labour-intensive and open to bias. Semi-rigid: formal system used by referees to "generate unbiased data-driven results" with staff able to adapt. Open: participants use "a conversation approach" to describe and defend actions. — [CSIAC, p.3](https://csiac.dtic.mil/articles/adjudication-in-wargaming-for-discovery/3)
- Matrix: participants construct "verbal arguments why their actions should succeed," opponents argue why they are invalid, the referee assigns a probability, and results are announced after a dice toss. — [CSIAC, p.3](https://csiac.dtic.mil/articles/adjudication-in-wargaming-for-discovery/3)
- Resource-to-probability: combat results tables use the difference between forces, usually a force ratio, varied by a dice roll; Lanchester equations; Dupuy-style point values by type and quality. — [CSIAC, p.3](https://csiac.dtic.mil/articles/adjudication-in-wargaming-for-discovery/3)
- Recommendation: hybrid of tabletop interaction plus digital adjudication tools; judging whether a side pursued a plausible goal is likely beyond what a game system can evaluate, so human (here: LLM) adjudication remains. — [CSIAC, p.5](https://csiac.dtic.mil/articles/adjudication-in-wargaming-for-discovery/5)

**Matrix game rules in practice (GMU Kaliningrad 2018 rules)**
- Argument = instrument of power used + supporting facts + expected outcome. Other teams then give supporting or opposing arguments. Preparatory/internal actions can skip counter-argument and just be rolled. — [GMU Kaliningrad 2018 Game Rules (PDF)](https://csps.gmu.edu/wp-content/uploads/2018/10/GAME-RULES-Kaliningrad-2018.pdf)
- Budget of actions: one turn per team per round; only one instrument of power per turn. — [GMU Kaliningrad 2018](https://csps.gmu.edu/wp-content/uploads/2018/10/GAME-RULES-Kaliningrad-2018.pdf)
- Probability: base success 58% (7+ on 2d6); facilitator applies plus/minus modifiers based on strength of argument and facts, supporting and counter-arguments, and relative difficulty; observed modifiers ranged from -4 (a stretched navy) to +2 (strong arguments and capabilities). — [GMU Kaliningrad 2018](https://csps.gmu.edu/wp-content/uploads/2018/10/GAME-RULES-Kaliningrad-2018.pdf)
- State persistence: outcomes create lasting conditions, e.g., a successful exercise gives +1 to future operations; an overextended navy can lose its next turn. Covert actions are written secretly, rolled by facilitator, and limited to specific capabilities. — [GMU Kaliningrad 2018](https://csps.gmu.edu/wp-content/uploads/2018/10/GAME-RULES-Kaliningrad-2018.pdf)
- MaGCK (Matrix Game Construction Kit, Brynen/Curry et al.) ships discs "for tracking damage, supplies, influence, or other traits" and tracking mats, i.e. explicit resource tokens alongside argument-based adjudication. — [MaGCK listing](https://www.thegamecrafter.com/games/magck-matrix-game-construction-kit)

**Dice-risk adjudication (Connections UK 2025, Mouat)**
- Base probabilities should come from records, trials/historical analysis, unit grades (Raw/Trained/Experienced/Veteran/Elite); personal judgement or crowd-sourcing only when data is absent. Example: marksman 8- on 1D10 = 80%, +1 per advantage (unaware target, short range, scope) and -1 per disadvantage (cover, moving target, tired). Battle level: relative odds, training and posture dominate (DSTL posture-and-odds table). Outcome bands: Success (Normal, Culminating, Unfortunate) and Failure (Common, Defeat, Disaster). Monte Carlo via Excel RAND to produce a range of results. — [Mouat, Dice Risk Adjudication (PDF)](https://www.professionalwargaming.co.uk/250906-DiceRiskAdjuducation-CUK-Mouat-O.pdf)

**LLM judges under wargaming adjudication styles (Epstein, Oct 2026 preprint, not peer reviewed)**
- Compares Rigid, Semi-Rigid (rulebook anchor, judge may adjust with a stated reason), Free, and an Estimative panel (4 judge AIs, median rules). Rigid difficulty = round((100 - stated %)/5) + 1 on a seeded d20. Re-running the same judge changed 2.9-6.1% of outcomes under Semi-Rigid vs 13.5-15.9% under Free. Semi-Rigid tracked the anchor closely (correlations -0.60 to -0.93), Free much less (-0.14 to -0.41), panel not at all (+0.09). Panel changed 40 rulings but net pass count moved only 8 (hidden flips). No judge ever said "not sure." Recommendations: pick the adjudication method before the judge model; measure the noise floor with repeat runs; publish an "adjudication statement" (method, judge config, rubric, number of rulings behind each conclusion). — [Epstein, "Thumb on the scale" (arXiv 2610.32066)](https://arxiv.org/pdf/2610.32066)

### Inferences
- For our evaluator: adopt semi-rigid. Code computes a base probability/effect from stocks (force-ratio analogue: own capacity/knowledge/cash relative to rivals and to the move's requirement), and the LLM may only shift it by bounded modifiers (e.g. -4..+2 on a 2d6 scale, or +-1 effect level) with a logged reason. The Epstein preprint suggests free LLM adjudication would be ~3-5x noisier than anchored adjudication.
- Matrix-game structure (action, intended result, reasons) is a ready-made schema for firm LLM moves; competitor firms (or a red-team LLM) supply counter-arguments that lower the modifier.
- Lasting conditions (+1 next time after a successful exercise; lose next turn after overextension) are the wargaming analogue of stocks feeding back into future success.

### Gaps
- Chris Engle's original "strong reason" rules (e.g. +1 per strong reason) and Curry/Perla's exact matrix-game guidance and BOGSAT critiques: I did not retrieve a primary text. The War on the Rocks piece ["The Obstacles on the Road to Better Analytical Wargaming"](https://warontherocks.com/2019/10/the-obstacles-on-the-road-to-better-analytical-wargaming/) and [Curry 2020 "Professional wargaming: a flawed but useful tool"](https://researchspace.bathspa.ac.uk/13197/1/13197.pdf) appeared in search but were not read.
- RAND and NATO adjudication handbooks not retrieved.

## 3. Game-design economics and economic ABMs: action points, cost curves, dice modifiers from state, and how ABMs cost investment and innovation

### Takeaway
Economic ABMs make innovation a stochastic function of spending: in Dosi et al.'s K+S model R&D is a fixed share of past sales and the probability of an innovation draw is 1-exp(-zeta*RD), with the size of improvement drawn from a Beta distribution (which can be negative); investment is priced by machine cost and a payback rule. Tabletop RPG design (Blades in the Dark) ties "effect" to resources/tier and lets players trade risk for effect, which is a compact model for stocks scaling outcomes.

### Cited Findings
**Dosi, Fagiolo, Roventini K+S model (LEM WP 2008/21)**
- R&D budget: RD_i(t) = nu * S_i(t-1), 0<nu<1, benchmark nu = 0.04. Split: IN = xi*RD, IM = (1-xi)*RD, benchmark xi = 0.50. — [Dosi et al., LEM WP 2008-21](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- Probability of accessing an innovation: theta_in = 1 - exp(-zeta1 * IN); imitation theta_im = 1 - exp(-zeta2 * IM); benchmark zeta1,2 = 0.30. — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- Innovation magnitude: A_in = A*(1+x_A), B_in = B*(1+x_B), x ~ Beta(3,3) on support [-0.15, 0.15], so an innovation can be worse than current tech; firm adopts only if it lowers price + b*unit cost (payback b = 3). Imitation copies a competitor's technology, chosen with probability weighted by technological distance (closer firms easier to copy). — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- Capital goods priced at markup: p = (1+mu1)*c, mu1 = 0.04, c = w/B. Expansion investment = desired capital stock minus current capital; capital growth capped at a maximum rate; machines scrapped by payback rule or when older than eta = 20 periods. — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)

**Blades in the Dark (tabletop RPG, SRD)**
- Effect levels Great (3 clock ticks), Standard (2), Limited (1), Zero. GM judges effect from factors: potency, scale, and quality/tier ("effectiveness of tools, weapons, or resources, usually summarized by Tier"); fine items +1 quality; if outclassed in quality the effect is reduced. Players can trade position (risk) for effect, or push for +1 effect at a cost of 2 stress. Long projects are progress clocks filled by effect. — [Blades in the Dark: Effect](https://bladesinthedark.com/effect); [SRD](https://raw.githubusercontent.com/amazingrando/blades-in-the-dark-srd-content/master/Blades-in-the-Dark-SRD.md)

### Inferences
- K+S gives a ready functional form for our knowledge stock: probability of an R&D breakthrough per month = 1 - exp(-zeta * spend) (concave, cannot be bought to certainty), with an improvement size drawn from a distribution that includes failure. Make zeta depend on the knowledge stock to make stocks matter.
- Imitation probability weighted by technological distance is a model for "copy competitor" moves: cheap but only feasible if close.
- Blades' "effect from tier/quality relative to opposition" plus "clocks" is a model for multi-month strategic projects: each month's spend and stocks determine ticks, and the effect lands only when the clock fills. This prevents one-shot cheap moves from yielding large effects.

### Gaps
- Eurace and NK-landscape strategy simulations (Levinthal; Gavetti) were not researched in this pass.
- Board-game action point systems and escalating costs (e.g. worker-placement) were not sourced; no citation collected.

## 4. LLM simulations with game masters: feasibility checking against state and resources, and anti-gaming

### Takeaway
LLM simulation frameworks ground actions by keeping key variables (money, inventory, relations) in code and either rejecting invalid actions (Concordia) or running a separate checker agent against a fixed action menu (WarAgent's Secretary Agent). Pure-narrative adjudicators (Snow Globe) track no resources and drift from player plans. Anti-gaming in traditional practice relies on: priced levers with diminishing returns, limited actions per turn, opposed arguments/red teams, data-anchored base probabilities with bounded umpire modifiers, and lasting penalties for overextension.

### Cited Findings
**Concordia (Vezhnevets et al., Google DeepMind, 2023)**
- The GM is built from components like an agent; GM components describe world state so the GM can decide what event follows an action. The GM "decides on the outcome of their attempt, and generates event statements." Providing grounding for experimental variables is "The most important responsibility of the GM." Grounded variables are "tracked in Python" by a dedicated component that maintains state and expresses it in language. "Whenever an agent tries to perform an action that violates the grounding" the GM tells the agent the action was invalid. Money example: the GM might "prevent them from paying more than they have available." An inventory component example has agents trading beans for money. A small-business experiment would need "a grounded variable that accounts for money and goods to be exchanged between agents." — [Concordia paper, arXiv 2312.03664](https://arxiv.org/pdf/2312.03664)

**WarAgent (Hua et al., 2023)**
- Fixed action space: wait, general mobilization, declare war, military alliance, non-intervention treaty, peace agreement, send message; each with publicity setting, input type, and whether it requires a response. — [WarAgent, arXiv 2311.17227](https://arxiv.org/pdf/2311.17227v2)
- Secretary Agent per country checks "the appropriateness and basic logical consistency" of proposed actions: action name in the action space, inputs formatted correctly, logical coherence (cannot accept an alliance never requested). It suggests fixes, negotiates up to four exchanges, then amends the proposal itself. State held in a "Board" (relations: war, alliance, non-intervention, peace) and "Stick" (domestic state; only mobilization implemented), converted by a rule-based function into a paragraph in each agent's prompt. — [WarAgent](https://arxiv.org/pdf/2311.17227v2); [code](https://github.com/agiresearch/WarAgent)

**Snow Globe (IQT Labs, 2024)**
- Control LLM collects proposed actions, then: "Weave these plans into a cohesive narrative of what happens in the next month"; adds "Include unexpected consequences." No explicit resource tracking, probability rolls, feasibility checks, or enumeration of multiple outcomes; uses run-to-run variation as the distribution. Weaknesses: repetition across moves and drift from players' plans, including inventing player actions. — [Snow Globe, arXiv 2404.11446](https://arxiv.org/html/2404.11446v1); [code](https://github.com/iqtlabs/snowglobe)

**Anti-gaming mechanisms evidenced above**
- Cost set by system not player: Capsim cost functions; Markstrat required budget computed by simulator with paid feasibility study. — [Capstone guide](https://ww2.capsim.com/PDF/Capstone_English.pdf); [Markstrat](https://www.stratxsimulations.com/latest_materials_markstrat_web/enu/Handbook-SM-B2B/DocToHelpOutput/NetHelp/WordDocuments/budgetrequiredforcompletion.htm)
- Diminishing returns and decay: Capsim promotion ($1.5M -> 36%, $3M -> ~50%; 1/3 annual decay). — [Capstone guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Budget caps: financing limits (20% stock, 80% of PP&E bonds) and emergency loan penalty. — [Capstone guide](https://ww2.capsim.com/PDF/Capstone_English.pdf)
- Action budgets: one action and one instrument of power per turn. — [GMU Kaliningrad 2018](https://csps.gmu.edu/wp-content/uploads/2018/10/GAME-RULES-Kaliningrad-2018.pdf)
- Opposed arguments and red team friction. — [GMU Kaliningrad 2018](https://csps.gmu.edu/wp-content/uploads/2018/10/GAME-RULES-Kaliningrad-2018.pdf); [UK MOD Handbook](https://assets.publishing.service.gov.uk/media/5a82e90d40f0b6230269d575/doctrine_uk_wargaming_handbook.pdf)
- Anchored adjudication reduces judge noise: Semi-Rigid 2.9-6.1% vs Free 13.5-15.9% outcome changes on rerun. — [Epstein 2026 preprint](https://arxiv.org/pdf/2610.32066)
- Outcome-bias warning ("I won; therefore the game is good") and preference for data-based probabilities over judgement. — [Mouat 2025](https://www.professionalwargaming.co.uk/250906-DiceRiskAdjuducation-CUK-Mouat-O.pdf)

### Inferences
- Recommended design synthesis for our pipeline (inference, not sourced as a single practice):
  1. Decompose each free-text move into a menu of priced primitives (capacity add, automation change, R&D project with target spec, marketing spend, price-access deal, etc.), WarAgent-style, with a checker LLM or code validator; "custom" moves must be decomposed into primitives or rejected.
  2. Price primitives in code (Capsim/Markstrat style): cost functions with lags, reversibility haircuts, maintenance against decay, concave response, cost lowered by experience stock.
  3. Feasibility gate in code (Concordia-style grounded variables): cash + credit line caps; overspend triggers a penalty loan rather than silent acceptance.
  4. Success probability from stocks via a closed form (K+S 1-exp(-zeta*spend), zeta increasing in knowledge; or force-ratio analogue vs rivals), then bounded LLM modifiers for argument quality and rivals' counter-arguments (matrix/semi-rigid), logged with reasons.
  5. Have scenario weights constrained by these code-computed base probabilities, so the trained weighting model cannot assign high probability to outcomes the stocks do not support; measure judge noise floor with repeat runs.
- Snow Globe is an example of the failure mode the user describes: a narrative GM without grounded variables produces outcomes not tied to resources.

### Gaps
- Generative Agents (Park et al.), AgentSociety, and other LLM tabletop adjudication papers were not read in this pass; no specific feasibility mechanisms from them are cited.
- No source found that documents LLM firms gaming an LLM adjudicator in an economic sim specifically; anti-gaming claims are transferred from human wargaming and business sims.
