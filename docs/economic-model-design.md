# Economic model design: choices, assumptions and literature

Snapshot of the live doc (https://claude.ai/artifact/XdY3n4ZesSUwHTUaRt5nMP), 2026-11-28.

## Brief

This is the economics behind the simulation backend: each modelling decision, why it was made, and the literature it rests on. The code-level spec is [technical-spec.md](technical-spec.md). The research reports in [research/](research/) hold the full literature reviews.

The model rests on five decisions:

1. **Prices are solved, not chosen by LLMs.** Each month, a standard oligopoly price game is solved in code. LLMs act only on the strategy layer that shifts the game's inputs.
2. **Firms compete on price with differentiated products** (Bertrand-Nash), using CES demand with an outside option. Elasticity is calibrated to Vireon's 31.6% equipment margin.
3. **Six inputs per firm, x_i, are the only channel from strategy to market outcomes.** Each one enters the demand or profit equation in a distinct place.
4. **Three stocks carry the past into the future:** capacity, knowledge and customer base, plus a cash ledger. They give investments a cost today and a payoff later.
5. **Uncertainty enters through scenarios.** An LLM writes possible futures, an LLM maps each one onto the inputs, and a trained decision model weighs them.

## Two layers: prices in code, strategy in LLMs

Prices come from a Nash equilibrium computed in code each month. LLMs never set prices; they change the inputs the equilibrium is computed from.

- **Why not let LLMs set prices:** LLM agents that set prices in repeated games collude. GPT-4 agents in a repeated logit-Bertrand market reached supracompetitive prices, close to monopoly under some prompts ([Fish, Gonczarowski & Shorrer](https://arxiv.org/html/2404.00806v5)). LLM pairs in Cournot markets produced about half the Nash output ([Strategic AI in Cournot Markets](https://arxiv.org/html/2601.17263v1)). A solved equilibrium removes that artefact, so price outcomes follow from costs and demand, not from prompt wording.
- **Why this split works economically:** prices adjust fast and can be modelled as a static game each period. Investments, entry and alliances are slow and lumpy, and they shift the game's primitives. Dynamic oligopoly models use the same split: a static price game each period plus state variables that firms invest in ([Ericson & Pakes 1995](https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html); [Besanko, Doraszelski, Lu & Satterthwaite 2010](https://www.kellogg.northwestern.edu/faculty/satterthwaite/research/LumpyCapacityDynamics_OR2010.pdf)).
- **What the LLMs add:** the space of possible strategic moves is open-ended (a partnership, a lobbying push, a recall), and no dynamic equilibrium over that space can be computed. LLMs propose moves and imagine consequences. The economics stays in the equations they feed.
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
| sigma calibrated to the margin | With s = 5% and a soft capacity cost, matching the 31.6% margin gives sigma = 4.16. That is close to the ~3 from the earlier spec, which ignored capacity costs | Taking sigma from the literature: published estimates for equipment vary too widely to pin it down |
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
| Capacity | 1 month after payment (close to immediate) | 10%/yr | lit: build lag as in Dosi et al. (2008); depreciation as for equipment |
| Knowledge (R&D) | 18 months, with a random success factor (mean 1, sd 0.3) | 15%/yr | lit: R&D pays off after 1 to 2.5 years ([Hall, Mairesse & Mohnen 2010](https://nber.org/system/files/working_papers/w15622/w15622.pdf)) |
| Customer base | None: built by units sold each month | 17%/yr churn | lit and data: Vireon renewals fell from 94% to 84% |

The outlay is paid as one-off money next month, and the stock grows when the pipeline item arrives. Every month the stocks are mapped to x again, so the payoff reaches prices automatically.

**The long-run preview.** For each scenario, the code runs the market forward 36 months with no LLM calls, once with the scenario and once without. It reports the difference in each firm's discounted profit. This lets the decision model see both the cost and the later benefit of an investment. Results from the calibrated base state:

| Scenario effect on firm F1 | Next-month profit change | 36-month discounted profit change |
| --- | --- | --- |
| Marginal cost -2%, permanent | +EUR 0.39M | +EUR 14.4M (rivals -0.16M each) |
| Invest EUR 20M in capacity | -EUR 20M | -EUR 8.8M (rivals -0.9M each) |
| Invest EUR 20M in R&D | -EUR 20M | -EUR 18.6M (most of the payoff comes after month 36) |

**Open choice:** the 18-month R&D lag comes from the literature, but in a 12- to 36-month run it makes R&D close to useless. It is a set parameter (`knowledge_lag_rounds`). Shortening it to around 6 months would make R&D a live strategic option in the demo, at the cost of realism. The preview also ignores value beyond 36 months; adding a terminal value for the stocks is a possible later step.

## Strategy layer economics

Each month, every firm proposes one free-text move. A game-master LLM writes 3 to 6 joint outcomes. An evaluator LLM maps each outcome onto x, the stocks, one-off money or exogenous variables. The decision model gives each outcome a probability, and one outcome is sampled and applied.

- **Why scenarios rather than applying moves directly:** a move's result depends on rivals' moves, on execution and on outside events. Several discrete futures with probabilities is how scenario planning represents that, and it gives the decision model a clear job: weighting outcomes.
- **Sample or expected value:** sampling one scenario keeps outcomes discrete and lets runs diverge, as real histories do. The expected value (EV) smooths everything into an average and suits continuous effects only. Sampling is the default.
- **Information:** firms see prices, shares, market size and last month's moves of all firms, plus their own private state. They do not see rivals' current moves, costs or cash. Limiting what rivals can observe makes tacit collusion harder to sustain ([Green & Porter 1984](https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information)).
- **Objective:** firms maximise profit discounted at 8% a year. This is a set parameter, and the value is arbitrary.
- **The wildcard is a residual, not a source of profit:** it may carry only money with a named, concrete cause, such as a fine, a settlement, a one-off fee or a subsidy. The code rejects wildcard effects with no stated cause or with luck words such as "windfall" or "pays off", and caps each one at a quarter of a month's revenue (EUR 7.2M). Scenarios where money makes up over half the effect are flagged.

**How a move's cost should be set (open issue).** Today the evaluator LLM states investment amounts, and code checks them only against cash. A possible fix is a separate cost-evaluator LLM. It would price each proposed move before scenarios are written, and the firm would not price its own move, which reduces gaming.

Can a good prompt make those estimates accurate? Only partly. LLMs are poor at producing numbers from nothing, but good at scaling from anchors. A prompt with a reference price list taken from the data would give consistent orders of magnitude. For example: capacity at EUR 6M per unit a month, R&D at 3% of revenue as the normal level, a sales office at a set annual cost. Accuracy against reality can be checked only against case data, but for the simulation consistency matters more than accuracy. The same move should cost about the same every time, and costs should scale sensibly. A cheaper first step, with no extra LLM call, is to give the current evaluator that price list and require every capacity or R&D build-up to go through priced investments rather than free multipliers. The evaluator prompt now enforces that rule.

## Calibration and set parameters

The base state is 3 identical firms, each a copy of Vireon's equipment business, in one market. Values from the data or literature are calibrated. The rows marked **set parameter** are our choices: they are not in the data, and they can be changed in `sim-backend/sim/config.py`.

| Parameter | Value | Status | Basis |
| --- | --- | --- | --- |
| Equipment revenue per firm | EUR 28.82M a month | data | Vireon pumps and separators, Dec 2025 to Nov 2026 |
| Equipment gross margin | 31.6% | data | same |
| Service gross profit | EUR 7.15M a month | data | Vireon lifecycle service line |
| Elasticity sigma | 4.16 | calibrated | chosen so the Nash margin equals 31.6% |
| Capacity curve kappa, rho | 1.0, 10 | lit | Besanko et al. (2010) |
| Capacity depreciation | 10%/yr | lit | equipment depreciation |
| Knowledge depreciation, lag | 15%/yr, 18 months | lit | Hall, Mairesse & Mohnen (2010) |
| Knowledge elasticity | 0.04 on cost, 0.04 on appeal | lit | 0.08 R&D output elasticity, split between the two |
| Customer churn | 17%/yr | lit + data | Vireon renewal decline (no peer-reviewed B2B churn rate found) |
| Market growth | 3%/yr | data | Europe dosing-pump market |
| Firms | 3 | **set parameter** | Tuomas |
| Markets | 1 | **set parameter** | Tuomas: one market for now |
| Share per firm | 5% | **set parameter** | Vireon is about 2-9% by region |
| Fixed cost | EUR 11.87M a month | **set parameter** | gives a 10% operating margin; Vireon's opex is not in the data |
| Starting utilisation | 80% | **set parameter** | typical spare capacity for made-to-order plants |
| Starting market access | 0.9 | **set parameter** | leaves room for access to grow |
| Price of capacity | 6 months of unit cost per unit a month | **set parameter** | capacity worth about a third of annual revenue |
| R&D intensity | 3% of revenue | **set parameter** | typical for industrial machinery |
| Access elasticity to customer base | 0.3 | **set parameter** | no B2B estimate found |
| Starting cash | 3 months of revenue | **set parameter** | |
| Interest rate | 3%/yr | **set parameter** | |
| Discount rate | 8%/yr | **set parameter** | Tuomas, arbitrary start |
| Wildcard cap | 0.25 months of revenue | **set parameter** | keeps one-off money small |
| Preview horizon | 36 months | **set parameter** | covers capacity payback and the start of R&D payback |

## Limitations

- **Static price game.** Dynamic pricing motives, such as building share or deterring entry, come only from LLM moves.
- **Identical firms, one market.** Differences between firms appear only through scenarios. Tariffs that hit some firms and not others need several markets or firm-specific tariffs, and the code supports both.
- **Set parameters drive levels.** Fixed cost, utilisation, access and the price of capacity set absolute profits and how attractive investment looks. They do not affect whether the mechanics work. Testing results with each value halved and doubled is the honest check.
- **The strategy layer is not calibrated.** At best it can be checked by replaying historical cases, such as Vireon's 2025 tariff shocks.
- **Move costs come from an LLM.** See the strategy-layer section.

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
- Full reviews: [research/Partial equilibrium model for firm sim.md](research/Partial%20equilibrium%20model%20for%20firm%20sim.md) and [research/Firm stock variables for price sim.md](research/Firm%20stock%20variables%20for%20price%20sim.md)
