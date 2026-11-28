# Anchor Vireon's clones in capacity-constrained Cournot

The simulation should use **linear-demand Cournot with capacity committed in advance**, the Kreps-Scheinkman reading of Cournot. Each firm chooses how many orders to book each month. Price clears from inverse demand. Orders the firm cannot ship right away go into a backlog. This fits made-to-order machinery, where booms show up mainly as longer backlogs and delivery times, and prices move only modestly and with a lag.

Demand should not be fixed. The demand intercept should move with an activity index (industrial production) and a lagged interest-rate or user-cost term. Tariffs and FX should enter as cost shifters, and the model's demand curvature then determines how much of them reaches the buyer.

The numbers fit together cleanly. In symmetric Cournot the margin satisfies Lerner = 1/(Nε). A 30% margin with N = 4 therefore implies a market elasticity of about **0.83**, which sits inside the 0.5–1.2 range the literature suggests for derived capital-equipment demand. The same calibration implies **80% tariff pass-through**. It also makes a sharp, testable prediction for a tariff shock: prices rise, volumes fall, and revenue stays roughly flat while margins compress.

The biggest risk is behavioural, not economic. Three independent studies find that LLM firms in repeated Cournot games collude tacitly, and identical copies of one prompt make this more likely. The model must therefore report a Cournot-Nash benchmark every month. The economics layer should be calibrated in closed form, and an LLM tuner should then adjust only a handful of named behavioural knobs.

## Cournot with capacity commitment fits a backlog-driven machinery market

Cournot is the right working assumption, but for a specific reason. Kreps and Scheinkman show that when firms first commit quantities or capacity and then compete on price once those quantities are known, the unique outcome is Cournot. In their words, "oligopoly solutions depend on both the strategic variables and the game form" ([Kreps & Scheinkman 1983](https://ideas.repec.org/a/rje/bellje/v14y1983iautumnp326-337.html)). That timing describes a pump and separator maker: capacity and production slots are committed months ahead, while prices are quoted against them.

The alternatives fare worse. Homogeneous Bertrand predicts **zero margins for any N ≥ 2**, which contradicts the 30% gross margin. Bertrand-Edgeworth with capacity limits is realistic, but its mixed-strategy price dispersion is awkward both for LLM agents and for calibration. Supply-function equilibrium nests Cournot and Bertrand. It becomes Cournot-like when marginal cost is steep, firms are few and demand is uncertain ([Klemperer & Meyer 1989](https://www.nuffield.ox.ac.uk/economics/Papers/Abstracts/MeyerSupplyFunction.html)), which is reassuring for Cournot but too heavy to build in a hackathon.

There is one robustness caveat. With other rationing rules, capacity-then-price games tend to come out more competitive than Cournot ([Davidson & Deneckere 1986](https://ideas.repec.org/a/rje/randje/v17y1986iautumnp404-415.html)). Treat Cournot as the benchmark conduct, not as a law of nature.

**Firms should set quantity, not price.** Zarnowitz's NBER work on US machinery shows that in high-backlog industries the adjustment runs through unfilled orders and delivery periods rather than price. Price responses are positive but modest, and lag by roughly **1.5–3.5 months** ([Zarnowitz 1973](https://www.nber.org/chapters/c3554.pdf)). Fed research on capital goods models producers as smoothing production against a target delivery lag, with the backlog as the buffer and overtime raising costs ([Nalewaik & Pinto 2012](https://www.federalreserve.gov/pubs/feds/2012/201230/index.html)).

So the Cournot variable is **orders booked**, a choice owned by the firm. The market price is set by a rule in code. Shipments are limited by capacity. This keeps the LLMs away from a price-setting game they are known to collude in. It also gives the "price is sticky, lead time stretches" behaviour seen in the data at no extra cost.

A per-deal tender layer would fit project-based separator sales better. In it, each firm bids per project, winning is a logit function of relative bid, and a full order book raises the bid. Treat this as a version-2 extension, because no empirical study of pump tenders was found to calibrate it.

Repeating the game monthly creates two dynamic problems.

The first is instability. Naive simultaneous best responses under linear demand oscillate forever at N = 3 and diverge for **N ≥ 4** ([Cánovas, Puu & Ruiz Marín](https://core.ac.uk/download/60417149.pdf)). Partial adjustment, q_t = q_{t−1} + α(BR − q_{t−1}), is stable when **α < 4/(N+1)**, which is 0.8 for N = 4. It also mimics the lagged adjustment Zarnowitz measured.

The second is collusion. With monthly discounting near 0.99, the folk theorem makes almost any collusive path an equilibrium. LLM evidence confirms the danger: LLM-versus-LLM Cournot duopolies produced about **50% of Nash output**, with prices sometimes **over 200% of Nash** ([Strategic AI in Cournot Markets](https://arxiv.org/html/2601.17263v1)). Same-model LLM pairs split markets between themselves across six models and three temperatures ([Lin et al.](https://arxiv.org/html/2410.00031v2)).

Two design choices help. Under a Green-Porter information structure, agents see only the aggregate price and their own sales, not rivals' quantities, which makes collusion harder to sustain ([Green & Porter 1984](https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information)). The model should also print a monthly collusion index, Φ = (π − π^Cournot)/(π^monopoly − π^Cournot).

## Demand moves with activity and rates; tariffs and FX shift cost

Investment theory points to two demand shifters for capital equipment.

The first is customer activity, the accelerator. Edgerton identifies machinery demand shocks from booms in customer-sector output prices, and finds a machinery supply elasticity of about 5, so demand shocks mostly move quantities ([Edgerton 2011](https://www.federalreserve.gov/pubs/feds/2011/201103/index.html)).

The second is the user cost of capital. Its long-run elasticity is "not very far from one", but it responds only to changes that are large and persistent ([Caballero survey](https://economics.mit.edu/sites/default/files/publications/Aggregate%20Investment.pdf)). Tax-driven cuts in user cost do raise equipment investment, by 10–17% a year under US bonus depreciation ([Zwick & Mahon via NBER](https://www.nber.org/digest/mar16/when-temporary-tax-incentives-work-and-which-firms)).

With 12 training months, neither elasticity can be estimated credibly. Fix them from the literature instead: activity elasticity η_Y ≈ 1, and user-cost elasticity η_r ≈ 0.5–1 on a 6-month lag. Census M3 nondefense capital-goods orders are a public cross-check on the activity signal ([FRED UNDENO](https://fred.stlouisfed.org/series/UNDENO)).

**Linear inverse demand is the right functional form.** It always gives a unique, stable equilibrium and closed-form solutions. Pass-through of a cost shock common to all firms is N/(N+1), so 0.8 at N = 4 ([Weyl & Fabinger](https://www.ftc.gov/system/files/attachments/bureau-economics-seminar-series-calendar-archive/1209pass-through.pdf); [Muehlegger & Sweeney](https://conference.nber.org/conf_papers/f102562/f102562.pdf)).

Constant-elasticity demand is the alternative. It requires Nε > 1, its markup ignores demand shifters, and its pass-through exceeds 100%: at the Nε ≈ 3.3 implied by the margin, about 1.43. Logit demand is a price-setting (Bertrand) model, and its market-size and outside-option parameters cannot be identified from 24 points ([Berry 1994](https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html)).

The curvature choice is substantive, not cosmetic. It alone decides whether a tariff is partly absorbed by the firm or amplified into the price. That is why it belongs on the assumptions list.

Empirically, the 2018 US tariffs reached duty-inclusive import prices almost in full, and quantities responded in the month of implementation ([Fajgelbaum et al.](https://www.nber.org/papers/w25638.pdf); [Amiti, Redding & Weinstein](https://www.aeaweb.org/doi/10.1257/jep.33.4.187)). Linear Cournot's 80% is somewhat below that full pass-through. The two training shocks are the place to check which curvature the data favour.

FX behaves differently. Conditional on a price change, exchange-rate pass-through into US import prices is about **25%** for dollar-priced goods ([Gopinath, Itskhoki & Rigobon](https://www.nber.org/papers/w13432)). This argues for the partial-adjustment guard, which slows the model's otherwise instant FX pass-through.

The distributor commission enters as an ad valorem wedge. If the distributor keeps 23% of list price, the firm's first-order condition becomes 0.77·(P + qP′) = c. That is equivalent to an effective cost of c/0.77, so every tariff or FX cost shock is grossed up by about 30% in list-price terms.

Demand noise should be an AR(1) shock in logs on the intercept, revealed to agents only after the fact. Persistent orders are the norm for capital goods: weak orders signal further weakness ([Nalewaik & Pinto](https://www.federalreserve.gov/pubs/feds/2012/201230/index.html)). This keeps agents facing real uncertainty.

The tariff-end probability from prediction markets belongs in timing, not in the level of demand. Importers front-ran the 2018–19 tariffs between announcement and implementation ([Cavallo et al.](https://www.nber.org/papers/w26396)). A front-loading term is worth wiring in, but switch it off by default, since 12 months cannot identify its strength.

## Four agents own the levers; code owns the market

Agent-based and business-game models give firms a stable menu of choices:

- **Every period:** output, inventory, hiring, overtime.
- **Throttled by lags or gates:** capacity investment, R&D, financing, dividends, entry and exit.

The K+S model delivers machines one period late ([Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)). CATS lets only 25% of firms invest in any period ([Assenza et al.](https://www.cesifo-group.de/DocDL/cesifo1_wp4765.pdf)). Capsim splits decisions across R&D, Marketing, Production and Finance screens ([Capsim guide](https://ww3.capsim.com/modules/GIA/files/1_0/0/CapsimCore/EN/PDF/UserGuide.pdf)). A recent CEO benchmark puts a CEO with final authority above CFO, COO, CMO and CTO advisors. It documents three failure modes: "single-advisor capture", over-conservatism, and amnesia across rounds ([Can LLMs Be CEOs?](https://arxiv.org/pdf/2606.17459)).

No economics paper runs several department agents inside one Cournot firm, so this design is new and should be presented as such.

The lean version for a hackathon has **four agents**:

- **Sales** proposes the Cournot quantity (orders to book) and a demand forecast.
- **Operations** sets overtime and proposes capacity changes. Purchasing is folded in.
- **Finance** checks cash and credit and proposes dividends.
- **CEO** reconciles the proposals into one committed plan and gates the slow, lumpy levers.

Each department returns a structured proposal with a value, a rationale and a risk. Code enforces hard constraints and clears the market, rather than trusting any LLM to respect them. Each agent keeps a "plans and insights" memory, following [Fish et al.](https://arxiv.org/html/2404.00806v5). Their implantation experiments show this memory carries strategic intent, which makes it the demo's built-in interpretability log.

Classic heuristic rules make useful guardrails and a non-LLM baseline firm:

- prices never below average cost (CATS);
- debt at most 2× sales (K+S);
- Sterman's ordering rule, whose human subjects under-weighted the supply line (β ≈ 0.34) and over-ordered ([Sterman 1989](https://dspace.mit.edu/bitstream/handle/1721.1/2184/SWP-1933-18213539.pdf?sequence=1)).

**Symmetry is both the pitch and the weakness.** Modelling rivals as copies makes the internal data double as a model of competitors. It also keeps the equilibrium symmetric with closed-form benchmarks.

But identical agents running identical prompts are exactly the setup in which LLMs collude. Real US competitors also include domestic producers that pay no tariff. If rivals face no tariff, the shock is specific to Vireon: pass-through falls toward a fraction of the common-shock rate and Vireon loses share. If every rival pays the tariff, prices rise for everyone and Vireon keeps its share.

An optional exogenous non-tariffed fringe, a residual supply term added to Q, is the cheapest fix. The team should state openly that the base model assumes all rivals are tariffed.

## Calibrate the economics in closed form, then tune a few behaviours

### Fix the economics layer first

The literature's estimators assume hundreds to thousands of observations and cheap simulation runs: method of simulated moments, indirect inference, Bayesian/ABC and surrogates ([Fagiolo et al. 2017](https://www.lem.sssup.it/WPLem/files/2017-23.pdf); [Platt 2020](https://ar5iv.labs.arxiv.org/html/1902.05938)). Franke and Westerhoff fit 7 parameters to 9 moments using **6,866** daily observations ([Franke & Westerhoff](https://www.Uni-Bamberg.de/fileadmin/vwl-fiwi/Forschung/BERG/BERG78_Westerhoff.pdf)). Twelve months cannot support that.

The answer is to split calibration by cost. Pin down the economics layer analytically, the way merger simulations calibrate Cournot from margins ([antitrust package](https://stat.ethz.ch/CRAN/web/packages/antitrust/vignettes/Reference.html)). Then let the LLM tuner adjust behaviour only.

The recipe follows from the first-order condition. Let m be the contribution margin on net (after-commission) revenue. Then m = 1/(Nε), so ε = 1/(Nm), b = N·m·P₀/Q₀, a₀ = P₀(1 + Nm), and effective unit cost c̃ = c/0.77 = P₀(1 − m).

With N = 4 and m = 0.30, this gives ε ≈ 0.83, a₀ = 2.2P₀, b = 1.2P₀/Q₀ and c̃ = 0.70P₀. Here Q₀ is N times Vireon's monthly units, because Vireon holds a 1/N share by construction.

### Worked tariff example

Take a 15% tariff applied to the full unit cost in this calibration:

- **List price:** up about 8.4% (0.8 × 0.105P₀).
- **Volume:** down about 7%.
- **Net revenue:** almost unchanged, up 0.8%.
- **Gross margin:** down from 30% to about 26%.

That "flat revenue, squeezed margin" signature is a falsifiable prediction to test against the two training shocks.

### Pin down what "30% gross margin" means

The calibration hinges on one accounting question. If COGS contains fixed overhead, the economic margin is *above* 30%. If revenue is booked at list price and the 23% commission sits below gross profit, the true contribution margin could be **as low as ~7%**. In that case Nε ≈ 14 and the model is a near-competitive market, not an inelastic one.

Settle this with finance before anything else. The default assumption is that the 30% is measured on revenue net of commission.

### Two identification limits to accept

The margin alone cannot separate elasticity from conduct (Lerner = θ/ε). The model therefore *assumes* Cournot conduct, θ = 1/N, when calibrating.

This assumption also disciplines the LLMs. Any tacit collusion pushes simulated margins above the 30% target, and the moment distance penalises it.

Demand level and cost both shift revenue. They separate only once ε is pinned down. And two training shocks give roughly one degree of freedom on shock response, so the tuner must never write shock-specific clauses such as "when tariffs rise 10%, cut 3%".

### Tune behaviour against frozen moments

Freeze the moment list before tuning:

- mean revenue;
- mean margin;
- revenue change around each shock;
- margin change around each shock;
- win rate and loss-on-price share, if available;
- revenue volatility.

The tuner should follow the OPRO pattern, an LLM proposing edits scored by a loss ([Yang et al.](https://arxiv.org/abs/2309.03409)). Constrain it to **six or fewer named knobs**, capped at 5–10 rounds, with a penalty for drifting from the default prompt. Cross-validate internally by leaving one shock out: tune on shock 1, check on shock 2, then swap.

### Run enough seeds

LLM outputs vary by up to 15% across runs even at temperature 0 ([Atil et al.](https://arxiv.org/html/2408.04667v5)). Score each candidate on at least 3 seeds, and the frozen final model on 5–10. Accept an improvement only if it beats the seed-to-seed spread.

### Validate on the held-out shock

Validation should centre on the held-out tariff shock as a pre-registered natural experiment. Before running months 13–24, record the predicted direction and rough size of the response in revenue, margin, win rate and loss-on-price share. Then score how many directions the model gets right and the ratio of simulated to actual magnitude. Preregistration and anonymising the firm and dates are the main defences against LLM memorisation ([Anthis et al. 2025](https://arxiv.org/html/2504.02234v1); [Horton](https://arxiv.org/html/2301.07543v2)).

Score the 12 test months with MASE per series, where below 1 beats a naive last-value forecast ([Hyndman & Koehler 2006](https://www.doi.org/10.1016/J.IJFORECAST.2006.03.001)). Add directional accuracy, and use percentage-point errors for proportions. Run the model two ways:

- **free-running**, where errors compound;
- **one-step-ahead**, reset to actuals each month.

The strongest claim available is beating a "naive event" baseline that simply applies the average training-shock response to the third shock. With T = 12, differences under about 10–20% are noise. Report seed bands, not significance tests.

## The Ericson-Pakes plus logit alternative works best as a robustness check

The user forwarded an alternative design with three parts. It agrees with the research on structure, conflicts with the base case on demand and conduct, and partly conflicts on information.

### Where it agrees: fast moves, slow states, laws of motion

Separating fast actions from slow state variables, and giving those states laws of motion, is already in the base spec. Ericson and Pakes is the right theoretical reference for capacity, quality and entry dynamics ([Ericson & Pakes 1995](https://ideas.repec.org/a/oup/restud/v62y1995i1p53-82..html)). Macro ABMs implement the same split with delivery lags and investment gates ([Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf); [Assenza et al.](https://www.cesifo-group.de/DocDL/cesifo1_wp4765.pdf)).

The research and the alternative part ways on solving for the full Markov-perfect equilibrium. With a fixed N and 24 months, that is overkill. Borrow the framing instead: capacity, backlog and cash with explicit laws of motion. Quality and reputation can be added as gated version-2 states, with marketing and R&D as slow levers. For R&D, K+S uses 4% of sales as a default. Neither lever can be calibrated from 12 months of data, so both start fixed.

### Where it agrees: an outside good

The base case already has one. Linear market demand means a joint price rise shrinks Q at elasticity ε ≈ 0.83. The guardrail the alternative asks for is therefore met without logit.

### Where it conflicts: logit with Bertrand pricing

Logit demand with Bertrand pricing contradicts the team's homogeneous, symmetric-clone base case. Logit gives every firm its own demand shock, so it is a model of *differentiated* products. Applied to identical clones, it asserts that buyers see Vireon's copies as imperfect substitutes, and nothing in the notes supports that for one homogeneous pump.

The extra parameters are also hard to pin down. The model needs a market size and an outside share, both hard to observe and not identifiable from 24 points ([Berry 1994](https://ideas.repec.org/a/rje/randje/v25y1994isummerp242-262.html)).

The behavioural risk is larger still. The best-documented LLM collusion result comes from exactly this setup. GPT-4 agents in repeated logit Bertrand reached supracompetitive prices, close to monopoly under some prompts ([Fish et al.](https://arxiv.org/html/2404.00806v5)). And in backlog-heavy machinery, price is not the main short-run adjustment margin ([Zarnowitz 1973](https://www.nber.org/chapters/c3554.pdf)).

### Where it partly conflicts: what agents may see

Feeding agents only public data is right, and the base spec already hides rivals' costs. Showing rivals' prices and rough shares, however, is exactly the monitoring that sustains tacit collusion. Green-Porter's imperfect monitoring (aggregate price plus own sales only) makes collusion harder to sustain ([Green & Porter 1984](https://econometricsociety.org/publications/econometrica/1984/01/01/noncooperative-collusion-under-imperfect-price-information)). In a homogeneous market there is a single price anyway.

### Verdict: keep logit as a robustness variant

Keep **nested-logit Bertrand as a robustness variant, not the core**. It answers a fair question for judges: do the tariff and validation results survive if firms set prices on differentiated products?

The variant is cheap if it reuses the same data. Nest the EU clones together against an outside good of US-made pumps and deferral, as in the Armington evidence: σ ≈ 2.5 between foreign sources and ≈ 1.2 between imports and domestic goods ([Fajgelbaum et al.](https://www.nber.org/papers/w25638.pdf)). Calibrate the price coefficient from the same margin using the logit markup p − c = 1/(α(1 − s)) at s = 1/N. Report Φ against the logit-Bertrand Nash price.

If the two variants disagree on the held-out shock, the disagreement itself is the finding: the result depends on the strategic variable, which is Kreps and Scheinkman's original point.

## Recommended model spec

### Market and demand (all firms i = 1..N, month t)

```
Q_t  = Σ_i q_it                                   orders booked by all firms (units)
P_t  = a_t − b·Q_t                                 US list price, USD, delivered duty paid
a_t  = a_0 · (IP_t/IP_0)^ηY · (UC_{t−6}/UC_0)^(−ηr) · exp(u_t − σ²/(2(1−ρ²)))
u_t  = ρ·u_{t−1} + σ·ε_t,  ε_t ~ N(0,1)            unobserved by agents until month end
[optional] a_t ← a_t · (1 + γ_f · announced Δτ over next k months)   front-loading; γ_f = 0 by default
[optional] Q_t ← Σ_i q_it + F(P_t)                 non-tariffed fringe supply; off by default
```

### Firm cost, backlog and accounting

```
c_t   = c_EUR · e_t · (1 + τ_t) + f_t               unit cost at shipment, USD (tariff and FX applied when the unit ships)
B_it  = B_i,t−1 + q_it − S_it                       backlog, FIFO, each order locked at its booking price
S_it  = min(B_i,t−1 + q_it, K_it·(1 + o_it))        shipments capped by capacity plus overtime
NR_it = 0.77 · Σ (booked price of units shipped)    net revenue after the 23% commission
C_it  = c_t·S_it + (γ/2)·max(0, S_it − K_it)²       convex overtime cost
GM_it = (NR_it − C_it)/NR_it
K_i,t+4 = K_i,t+3 + ΔK_it                          capacity arrives 4 months later; |ΔK| ≤ 10% per quarter
Cash_i,t+1 = Cash_it + NR_it − C_it − F_i − φ·ΔK_it − Div_it ;  Debt ≤ 2 × trailing sales
```

### Guards, benchmarks and KPI mapping (computed by code)

```
q_it(executed) = q_i,t−1 + α·(q̂_it − q_i,t−1),  α = 0.5  (< 4/(N+1))
c̃_t^e = E_t[c_{t+lead}] / 0.77
q^C_t = (a_t^e − c̃_t^e)/((N+1)·b)                Cournot-Nash quantity
q^M_t = (a_t^e − c̃_t^e)/(2N·b)                   joint-monopoly quantity
Φ_t   = (π − π^C)/(π^M − π^C)                     collusion index
Lead time_it = B_it / S_it  (months)
Lost-on-price share_t = P_t / a_t                 under linear demand = uniform buyer valuations on [0, a_t]
Win rate_it = q_it / (a_t / (N·b))                 equal split of potential buyers; inference, check against data definition
```

### Calibration constants (defaults)

| Parameter | Value | Source |
|---|---|---|
| N | 4 | design choice |
| m (contribution margin, net revenue) | 0.30, pending the accounting check | Vireon data |
| ε at the observed point | 1/(Nm) ≈ 0.83 | closed form |
| a₀, b | 2.2P₀ and 1.2P₀/Q₀ | closed form from P₀, Q₀ |
| c̃ = c/0.77 | 0.70P₀ | closed form |
| η_Y, η_r | 1, and 0.75 on a 6-month lag | fixed from literature |
| ρ, σ | fitted to residuals of log orders; priors 0.6–0.8 and 5–15% | 12 training months |
| α | 0.5 | stability bound |
| γ | from the overtime premium | Vireon data |

### Decision variables per department

| Agent | Monthly decisions | Gated or slow decisions | Hard constraints in code |
|---|---|---|---|
| Sales | Order-intake target q̂_it (the Cournot variable); 3-month demand forecast | Distributor-channel proposal (v2) | q̂ ≥ 0; partial adjustment α |
| Operations | Overtime share o_it ∈ [0, 0.25]; shipment priority | Capacity change ΔK (4-month lag, ≤10% per quarter) | S ≤ K(1+o) |
| Finance | Credit draw; approve or veto spend | Dividends (quarterly); capex budget | Debt ≤ 2× sales; cash ≥ 0 |
| CEO | Commits the final plan; resolves conflicts; sets posture (aggressive / balanced / conservative) | Approves ΔK, dividends, channel, assembly location (v2) | Must output a plan that is valid against the schema |

### Exogenous shifters (public unless noted)

US industrial production, or a customer-sector index (IP_t); user cost or interest rate (UC_t, entering with a 6-month lag); US tariff rate τ_t and announced future changes; USD/EUR rate e_t; freight f_t; tariff-end probability π_t (optional, front-loading only); demand shock u_t (private, revealed after the month).

### Timing within month t

1. Code publishes exogenous data and announced tariffs, plus each firm's state packet: K, B, cash, last P, last aggregate Q, own P&L, q^C_t and q^M_t. Rivals' individual quantities are never shown.
2. Sales, Operations and Finance propose in parallel, as JSON with value, rationale and risk.
3. The CEO commits the plan.
4. Code applies the guards: bounds, partial adjustment and cash.
5. Code draws u_t, clears P_t, and books orders into the backlog.
6. Shipments go out: tariff and FX hit cost at shipment, and revenue is recognised at the locked booking price.
7. Code updates the accounts and the KPIs (revenue, margin, win rate, loss-on-price, lead time, Φ).
8. Each agent writes its plans-and-insights memory.

### Stated assumptions

| # | Assumption | Why it matters |
|---|---|---|
| A1 | One homogeneous good with a single US list price. | It rules out differentiation and per-deal bidding. |
| A2 | N symmetric clones with the same cost, capacity and prompt. Vireon's share is 1/N. | Internal data stand in for the rivals. |
| A3 | Conduct is Cournot (θ = 1/N) when calibrating. LLM deviations are measured with Φ. | The margin alone cannot separate conduct from elasticity. |
| A4 | Demand is linear, so pass-through is N/(N+1). | Curvature decides whether a tariff is absorbed or amplified. |
| A5 | The 23% commission is an ad valorem wedge, and the 30% margin is the contribution margin on net revenue. | Getting this wrong changes ε by a factor of about 4. |
| A6 | The tariff is ad valorem on the unit-cost base, paid at shipment, and hits all N firms. | A common shock gives N/(N+1) pass-through and no change in shares. |
| A7 | FX moves USD cost one-for-one. Short-run stickiness comes only from α. | The model's short-run FX pass-through is above the empirical ~25%. |
| A8 | Shifter elasticities are fixed from the literature, not estimated. | 12 months cannot identify them. |
| A9 | Capacity is fixed within a month. Adjustment happens through backlog and lead time first. | This is the Kreps-Scheinkman structure and matches Zarnowitz. |
| A10 | No entry or exit, no channel switching and no fringe in the base case. | These are the largest realism gaps, especially the absence of tariff-free US rivals. |
| A11 | Agents see aggregates only, never rivals' quantities. | This dampens tacit collusion (Green-Porter). |

## Conclusion

Under this calibration, the economics pins down the Nash benchmark almost completely, so agent behaviour is what remains to be explained. Once the margin, N and linear demand are fixed, the tariff response is close to fully determined: roughly +8% on price, −7% on volume, flat revenue and a 4-point margin squeeze. The scientific question is therefore whether the LLM firms stay near that Nash path or drift into collusion. Logging Φ every month turns that question into a measurable result rather than a hidden flaw.

Two cheap checks decide whether the pitch survives scrutiny. The first is what the 30% margin actually measures relative to the 23% commission, which can move the implied elasticity fourfold. The second is whether the two training shocks look like 80% pass-through with flat revenue. If they show near-full pass-through or share losses, the data are pointing to an untariffed fringe of US rivals. That would be the first assumption to relax, and it is also the honest limit of "rivals are copies of us".
