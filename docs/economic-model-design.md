# Economic model design: choices, assumptions and literature

This repo file is the current version; the online doc (https://claude.ai/artifact/XdY3n4ZesSUwHTUaRt5nMP) is an older snapshot. Checked against the code on 2026-11-29.

## Brief

This is the economics behind the simulation backend: each modelling decision, why it was made, and the literature it rests on. The code-level spec is [technical-spec.md](technical-spec.md). The research reports in [research/](research/) hold the full literature reviews; the move-pricing build spec is [dm-spec.md](dm-spec.md).

The model rests on five decisions:

1. **Prices are solved, not chosen by LLMs.** Each month, a standard oligopoly price game is solved in code. LLMs act only on the strategy layer that shifts the game's inputs.
2. **Firms compete on price with differentiated products** (Bertrand-Nash), using CES demand with an outside option. Elasticity is calibrated to Vireon's 31.6% equipment margin.
3. **Six inputs per firm, x_i, are the only channel from strategy to market outcomes.** Each one enters the demand or profit equation in a distinct place.
4. **Three stocks carry the past into the future:** capacity, knowledge and customer base, plus a cash ledger. They give investments a cost today and a payoff later.
5. **Uncertainty enters through scenarios, and code prices them.** LLMs write possible futures and say which inputs each one moves. In the dungeon-master (DM) flow, code sets each move's cost, odds and effect size from list prices derived from the stock laws, and a trained decision model weighs the futures.

## Two layers: prices in code, strategy in LLMs

Prices come from a Nash equilibrium computed in code each month. LLMs never set prices; they change the inputs the equilibrium is computed from.

- **Why not let LLMs set prices:** LLM agents that set prices in repeated games collude. GPT-4 agents in a repeated logit-Bertrand market reached supracompetitive prices, close to monopoly under some prompts ([Fish, Gonczarowski & Shorrer](https://arxiv.org/html/2404.00806v5)). LLM pairs in Cournot markets produced about half the Nash output ([Strategic AI in Cournot Markets](https://arxiv.org/html/2601.17263v1)). A solved equilibrium removes that artefact, so price outcomes follow from costs and demand, not from prompt wording.
- **Why this split works economically:** prices adjust fast and can be modelled as a static game each period. Investments, entry and alliances are slow and lumpy, and they shift the game's primitives. Dynamic oligopoly models use the same split: a static price game each period plus state variables that firms invest in ([Ericson & Pakes 1995](https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html); [Besanko, Doraszelski, Lu & Satterthwaite 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf)).
- **What the LLMs add:** the space of possible strategic moves is open-ended (a partnership, a lobbying push, a recall), and no dynamic equilibrium over that space can be computed. LLMs propose moves and imagine consequences. The economics stays in the equations they feed, and in the DM flow code also prices every consequence, so no generative LLM sets an odd, a euro amount or a price: code computes prior odds and the friend's trained decision model gives the final probabilities.
- **Cost of the choice:** the static solver sees no dynamic incentive. Building share now to harvest later, or pricing low to deter entry, has to come from the LLM moves, not from the price game. This follows from the decision to keep prices out of LLM hands, and we accept it.

## Market model: Bertrand-Nash with CES demand

Firms set prices for differentiated products. Each buyer's spending splits across the firms and an outside option (other suppliers, or not buying), following a CES share rule.

```
s_i = w_i p_i^(1-sigma) / (A0 + sum_j w_j p_j^(1-sigma)),   q_i = s_i E / p_i,   markup: (p_i - mc_i)/p_i = 1 / (sigma - (sigma-1) s_i)
```

| Choice | Why | Alternative rejected |
| --- | --- | --- |
| Price competition (Bertrand) | Equipment makers quote prices per order, and Vireon is a ~2% share price-setter, not a quantity-setter in a homogeneous market. Price is the variable LLM moves and tariffs act on | Cournot. It was chosen earlier because homogeneous Bertrand gives zero margins; with differentiated products Bertrand gives positive margins, so that reason falls away |
| Differentiated products | Identical homogeneous Bertrand firms price at cost, but Vireon earns 31.6% gross margin. Differentiation is the standard way to get positive margins with price setting | Homogeneous goods |
| CES shares | Standard in trade work on tariffs, where import demand is CES across sources (Armington). The 2018 US tariff studies use it and estimate substitution elasticities ([Fajgelbaum et al.](https://www.nber.org/papers/w25638.pdf)). It needs two parameters: sigma and the outside weight | Logit. Its market-size and outside-good parameters cannot be identified from 24 data points ([Berry 1994](https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html)). Linear demand needs an intercept per firm |
| Outside option A0 | Lets the whole market shrink when all firms raise prices, so a joint price rise is not free. Calibrated so each firm has a 5% share and 85% of spending goes elsewhere | No outside good. Total sales would then be fixed and prices would only reshuffle shares |
| sigma calibrated to the margin | With s = 5% and a soft capacity cost, matching the 31.6% margin gives sigma = 3.32 at the calibrated 60% utilisation. That is close to the ~3 from the earlier spec | Taking sigma from the literature: published estimates for equipment vary too widely to pin it down |
| Soft capacity cap | Marginal cost rises steeply near capacity: mc = c(1 + kappa u^rho) with rho = 10. This follows Besanko et al. (2010), who use the same form with a Bertrand game and show it keeps a pure-strategy equilibrium. It also reflects Kreps and Scheinkman: capacity committed first, then price competition ([Kreps & Scheinkman 1983](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html)) | A hard cap, which can break the existence of a price equilibrium |

The solver iterates best responses until no firm wants to change its price, which defines a Nash equilibrium. In the symmetric base case it matches the analytic markup formula to 4e-11.

## The input vector x_i

The six inputs are what the profit and demand equations need from each firm, and nothing more. Every strategic move and scenario reaches the market only by changing one of them. They were derived by reading off where a firm-specific number enters the equations:

```
pi_i = p_i * q_i(p, w_i = appeal_i * access_i)  -  VC(q_i; mc_i, K_i)  -  F_i  +  W_i
          revenue                                   variable cost         fixed   wildcard
```

| Input | What it is | Where it enters | Why it is a separate input | Literature |
| --- | --- | --- | --- | --- |
| 1. Marginal cost mc_i | Cost of one more unit at normal utilisation, before tariffs and input-cost index | Variable cost; sets the price floor and, through the markup, the price | The main channel for cost-cutting, process R&D, sourcing and relocation. Tariffs and input prices multiply it from outside | Standard in every oligopoly model; the cost side of the Lerner condition |
| 2. Product appeal | How much buyers prefer this firm's product at equal prices: quality, features, reputation | Demand weight w_i; a 10% rise in appeal raises demand by 10% at given prices | Shifts demand without changing cost. A better product can carry a higher price, which no cost input can represent | Quality in discrete-choice demand ([Berry 1994](https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html)); the quality ladder of Pakes and McGuire ([Doraszelski & Judd](https://www.nber.org/papers/t0304.pdf)) |
| 3. Capacity K_i | Output per month the firm can produce at normal cost | Soft cap in variable cost: mc rises steeply as output nears K | The only input that limits quantity. Capacity races and preemption are the core dynamics in price-setting industries | [Besanko et al. 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf); [Kreps & Scheinkman 1983](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html) |
| 4. Market access, 0 to 1 | Share of buyers who can or will consider buying from this firm: approved-vendor lists, distribution, legal permission to sell | Demand weight w_i, multiplied with appeal | Appeal is how much buyers like you; access is how many can buy at all. A market ban, losing a distributor or entering a new region is a jump in access, not in appeal | The awareness or consideration-set model ([Doraszelski & Markovich 2007](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)) |
| 5. Fixed cost F_i | Monthly cost that does not vary with output: overheads, staff, maintenance, base R&D | Subtracted from profit | Does not change prices in the short run, but decides whether a firm makes money. Restructuring, new offices and compliance costs go here | Short-run price theory: fixed costs do not enter the first-order condition |
| 6. Wildcard W_i | Money in or out that none of 1-5 can express: service income, interest, a fine, a one-off contract fee, investment outlays | Added to profit; no effect on prices | Keeps 1-5 interpretable. Without it, the evaluator would force a fine into marginal cost and distort prices | Our design choice. Its share of each scenario's effect is logged, and a recurring use is a sign a new input is needed |

**Why appeal and access are multiplied, not merged:** in the CES formula only their product w_i matters for this month's prices. They are kept apart because they change for different reasons and at different speeds. Appeal comes from the knowledge stock, and access from the customer base and from discrete events such as bans or market entry. Merging them would hide which mechanism moved demand.

**Tests for adding an input** (agreed earlier): it must enter the profit or demand equation, must not be reproducible from the existing inputs, and must be measurable. Wildcard uses that recur across scenarios are candidates to promote; inputs no scenario ever moves are candidates to drop.

**What is deliberately not an input:** price, which the equilibrium solves; the elasticity sigma and market size, which are market-wide parameters, not firm attributes; and tariffs, FX and input-cost indices, which are exogenous variables that act through marginal cost.

## Stocks and delayed effects

Scenario effects are immediate: one-month money, or a permanent change to x from next month. Only investments are delayed, and the delay lives in the stocks rather than in the effects. That keeps the rule of immediate effects everywhere except where the cost-now, payoff-later timing is the point.

**Why investments need a delay.** If a capacity or R&D investment paid off in the same month it was paid for, the firm would face no trade-off. Every investment with a positive return would be made at once, so the discount rate and cash would never bind. The strategic content of investment is spending now for a payoff later, and the 8% discount rate exists to price that gap. Without stocks, spending today has no payoff tomorrow and nothing wears out. The literature shows that persistence and depreciation of capacity are what produce preemption races and dominant firms under price competition ([Besanko & Doraszelski 2004](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf)). Details are in [research/Firm stock variables for price sim.md](research/Firm%20stock%20variables%20for%20price%20sim.md).

**How the delay is implemented.** Each investment goes into a pipeline with an arrival month:

| Stock | Delay | Decay | Source |
| --- | --- | --- | --- |
| Capacity | 1 month after payment (close to immediate) | 10%/yr | lit: build lag as in Dosi et al. (2008); depreciation as for equipment. Open: plant builds take 12-24 months in the investment literature (see [dm-spec.md](dm-spec.md) section 12) |
| Knowledge (R&D) | 12 months, with a random success factor (mean 1, sd 0.3) | 15%/yr | lit: R&D pays off after 1 to 2.5 years ([Hall, Mairesse & Mohnen 2010](https://nber.org/system/files/working_papers/w15622/w15622.pdf)) |
| Customer base | None: built by units sold each month | 17%/yr churn | lit and data: Vireon renewals fell from 94% to 84% |

The outlay is paid as one-off money next month, and the stock grows when the pipeline item arrives. Every month the stocks are mapped to x again, so the payoff reaches prices automatically.

**The long-run preview.** For each scenario, the code runs the market forward 120 months with no LLM calls, once with the scenario and once without. It reports the difference in each firm's discounted profit. This lets the decision model see both the cost and the later benefit of an investment. Results from the calibrated base state:

| Scenario effect on firm F1 | Next-month profit change | 120-month discounted profit change |
| --- | --- | --- |
| Marginal cost -2%, permanent | +EUR 0.40M | +EUR 64.3M (rivals -2.2M each) |
| Invest EUR 20M in capacity | -EUR 20M | -EUR 14.0M (rivals -0.9M each) |
| Invest EUR 20M in R&D | -EUR 20M | +EUR 9.8M (rivals -1.3M each); over 36 months it would show -11.8M |

**Decided (2026-11-28): calibrate R&D to its measured return, 12-month lag, 120-month preview.** The investigation showed the lag matters little; the elasticity of cost and appeal to knowledge decides whether R&D pays. The elasticity is now set so that R&D earns about 20%/yr, the low end of the 20 to 30% private returns in Hall, Mairesse & Mohnen (2010), and the lag is 12 months, the low end of their 1 to 2.5 years. The preview runs 120 months so that the R&D payoff is visible to the decision model; over 36 months an R&D investment would always look like a loss. Utilisation was recalibrated at the same time from 80% to 60%, because 80% gave a tariff pass-through of 0.30 against Vireon's roughly 0.9. Both choices are checked by automated tests (`tests/test_economics.py`, `tests/test_shocks.py`).

**The cash ledger.** Cash is the fourth stock, but it is an account, not a productive asset, so it does not depreciate: money does not wear out, it earns interest. Each month the code does one booking, and a test checks that end cash always equals start cash plus the sum of profits.

```
cash(t+1) = cash(t) + gross profit(t) - fixed cost(t) + service income(t) + interest(t) + one-offs(t)
```

| Item | Direction | How it is set |
| --- | --- | --- |
| Start balance | | 3 months of total revenue, about EUR 132M per firm (set parameter) |
| Gross profit from equipment sales | adds | From the Nash prices and volumes of the month |
| Fixed cost | draws | Calibrated to a 10% operating margin; includes maintenance capex and base R&D |
| Service income | adds | 0.0056 per customer in the base per month, about EUR 7.2M at the start |
| Interest | adds | 3%/yr on positive cash only |
| Investment outlays (capacity, R&D) | draws | Booked as a one-off payment the month after the move, the stock arrives after its lag |
| Other one-offs (wildcard) | either | Fines, settlements, subsidies, contract fees; named cause, cap 12 months of revenue |

**When cash runs low.** Only one rule acts: the cash gate scales an investment down to the cash left after payments already due that month (`cash_gate = scale_down`), and the round record logs the amount actually spent. There is no borrowing, no interest charged on negative cash and no bankruptcy: losses or fines can push cash below zero and the firm carries on. In the DM flow, a move's budget is also capped at cash before it is priced, and spending beyond the headroom (cash minus one month of operating cost) lowers the move's odds. A credit line, covenant and default rule are proposed in [research/ideation/Gaming, calibration, borrowing and RL.md](research/ideation/Gaming,%20calibration,%20borrowing%20and%20RL.md) but not built. The firm LLM sees its cash and is told to respect it, and the scenario generator is told to judge feasibility from cash. Cash also counts toward the score, since the objective is discounted profit, which is the same as discounted cash flow here.

**How much each stock matters today.** An honest review after the tests and the first live run, which used the legacy flow (the DM flow, below, is built to fix the bypass): the mechanics of all four stocks work as designed, but two are close to decorative at the current calibration, and in the live run the LLM evaluator bypassed the investment stocks entirely.

| Stock | What feeds it | What it changes | Effect size now | In the live run | Verdict |
| --- | --- | --- | --- | --- | --- |
| Capacity | invest_capacity, 1-month lag, 10%/yr decay | Soft capacity cost (marginal cost rises near full use) | Small: at 60% use, +5% capacity lowers price 0.2% and a EUR 10M build loses about 0.02 per month; matters only if demand grows a lot or capacity is cut (-20% raises price 1.9%) | Never used; the evaluator gave a free capacity x1.1 instead | **Underused** |
| Knowledge (R&D) | invest_knowledge, 12-month lag, 15%/yr decay | Marginal cost and appeal, elasticity 0.08 each | Real but late: EUR 10M lifts monthly profit about 0.20 from month 16 (about 24%/yr); nothing shows in runs of 12 rounds or fewer | Never used; free appeal x1.05 to x1.1 instead (the same appeal through R&D would cost about EUR 225M) | **Underused (bypassed)** |
| Customer base | Units sold each month, 17%/yr churn, customer_base effects | Market access (elasticity 0.3) and service income | Moderate and slow: losing 20% of customers cuts share 5.5% and service income 20%, a quarter recovered in 24 months | Used once (x0.8 in one scenario); marketing moves went to free access multipliers | Works, lightly used |
| Cash | Profits and one-offs | Gates investment; earns interest | Rarely binds: start cash EUR 132M is above the investment cap (2 months of equipment revenue, about EUR 58M) and profits are positive | Investments were never booked, so cash never moved except through profit | **Underused as a constraint** |

**What would make the stocks matter.** (1) Money must buy stock changes, not free multipliers, and (2) firms must know what things cost. The DM flow does both: funded effects are booked through the capacity and knowledge pipelines (and scheduled changes for cost, access and customer base) at list price, and the firm prompt carries the list prices. In the legacy flow both remain prompt rules only. (3) Optional realism: borrowing at a spread and a default rule, so cash becomes a real constraint; proposed, not built. The evidence is in [testing/llm-run-review.md](testing/llm-run-review.md) ([Claude Doc](https://claude.ai/artifact/TYREm4uCsZoKa6udvJkn2R)).

## Strategy layer economics

Each month, every firm proposes one free-text move, LLMs imagine a few joint outcomes for next month (4 in the live setup), the decision model gives each a probability, and one outcome is sampled and applied. Two flows exist:

- **Legacy flow (only with `dm.enabled: false`):** a game-master LLM writes the outcomes and an evaluator LLM maps each onto x, the stocks, one-off money or exogenous variables, including the size of every effect.
- **Dungeon-master (DM) flow (`dm.enabled`, the default since 2026-11-28):** the firm also gives a budget, the LLMs narrate and classify, and code prices the effects (below). In the live setup (`configs/dm_dynamics.json`) a rater LLM sets each move's difficulty and code rolls a d20 for each move before the stories are written, so the scenarios differ only in consequences. How it works now: [dm-overview.md](dm-overview.md); original build spec: [dm-spec.md](dm-spec.md).

- **Why scenarios rather than applying moves directly:** a move's result depends on rivals' moves, on execution and on outside events. Several discrete futures with probabilities is how scenario planning represents that, and it gives the decision model a clear job: weighting outcomes.
- **Sample or expected value:** sampling one scenario keeps outcomes discrete and lets runs diverge, as real histories do. The expected value (EV) smooths everything into an average and suits continuous effects only. Sampling is the default.
- **Information:** firms see prices, shares, market size and last month's moves of all firms, plus their own private state. They do not see rivals' current moves, costs or cash. Limiting what rivals can observe makes tacit collusion harder to sustain ([Green & Porter 1984](https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information)).
- **Objective:** firms maximise profit discounted at 8% a year. This is a set parameter, and the value is arbitrary.
- **The wildcard is a residual, not a source of profit:** it may carry only money with a named, concrete cause, such as a fine, a settlement, a one-off fee or a subsidy. The code rejects wildcard effects with no stated cause or with luck words such as "windfall" or "pays off", and caps each one at 12 months of revenue (about EUR 345M; raised from a quarter of a month on 2026-11-29). Scenarios where money makes up over half the effect are flagged.

**Pricing moves: code owns odds, money and effect sizes (DM flow).** In the legacy flow the evaluator LLM states investment amounts and multipliers, and only the cash gate checks them; the live runs showed it hands out free appeal and capacity gains. The DM applies one rule instead: price the effects, not the moves. Moves stay open-ended; the reasoning and literature are in [research/Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md).

1. **Firm:** a free-text move, a budget in EUR M and a rationale. Code parses the budget ("50k" is 0.05), caps it at cash, and treats a budget under EUR 0.5M or holding course as a no-roll move that always succeeds.
2. **Narrator LLM:** 4 scenarios in the live setup (3 to 6 otherwise), each with an outcome tag per move (success, success with extra cost, partial, failure) and no money amounts. A code die check requires a scenario driven by something no firm chose, a quiet scenario and a tail event, plus (without roll first) a shortfall scenario for every move that needs a roll. With roll first, every scenario carries each move's rolled tag. After one re-ask, code templates fill any gap.
3. **Mapper LLM:** which inputs each scenario changes, with sizes from a fixed scale (1, 2, 5, 10 or 20%), each line marked funded (paid by the move), side (a small consequence of the firm's own move: at most +6% if lucky, -15% if bad) or external (another firm's move, kept only for firms whose moves collide on that input, at most 15%).
4. **Code:** the funded sizes in the success scenarios are the move's aim. Coverage = budget ÷ list cost of the aim. The band odds come from the d20 check (d20 + modifier against the rater's DC; the older logistic score z = ln(min(coverage, 4)) + stock modifiers − difficulty is still available). Funded effects are resized to what the money buys: the full allotment in a success, the same plus an overrun drawn from project data in a success with extra cost, half in a partial, and 10% of the budget in a failure. Code then turns the odds into a prior per scenario and runs ledger checks.
5. **Decision model:** returns probabilities; one scenario is sampled. With the rater on it gets no code prior, and with roll first the move outcomes are already fixed, so it weighs the consequences.

**List prices** are taken from the engine's own stock laws wherever one exists, so the rulebook and the engine cannot disagree; the rest are set parameters.

| Input | List price at the base state | How the engine books it | Arrives |
| --- | --- | --- | --- |
| Capacity | about EUR 2.0M per +1% (6 months of unit cost per unit) | capacity pipeline | 1 month |
| Appeal, with the same cut in unit cost, via R&D | about EUR 13M per +1% (from the knowledge elasticity 0.08; rises as knowledge grows) | knowledge pipeline, no noise | 12 months |
| Marginal cost via restructuring | EUR 4.1M per -1% (set parameter, spec range 3.5-4.7) | scheduled permanent modifier | 12 months |
| Fixed cost | EUR 2.45M per -1% (set parameter, range 2.1-2.8) | scheduled permanent modifier | 12 months |
| Customer base | EUR 3.2M per +1% (set parameter) | scheduled change to the stock | 1 month |
| Market access | k ln((1-n0)/(1-n1)) with k = EUR 60M, so 0.90 to 0.91 costs about EUR 6.3M (set parameter) | scheduled permanent modifier | 3 months |
| Prices, market size, growth, tariffs | not purchasable from a firm budget | | |

**Money is conserved on average.** An uplift per difficulty level makes the list price the average realised cost: at full coverage, the reference firm gets one euro of list value per euro spent, counting failures and overruns. A clever move can do better by a capped factor (1.34 for routine up to 3.0 for very hard moves). Every funded move can fail, and the same move in the same state gets the same odds whatever its wording.

**What the DM leaves out.** With the rater off, every move that needs a roll is rated "standard" and counts as in the firm's domain. Tier 1 (`configs/dm_dynamics.json`) adds the rater and the d20 difficulty ladder; see [dm-overview.md](dm-overview.md). Multi-month project clocks, debt and financing, and contests between firms chasing the same target come later. The odds, uplifts and the set-parameter list prices are defaults to be fitted to base rates (DM spec criteria 8 and 9).

## Calibration and set parameters

The base state is 3 identical firms, each a copy of Vireon's equipment business, in one market. Values from the data or literature are calibrated. The rows marked **set parameter** are our choices: they are not in the data, and they can be changed in `sim-backend/sim/config.py`.

| Parameter | Value | Status | Basis |
| --- | --- | --- | --- |
| Equipment revenue per firm | EUR 28.82M a month | data | Vireon pumps and separators, Dec 2025 to Nov 2026 |
| Equipment gross margin | 31.6% | data | same |
| Service gross profit | EUR 7.15M a month | data | Vireon lifecycle service line |
| Elasticity sigma | 3.32 | calibrated | chosen so the Nash margin equals 31.6% |
| Capacity curve kappa, rho | 1.0, 10 | lit | Besanko et al. (2010) |
| Capacity depreciation | 10%/yr | lit | equipment depreciation |
| Knowledge depreciation, lag | 15%/yr, 12 months | lit | Hall, Mairesse & Mohnen (2010) |
| Knowledge elasticity | 0.08 on cost, 0.08 on appeal | calibrated | a total of 0.16 gives a private return on R&D of about 20%/yr, inside the 20 to 30% literature range (Hall, Mairesse & Mohnen 2010); the shock test measures 24%/yr gross |
| Customer churn | 17%/yr | lit + data | Vireon renewal decline (no peer-reviewed B2B churn rate found) |
| Market growth | 3%/yr | data | Europe dosing-pump market |
| Firms | 3 | **set parameter** | Tuomas |
| Markets | 1 | **set parameter** | Tuomas: one market for now |
| Share per firm | 5% | **set parameter** | Vireon is about 2-9% by region |
| Fixed cost | EUR 11.87M a month | **set parameter** | gives a 10% operating margin; Vireon's opex is not in the data |
| Starting utilisation | 60% | calibrated | 60% gives tariff pass-through 0.91, matching Vireon's 2025 behaviour (about 12% surcharge on about 13 pp extra duty, roughly 0.9); 80% gave only 0.30 |
| Starting market access | 0.9 | **set parameter** | leaves room for access to grow |
| Price of capacity | 6 months of unit cost per unit a month | **set parameter** | capacity worth about a third of annual revenue |
| R&D intensity | 3% of revenue | **set parameter** | typical for industrial machinery |
| Access elasticity to customer base | 0.3 | **set parameter** | no B2B estimate found |
| Starting cash | 3 months of revenue | **set parameter** | |
| Interest rate | 3%/yr | **set parameter** | |
| Discount rate | 8%/yr | **set parameter** | Tuomas, arbitrary start |
| Wildcard cap | 12 months of revenue (about EUR 345M) | **set parameter** | Tuomas, 2026-11-29 (was 0.25 months); every wildcard still needs a named cause |
| Preview horizon | 120 months | **set parameter** | covers capacity payback and the start of R&D payback |
| DM list prices for cost, fixed cost, customer base, access | EUR 4.1M, 2.45M, 3.2M per 1%; access k = EUR 60M | **set parameter** | midpoints of the DM spec ranges; capacity and R&D prices are derived, not set |
| DM odds | d20 check: DC 10 to 30, modifier +4 plus 5 points per logit of the stock score (the default); the older logistic curve has band cuts -1 / 0 / +1 and 1 logit per difficulty step; coverage counted up to 4x | **set parameter** | `sim/data/dm_params.json` and DM spec section 10; to be fitted to base rates |
| DM outcomes | partial delivers 50%, failure keeps 10% of the budget as value | **set parameter** | DM spec section 10 |

## Limitations

- **Static price game.** Dynamic pricing motives, such as building share or deterring entry, come only from LLM moves.
- **Identical firms, one market.** Differences between firms appear only through scenarios. Tariffs that hit some firms and not others need several markets or firm-specific tariffs, and the code supports both.
- **Set parameters drive levels.** Fixed cost, utilisation, access and the price of capacity set absolute profits and how attractive investment looks. They do not affect whether the mechanics work. Testing results with each value halved and doubled is the honest check.
- **The strategy layer is not calibrated.** The DM's odds are defaults until fitted to base rates, and the scenarios themselves can at best be checked by replaying historical cases, such as Vireon's 2025 tariff shocks.
- **Move costs depend on the flow.** In the DM flow code prices them from the list prices above. In the legacy flow, still the default, the evaluator LLM sets investment amounts and only the cash gate checks them.

## Sources

- [Fish, Gonczarowski & Shorrer: LLM pricing agents collude](https://arxiv.org/html/2404.00806v5)
- [Strategic AI in Cournot Markets](https://arxiv.org/html/2601.17263v1)
- [Ericson & Pakes 1995: dynamic oligopoly framework](https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html)
- [Besanko, Doraszelski, Lu & Satterthwaite 2010: lumpy capacity, soft cap in Bertrand](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf)
- [Besanko & Doraszelski 2004: capacity dynamics and price competition](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/Rand-35-2004.pdf)
- [Kreps & Scheinkman 1983: capacity then price competition](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html)
- [Berry 1994: discrete-choice demand estimation](https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html)
- [Fajgelbaum et al.: 2018 US tariffs, CES import demand](https://www.nber.org/papers/w25638.pdf)
- [Doraszelski & Judd: Pakes-McGuire quality ladder](https://www.nber.org/papers/t0304.pdf)
- [Doraszelski & Markovich 2007: awareness and consideration sets](https://www.kellogg.northwestern.edu/faculty/markovich/advRand38-2007.pdf)
- [Hall, Mairesse & Mohnen 2010: returns to R&D](https://nber.org/system/files/working_papers/w15622/w15622.pdf)
- [Green & Porter 1984: collusion under imperfect monitoring](https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information)
- [Dosi, Fagiolo & Roventini 2008: build lags in agent-based models](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- Full reviews: [archive/research/Partial equilibrium model for firm sim.md](archive/research/Partial%20equilibrium%20model%20for%20firm%20sim.md) (earlier Cournot recommendation, kept for its calibration review) and [research/Firm stock variables for price sim.md](research/Firm%20stock%20variables%20for%20price%20sim.md)
