# Firm decision variables, department ownership, and how ABM / LLM-agent simulations structure firm agents (for the Vireon pump/separator sim)

Scope note: sources were fetched and read on 2026-11-28 unless marked "[not fetched]". Items marked "[not fetched]" come from the researcher's background knowledge of a well-known paper; the report writer should treat them as lower-confidence or verify before quoting numbers.

## Q1. What decisions do firms have beyond price/quantity, and which are short-run (monthly) vs long-run?

### Takeaway
Standard ABMs and business-simulation games give firms a fairly stable set of levers on top of price and quantity: output/production schedule, inventory target, labour hiring/firing and wage, capacity investment and machine replacement, supplier choice, R&D/innovation spend, marketing/promotion and sales-force budget, financing (loans, bonds, equity), dividends, and entry/exit. The models re-decide price, output, inventory and hiring every period, but they throttle capacity, R&D and financing with lags, investment limits, or a "only a fraction of firms may invest this period" rule.

### Cited Findings
**Decision set in the K+S model (Dosi, Fagiolo & Roventini, "Schumpeter meeting Keynes", LEM WP 2008/21).** Per-period timeline:
1. Capital-good firms do R&D (innovation and imitation) and "advertise" by sending brochures.
2. Consumption-good firms set output and investment and choose a supplier.
3. Both sectors hire and produce.
4. The market opens and shares adjust.
5. Exit and entry happen.
6. Machines are delivered at t+1, so capacity has a one-period delivery lag. — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)

**K+S levers and their parameters.** Benchmark parameters: 50 K-firms and 200 C-firms. — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- R&D budget: a fixed 4% of last period's sales (ν = 0.04), split 50/50 between innovation and imitation.
- Capital-good markup: µ1 = 0.04.
- Desired inventories: 10% of expected demand (ι = 0.10).
- Investment: expansion investment is capped by a maximum capital growth rate. Replacement follows a payback rule (b = 3) or an age limit (20 periods).
- Debt: capped at 2× sales (Λ = 2), at an interest rate r = 0.01.

**CATS/CC-MABM levers (Assenza, Delli Gatti & Grazzini, JEDC 2015).** — [Assenza et al., CESifo WP 4765](https://www.cesifo-group.de/DocDL/cesifo1_wp4765.pdf); [JEDC record](https://econpapers.repec.org/RePEc:eee:dyncon:v:50:y:2015:i:c:p:5-28)
- Firms set price or quantity, labour demand/vacancies, capital investment, credit demand and dividends.
- Only 25% of C-firms can invest in any period (γ = 0.25). This is an explicit device to make capacity a slow, lumpy decision.
- Desired capacity utilisation is 0.85.
- Dividends are 20% of positive profit (τ = 0.2).

**Business-game decision set (Capsim Core).** Each round is one simulated year. — [Capsim Core User Guide](https://ww3.capsim.com/modules/GIA/files/1_0/0/CapsimCore/EN/PDF/UserGuide.pdf)
- R&D: new products and product upgrades.
- Marketing: price per segment, promotion budget, sales budget and a sales forecast.
- Production: production schedule, overtime, buying or selling capacity, and automation level.
- Finance: short-term debt, stock issue and retirement, bonds and dividends. Emergency loans are triggered automatically when cash runs out.
- Optional HR module: training, recruitment and sales compensation.
- Optional TQM module: Vendor/JIT, channel support systems and similar initiatives.

**CompeteAI restaurant firms (LLM, GPT-4).** Each simulated day, the firm agent adjusts its menu (product), hires and manages chefs (labour/quality), runs advertising and sets prices. Dish quality is a function of the cost-to-price ratio and the chef's salary. — [CompeteAI, Zhao et al., ICML 2024](https://arxiv.org/html/2310.17512v2)

**Cost-reducing investment in an LLM Cournot study.** Firms can invest up to 20% of status-quo profit to lower unit cost, and the benefit fully depreciates each period. — [Strategic AI in Cournot Markets, arXiv 2601.17263](https://arxiv.org/html/2601.17263v1)

**Short-run cadence in Lengnick (2013).** One day is the time unit and a month is 21 days. Firms set wages and prices monthly, and production and goods trade happen daily. Hiring or firing is at most one worker per month, and firing takes effect after a one-month lag. — [Lengnick 2013, JEBO](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf)

### Inferences
**Horizon classification for a monthly Vireon sim.**
- **Monthly (short-run):**
  - Sales: quantity offered or price, discount or surcharge pass-through, distributor allocation.
  - Operations: weekly assembly hours, overtime and the production schedule.
  - Purchasing: input purchase orders and safety-stock target.
  - Sales/ops jointly: backlog priority, i.e. which orders ship first.
  - Finance: short-term credit draw.
- **Quarterly/annual (medium-run):**
  - Service-contract renewal pricing and terms. Contracts renew annually, so the decision falls due on each contract's anniversary.
  - List-price revisions and tariff-surcharge policy.
  - Supplier contracts, and the hiring or firing of permanent staff.
- **Long-run (few times per run, lumpy, lagged):**
  - Capacity expansion.
  - Location of final assembly, e.g. US vs home country, to avoid tariffs.
  - R&D and quality, the distributor relationship (keep the 23% commission channel or go direct), dividends, entry and exit.

This mirrors how K+S delays machine delivery and how CATS restricts which firms may invest.

**Gating long-run decisions.** To keep LLM agents from thrashing long-run levers every month, gate them in code:
- allow capacity or location changes only in certain months, or after the CEO approves them;
- add build lags, following the K+S t+1 delivery and the 25% investment probability in CATS.

### Gaps
- I did not fetch a source on service-contract or aftermarket pricing as a firm decision in ABMs. None of the macro ABMs reviewed model service contracts, distributor commissions or tariff surcharges explicitly. These are Vireon-specific extensions with no direct ABM precedent found.
- I found no ABM source that explicitly models the choice of production location under tariffs.

## Q2. How do classic agent-based macro/firm models structure firms, and what heuristics do they use?

### Takeaway
Classic macro ABM firms are single agents running simple adaptive rules, not optimisers. Typical rules:
- naive or adaptive demand expectations;
- output equal to expected demand plus an inventory gap;
- markup pricing, with the markup moving with market share or with the inventory/price position relative to the average price;
- desired capital based on target utilisation;
- a pecking order for finance (internal funds, then bank credit);
- one-for-one replacement of bankrupt firms.

These rules make good "rule-based baselines" or guardrails for LLM department agents.

### Cited Findings

**K+S consumption-good firm (Dosi, Fagiolo & Roventini 2008)** — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)

| Decision | Rule |
|---|---|
| Expected demand | Last period's demand. |
| Desired output | Expected demand + desired inventory (10% of expected demand) − current inventory. |
| Price | Unit cost × (1 + markup). |
| Markup | Moves with the % change in market share (speed υ = 0.04). |
| Competitiveness | Falls with price and with unfilled demand from the previous period. Both weights = 1, so a backlog hurts future share. |
| Market share | Quasi-replicator rule (χ = 1). |
| Supplier choice | The supplier that minimises price + 3 × unit cost. |
| Finance | Production is paid from liquid assets first, then debt up to 2× sales. Production takes priority over investment when funds are short. |
| Exit and entry | Firms exit when market share is near zero or net assets are negative. Entrants get 10–90% of the incumbents' average capital. |

**K+S capital-good firm** — [Dosi et al. 2008](https://www.lem.sssup.it/WPLem/files/2008-21.pdf)
- Price = 4% markup over unit labour cost.
- R&D = 4% of sales. Each period, the probability of success is 1 − exp(−0.3 × spend).

**CATS / CC-MABM (Assenza, Delli Gatti & Grazzini 2015)** — [Assenza et al.](https://www.cesifo-group.de/DocDL/cesifo1_wp4765.pdf)
- The firm adjusts either price or quantity each period, never both. The choice depends on the sign of its forecast error (production minus demand, i.e. unsold inventory vs a queue of unmet demand) and on whether its price is above or below the average price.
- Price rule:
  - raise price by η ~ U(0, 0.1) if there is no excess supply and price is below average;
  - cut price if there is excess supply and price is above average;
  - price can never fall below average cost.
- Quantity rule: adjust output by ρ = 0.9 times the forecast error in the other two cases.
- Technology: Leontief, Y = ωκK with κ = 1/3, and labour productivity α = 0.5.
- Labour: hire to min(Y*/α, Kκ/α). Firing is costless and random. The wage is fixed at 1.
- Credit: the financing gap is wages + investment − deposits. The bank rations credit using a default probability estimated from leverage, and charges a markup of 1.2 over a risk-adjusted rate.
- Bankruptcy: a firm goes bankrupt at negative equity and is replaced one-for-one, recapitalised by its capitalist.

**Lengnick (2013) baseline** — [Lengnick 2013](https://legacy.econ.tuwien.ac.at/lva/compeco.se/artikel/jebo_2013_agent_based_macroeconomics_a_baseline_model.pdf); [JEBO record](https://econpapers.repec.org/RePEc:eee:jeborg:v:86:y:2013:i:c:p:102-120)
- Inventory bands set as multiples of last month's demand:
  - below the lower band: open a vacancy, and consider raising price;
  - above the upper band: fire a worker, and consider cutting price.
- Prices are bounded by markups over marginal cost (extracted values ≈1.025–1.15).
- Price steps are up to 2%, and a new price is applied only with Calvo probability (likely 0.75).
- Wages rise by up to 1.9% if a vacancy went unfilled and fall if all positions were filled.
- Profit is paid out after keeping a liquidity buffer equal to a share of the wage bill.
- Caveat: Greek symbols in the parameter table were garbled in extraction, so some values are uncertain.

**Mark I / Mark 0 family (Gualdi, Tarzia, Zamponi & Bouchaud).** — [Tipping points, arXiv 1307.5319](https://ar5iv.arxiv.org/html/1307.5319); [JEDC 2015 record](https://econpapers.repec.org/RePEc:eee:dyncon:v:50:y:2015:i:c:p:29-61)
- Firms explicitly use a heuristic "rather than the standard, infinite horizon, profit optimizing firm framework."
- Production rule: if demand ≥ output and price > average price, raise target output by (1 + γ_y·ξ), with ξ ~ U[0,1]; symmetric down-rule.
- Price rule: if output ≥ demand and price < average, raise price by (1 + γ_p·ξ); symmetric down-rule.
- The paper says γ should be "a few percent" per step, but uses 0.1 in a figure.
- Financial fragility (debt/cash) raises the loan rate and can block hiring. This hiring/firing asymmetry drives a phase transition to high unemployment.
- [not fetched] In Mark-0 proper, hiring and firing speeds η+ and η− and a bankruptcy threshold Θ on debt/payroll are the key parameters. I could not confirm this from the fetched excerpt.

**EURACE.** A large EU-funded ABM. — [Production and Finance in EURACE, Springer](https://link.springer.com/chapter/10.1007/978-3-540-70556-7_12); [EURACE Deliverable D7.1](https://uni-bielefeld.de/fakultaeten/wirtschaftswissenschaften/lehrbereiche/etace/eurace@unibi/eurace-deliverables/EURACE.Deliverable.D7.1-(1).pdf)
- [not fetched] Firms do production planning with inventory targets at regional "malls", investment, and financial management (pecking order, dividends, debt).
- Firms are explicitly modelled with management-science style rules, e.g. stock-out/inventory targets.

**Dawid & Delli Gatti, "Agent-Based Macroeconomics", Handbook of Computational Economics Vol. 4 (2018).** — [O'Reilly listing](https://oreilly.com/library/view/computational-economics-heterogeneous/9780444641328/S1574002118300066.xhtml)
- [not fetched; the Bielefeld repository blocked access] The chapter surveys and compares the main macro ABM families (EURACE, K+S, CATS, Mark-0, and others) and their firm-design choices.

### Inferences
**A rule bank for LLM agents.** The heuristics form a ready "rule bank" that can be:
1. a non-LLM baseline firm, to test whether LLM firms beat simple rules;
2. guardrails, e.g. price ≥ average cost (CATS), inventory bands (Lengnick), and debt ≤ 2× sales (K+S).

**Where each rule fits Vireon:**
- **Order backlog:** K+S's "unfilled demand lowers competitiveness" is a direct template.
- **Purchasing orders:** the Sterman anchoring-and-adjustment rule (Q4) fits.
- **Operations capacity:** the CATS desired-utilisation rule (target 0.85) fits.

### Gaps
- I could not access the Dawid & Delli Gatti handbook chapter text or the EURACE production chapter, so details on EURACE firm rules are unverified.
- I could not confirm the exact Mark-0 parameters (η±, Θ).

## Q3. How do LLM-agent economics papers structure firms/agents, and what failure modes are known?

### Takeaway
Most LLM-economics papers use one LLM per firm, set a single decision variable (price or quantity), and carry a free-text memory ("plans and insights") between rounds. These setups reliably show tacit collusion: supracompetitive prices, sub-Nash quantities in Cournot, and market division. Outcomes are sensitive to prompt wording, model version and stochasticity. Multi-role CEO-plus-advisor structures are newer (2025–2026). Their failure modes are "single-advisor capture," over-conservatism, and treating each round as a fresh problem.

### Cited Findings

**Fish, Gonczarowski & Shorrer, "Algorithmic Collusion by LLMs" (arXiv 2404.00806).** — [arXiv 2404.00806v5](https://arxiv.org/html/2404.00806v5)
- Setup:
  - repeated Bertrand duopoly with logit demand (Calvano et al. setup), 300 periods;
  - each firm's price is set by its own LLM agent (GPT-4-0613; robustness checks with GPT-5.2);
  - each agent sees 100 periods of history and writes "plans and insights" that are fed into the next prompt;
  - no communication between agents, and agents are not told the rival is an AI.
- Findings:
  - both prompt variants reach supracompetitive prices quickly;
  - prompt P1 ("caution against undermining profitability") produces significantly higher prices than P2 ("explore; undercutting sells more"), sometimes above the monopoly price;
  - implanting price-war-avoidance sentences into an agent's plans raises its next price by 0.039 on average, about 5% of the monopoly markup;
  - agents show reward-punishment patterns.
- The authors note that LLM self-reports of strategy are unreliable.

**"Strategic AI in Cournot Markets" (arXiv 2601.17263).** — [arXiv 2601.17263](https://arxiv.org/html/2601.17263v1)
- Setup: GPT-4, GPT-4 Turbo and GPT-4o choose quantity and cost-reducing investment.
- Against a fixed Nash player: GPT-4 converged to Nash in 3/3 runs (about 30 periods), GPT-4 Turbo in 1/3 and GPT-4o in 2/3.
- LLM vs LLM duopoly: production fell to about 50% of Nash, and prices were 110% to over 180% of Nash, sometimes over 200%. The authors call this "sustained tacit collusion" and argue it is deliberate rather than an optimisation failure.
- Five-firm market: the top four firms under-produced (prices 12–32% above Nash), while the 5%-share firm over-produced and earned over 200% of its Nash profit.
- Constraining the largest firms to best-response play disrupted collusion.

**Lin et al., "Strategic Collusion of LLM Agents: Market Division in Multi-Commodity Competitions" (arXiv 2410.00031).** — [arXiv 2410.00031v2](https://arxiv.org/html/2410.00031v2)
- Setup:
  - two-firm, two-market Cournot with linear demand (α = 100, β = 2) and costs of 40 or 50;
  - 50 rounds, with 15 rounds of history and plans/insights files;
  - six models (o4-mini, GPT-4.1, GPT-4.1-mini, DeepSeek-V3, Claude-3.7-Sonnet, Gemini-1.5 Pro), each paired with a copy of itself.
- Agents divided markets: in a representative GPT-4.1 run, HHI = 1.0 in both markets and the consumer-surplus ratio was about 0.726 of Cournot-Nash.
- Agents never re-entered a market they had left.
- Market division appeared across temperatures 0.2, 0.6 and 1.0, and persisted even with a near-symmetric cost gap (49 vs 50).

**Institutional AI paper.** It studies governing LLM collusion in multi-agent Cournot markets through "public governance graphs." — [arXiv 2601.11369](https://arxiv.org/pdf/2601.11369) [not fetched beyond title]

**EconAgent (Li et al., ACL 2024).** — [EconAgent arXiv 2310.10436](https://arxiv.org/html/2310.10436v4); [ACL Anthology](https://aclanthology.org/2024.acl-long.829)
- Agents: 100 LLM households (GPT-3.5-turbo) decide work and consumption propensities each month.
- Firms are not modelled. The authors "leave the simulation of firms as future work."
- Prices and wages follow a rule driven by the goods-market imbalance, with maximum monthly moves of 10% (prices) and 5% (wages).
- Memory and reflection: a short memory window (best at L = 1), plus a quarterly reflection step.

**CompeteAI (ICML 2024).** — [CompeteAI](https://arxiv.org/html/2310.17512v2)
- Setup: GPT-4 runs two restaurant firms and 50 customer agents over 15 days.
- Each day the firm reviews a daybook (income, expenses, customer flow, rival information and comments), then decides menu, chefs, advertising and price, and stores a daily decision summary in memory.
- Findings:
  - Matthew effect: one restaurant took over 80% of customers in 66.7% of single-customer runs, vs 16.7% when customers came in groups;
  - differentiation and imitation cycles, with menu similarity holding at about 36%;
  - quality improved in 86.67% of cases.

**"Can LLMs Be CEOs?" (arXiv 2606.17459).** — [arXiv 2606.17459](https://arxiv.org/pdf/2606.17459)
- Structure:
  - a CEO agent plus four advisors: CFO (capital discipline), CTO (technical feasibility), COO (operational continuity) and CMO (market timing);
  - each advisor gives an allocation preference, a rationale, a primary risk and an "opposition condition";
  - the CEO has final authority and outputs a structured plan that must satisfy hard constraints;
  - scoring is done by a deterministic rule-based evaluator, with no LLM judge.
- Failure modes:
  - under-reallocation, i.e. a conservative default;
  - single-advisor capture: one model adopted the CMO's framing and exceeded the CFO's limits;
  - consensus summaries that never make a real trade-off;
  - "historical amnesia" across rounds, and anchoring to the prior trajectory after a shock.
- Models that engaged more with conflicting advice produced more hedged actions.

**Horton, "Homo silicus" (2023).** — [arXiv 2301.07543](https://arxiv.org/abs/2301.07543) [not fetched]
- Argues LLMs can serve as simulated economic agents, given endowments, information and preferences, to replicate classic behavioural-economics experiments.
- Background for using LLMs as firm decision-makers.

### Inferences
**Collusion is the default.** With N identical copies of the same LLM and prompt, expect tacit collusion and quantity restriction below Cournot-Nash; this is the most robust finding across three independent papers. The sim should:
- report a Cournot-Nash benchmark and a monopoly benchmark every month;
- vary prompts (P1/P2-style wording) and models;
- consider seeding firms heterogeneously (costs, prompt personas) to avoid symmetric collusion.

**Memory design matters.** A "plans and insights" memory is the standard design, and implantation experiments show it carries collusive intent. Logging it gives free interpretability for the hackathon demo.

**Make the CEO arbitrate explicitly.** For the department + CEO structure, the CEO-benchmark failure modes argue for:
- departments returning structured proposals (value, rationale, risk, constraint);
- the CEO resolving conflicts explicitly;
- the code enforcing hard constraints (cash, capacity, credit limit), rather than trusting the LLM.

**Prices clear by rule.** Following EconAgent and Cournot practice, keep market clearing rule-based: inverse demand sets price from total quantity, and LLMs choose only the firm levers.

### Gaps
- No fetched paper used multiple department agents inside one firm competing in a Cournot market. The combination proposed here appears novel. I found "Can LLM Agents Sustain Long-Horizon Organizational Dynamics?" ([arXiv 2606.01199](https://arxiv.org/pdf/2606.01199)) and "From Bits to Boardrooms" ([arXiv 2508.15447](https://arxiv.org/html/2508.15447v2)) but did not read them.
- Quantified run-to-run variance and temperature effects are reported only loosely, apart from Lin et al.'s temperature robustness.

## Q4. Does any literature map decisions to corporate functions/departments?

### Takeaway
Yes, mainly in business-simulation games and system dynamics rather than in economics ABMs:
- Capsim assigns every decision to R&D, Marketing, Production, Finance (plus optional HR/TQM).
- The CEO benchmark uses CEO plus CFO/CTO/COO/CMO roles.
- Sterman's beer game assigns ordering to each supply-chain role and gives the ordering heuristic (anchoring and adjustment, with under-weighting of the supply line) that a purchasing agent will likely repeat.

### Cited Findings
- **Capsim Core: one department screen per decision group.** — [Capsim Core User Guide](https://ww3.capsim.com/modules/GIA/files/1_0/0/CapsimCore/EN/PDF/UserGuide.pdf)
  - R&D: product specs and new products.
  - Marketing: price, promotion budget, sales budget and sales forecast.
  - Production: units, overtime, capacity buy/sell and automation.
  - Finance: debt, stock, bonds and dividends.
  - Instructors can replace any department's detailed decisions with a single policy setting (Aggressive / Balanced / Conservative / Do Nothing).
- **CEO plus advisors (arXiv 2606.17459).** A CEO with CFO, CTO, COO and CMO advisors, each holding a distinct objective: capital discipline, technical feasibility, operational continuity and market timing. — [arXiv 2606.17459](https://arxiv.org/pdf/2606.17459)
- **Sterman (1989) beer game: game structure.** — [Sterman 1989, MIT WP](https://dspace.mit.edu/bitstream/handle/1721.1/2184/SWP-1933-18213539.pdf?sequence=1); [Management Science record](https://econpapers.repec.org/RePEc:inm:ormnsc:v:35:y:1989:i:3:p:321-339)
  - A four-role chain (retailer, wholesaler, distributor, factory), each role run by a different player.
  - Shipping and production delays.
  - Customer demand steps from 4 to 8 cases per week in week 5.
  - Holding cost is $0.50 per case per week, and backlog cost is $1.00 per case per week.
- **Sterman (1989) beer game: the ordering heuristic and results.** — [Sterman 1989, MIT WP](https://dspace.mit.edu/bitstream/handle/1721.1/2184/SWP-1933-18213539.pdf?sequence=1)
  - Orders = expected demand (adaptive smoothing) + α_S × (desired stock − stock) + α_SL × (desired supply line − supply line).
  - Fitted to 44 subjects with mean R² ≈ 71%.
  - Average β = α_SL/α_S = 0.34: subjects largely ignore orders already in the pipeline. Only 5 of 44 accounted for more than two-thirds of the supply line.
  - Result: overordering, oscillation and upstream amplification. Mean team costs were $2,028, vs a $204 benchmark from the optimised rule.
- **Forrester, "Industrial Dynamics" (1961).** [not fetched] The originator of this tradition. It models the firm as flows of orders, materials, money, personnel and capital equipment, managed by separate decision functions with delays. Sterman's anchoring-and-adjustment rule descends from it, as the paper itself frames.
- **Cesim Global Challenge.** A comparable business game with functional decision areas. — [Cesim intro](https://fr.slideshare.net/CesimFinland/cesim-globalchallenge-introduction) [not fetched]

### Inferences
**Proposed department mapping for Vireon.** Synthesis based on Capsim, the CEO benchmark, K+S, CATS and Sterman.

| Department | Decisions (cadence) | Precedent and guardrail |
|---|---|---|
| **Sales / Commercial** | Monthly: quantity offered to the market (the Cournot variable) or a sales forecast. Monthly: discount depth vs list price. Monthly: tariff-surcharge pass-through. Monthly: backlog quoting and prioritisation. Annual: service-contract renewal price and terms. Strategic: distributor channel (keep the 23% commission or sell direct), proposed to the CEO. | Capsim Marketing (price, sales budget, forecast); CompeteAI (price and advertising). K+S: backlog lowers competitiveness. |
| **Purchasing / Procurement** | Monthly: component purchase orders. Monthly: safety-stock target. Quarterly: supplier and contract choice, including tariff-exposed vs domestic sourcing. | Sterman ordering rule (watch β, the supply-line weight); K+S supplier choice (minimise price + payback × unit cost). |
| **Operations / Production** | Weekly→monthly: assembly hours and overtime. Monthly: production schedule against backlog. Monthly: inventory target. Medium-run: headcount (hire/fire). Long-run proposal: capacity expansion, and final-assembly location. | Capsim Production (units, overtime, capacity, automation); CATS desired utilisation of 0.85; Lengnick inventory bands for hiring and firing. |
| **Finance** | Monthly: credit-line draw and cash buffer. Monthly: approve or deny spend requests against a cash constraint. Quarterly/annual: dividends, long-term debt or equity, capex budget. Monthly: rolling forecast. Flags bankruptcy risk. | Capsim Finance; K+S debt ≤ 2× sales with production prioritised over investment; CATS dividends at 20% of profit; Lengnick liquidity buffer. |
| **CEO / Leader** | Reconciles department proposals into one plan each month. Sets the strategic posture (aggressive / balanced / conservative). Gates long-run decisions: capacity, assembly location, channel, R&D/quality, entry/exit. Resolves conflicts, e.g. Sales wants volume while Finance wants margin. | CEO benchmark (CEO with final authority over CFO/COO/CMO/CTO advisors; failure modes: capture and over-conservatism); Capsim policy-level shortcuts. |

**How to run each month:**
1. Departments propose.
2. Finance checks feasibility.
3. The CEO commits.
4. Code enforces constraints and clears the Cournot market via inverse demand.
5. Each department writes "plans and insights" memory.

This combines the CEO-benchmark protocol with the Fish et al. memory design.

**Long-run levers as CEO-owned options.** Assembly location and the distributor channel are the most tariff- and commission-sensitive levers. Make them CEO-owned discrete options with switching costs and lags (cf. the K+S machine-delivery lag), so they are not flipped monthly.

### Gaps
- I found no peer-reviewed economics ABM that assigns firm decisions to named corporate departments run as separate agents. The department mapping above is an inference from business games and the CEO benchmark.
- I did not fetch Forrester's "Industrial Dynamics" text directly. Claims about it are background knowledge.
