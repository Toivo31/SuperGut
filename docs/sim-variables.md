# Simulation variables and how they affect each other

**In brief.** This is the one-page map of the simulation's state. Every value below was checked against the code on main (2026-11-28) and read from a freshly initialised sim. Defaults and their sources for every setting are in [config-reference.md](config-reference.md).

- **Each month, code solves prices** from five inputs per firm, called x: marginal cost, appeal, capacity, market access and fixed cost. Two more terms feed in: a wildcard money term, and a few **global exogenous variables** per market (tariff, input-cost index, FX, market size and growth, interest rate).
- **Four stocks carry the past forward:** capacity, knowledge, customer base and cash. The stocks set the base value of x. Scenario effects then add permanent modifiers on top: `x = x(stocks) × mul + add`.
- **Tariffs hit unit cost.** `tariff_pct` is set per firm and per market, and it multiplies the firm's unit cost by `(1 + tariff/100)`.
  - **The default is 0% for every firm.** There is no built-in 20% tariff.
  - All three firms are identical EU (Vireon-type) producers selling into one market, so a tariff event hits all of them.
  - A tariff changes only through four routes: a configured starting value, a manual shock, an outside event from the pool (with the DM dynamics on), or a legacy-flow scenario effect.
- **What can change things:** firm moves (through scenarios, the DM and the decision model), outside events from the pool, manual shocks from a person, and the time laws (decay, churn, lags, growth). The calibration mode fits a few price-layer parameters to the case data, but it **does not** change the sim's defaults.

## 1. How they affect each other

```mermaid
flowchart LR
  subgraph EXO[Global exogenous, per market]
    T[tariff_pct per firm]
    ICI[input_cost_index]
    FX[fx_usd_per_eur x fx_exposure]
    E[expenditure E, grows by growth_pct_yr]
    IR[interest_rate_pct_yr]
  end
  subgraph STOCKS[Firm stocks]
    K[capacity]
    R[knowledge]
    B[customer base]
    CASH[cash]
  end
  subgraph X[Firm inputs x]
    MC[marginal cost]
    AP[appeal]
    CAP[capacity input]
    ACC[market access]
    FC[fixed cost]
    W[wildcard money]
  end
  R --> MC
  R --> AP
  K --> CAP
  B --> ACC
  B --> W
  CASH -->|interest| W
  IR --> W
  MC --> UC[unit cost c]
  T --> UC
  ICI --> UC
  FX --> UC
  AP --> WT[demand weight w = appeal x access]
  ACC --> WT
  UC --> NASH[Bertrand-Nash solver]
  WT --> NASH
  CAP --> NASH
  E --> NASH
  NASH --> P[prices, shares, quantities, utilisation]
  P --> PROF[profit = gross - fixed + other income + wildcard]
  FC --> PROF
  W --> PROF
  PROF --> CASH
  P -->|units sold| B
  MOVES[firm moves -> scenarios -> decision model] -->|effects| X
  MOVES -->|investments| STOCKS
  EVENTS[event pool / manual shocks] --> EXO
  EVENTS --> X
```

| Driver | Moves | How |
| --- | --- | --- |
| Tariff, input-cost index, FX | Unit cost c | `c = mc × input_cost_index × (1 + tariff/100) × (fx/fx0)^fx_exposure` |
| Knowledge stock | Marginal cost, appeal | `mc = c0 × (R/R0)^-0.08`, `appeal = (R/R0)^0.08` |
| Customer base | Market access, service income | `access = 0.9 × (B/B0)^0.3`, capped at 1; service income = 0.0056 × B per month |
| Capacity stock | Cost near full use | Variable cost `c q (1 + κ/(ρ+1) u^ρ)`, u = q/K, κ = 1, ρ = 10: almost flat below about 80% use |
| Appeal × access | Demand weight w | CES share `s_i = w_i p_i^(1-σ) / (A0 + Σ w_j p_j^(1-σ))`, `q = s E / p` |
| Market expenditure E | Volumes | Grows 3%/yr, compounded monthly |
| Prices and quantities | Profit, customer base, utilisation | Units sold each month add to the customer base; profit goes to cash |
| Cash and interest rate | Wildcard | Interest = rate/12 × cash, positive cash only |
| Utilisation, share growth | Event odds | A plant above 90% use doubles the odds of a disruption; share growth raises the odds of an anti-dumping petition |

**Size check, from the base state.** The base price is 1.463 at a 5% share and 60% utilisation. A +10 pp tariff on one firm raises its price to 1.595 (+9.1%, pass-through about 0.91). Its share falls to 4.1% and its gross profit from EUR 9.11M to 7.39M a month, while the two rivals gain a little. With +10 pp on all three firms, each price is 1.596 and each gross profit EUR 7.52M. With +25 pp on all three, each price is 1.807 and each gross profit EUR 5.78M.

## 2. Global exogenous variables (one set per market, `markets[]` in the config)

| Variable | Meaning, units | Default | Source | Affects | What can change it |
| --- | --- | --- | --- | --- | --- |
| `tariff_pct` | Ad valorem duty per firm, in % of unit cost | **0 for every firm** | Config: set `markets[0].tariff_pct = {"F1": 15}` | Unit cost of that firm in that market | Manual shock (`set`, `add` or `mul`, per firm or all firms, optional duration); event pool `tariff_regime` (all firms) and `ad_petition` → duty (one firm); a legacy-flow scenario effect. Floored at 0 |
| `input_cost_index` | Multiplier on every firm's unit cost | 1.0 | Neutral start | Unit cost of all firms | Manual shock; legacy-flow scenario |
| `fx_usd_per_eur` | Exchange rate | 1.16 | ECB, Nov 2026 | Unit cost, only for firms with `fx_exposure ≠ 0` | Manual shock; legacy-flow scenario |
| `fx_exposure` | Elasticity of a firm's cost to FX | **0 for every firm** (FX does nothing by default) | Config only | How strongly FX moves cost | Config only |
| `expenditure` | Market spending per month, EUR M | 576.4 (calibrated so that each firm has a 5% share of EUR 28.82M revenue) | Calibration | Volumes of all firms | Grows every month by `growth_pct_yr`; manual shock; legacy-flow scenario |
| `growth_pct_yr` | Market growth, %/yr | 3.0 | Data: European dosing-pump market | Expenditure path | Manual shock; legacy-flow scenario |
| `outside_option_weight` (A0) | Weight of "buy elsewhere or not at all" | 6.33 (calibrated so that the outside option holds 85% of spending) | Calibration | All shares; a joint price rise loses buyers to it | Legacy-flow scenario only |
| `interest_rate_pct_yr` | Interest on positive cash, %/yr | 3.0 | Set parameter | Wildcard income | Manual shock; legacy-flow scenario |

Market-wide variables are one record per market, whatever `firm_id` a shock names. A shock with a duration (in rounds) is reversed when it ends. This works for exogenous targets only.

## 3. Firm inputs x (per firm and market)

| Input | Meaning, units | Base value | Set by | Affects | What can change it |
| --- | --- | --- | --- | --- | --- |
| `marginal_cost` | Unit cost at normal use, before tariff and indices (base = 1.0) | 1.0 | Knowledge stock (elasticity 0.08) | Unit cost, hence price | R&D (knowledge); scenario or DM-funded effect (12-month lag in the DM); supply disruption (+5 to 15% for 1 to 6 months); manual firm shock |
| `appeal` | Buyers' preference at equal prices | 1.0 | Knowledge stock (elasticity 0.08) | Demand weight | R&D; scenario or DM effect (12-month lag); manual shock |
| `capacity` | Output per month at normal cost, in units | 32.84 (q0 = 19.70 at 60% use) | Capacity stock | Cost curve near full use | Investment (1-month lag); DM-funded; supply disruption (−10 to 40%, temporary); manual shock |
| `market_access` | Share of buyers who can buy from the firm, 0 to 1 | 0.9 | Customer base (elasticity 0.3), capped at 1 | Demand weight | Customer base; DM-funded (k = EUR 60M log rule, 3-month lag); scenario; manual shock |
| `fixed_cost` | Monthly overhead, EUR M | 11.87 | Set to give a 10% operating margin | Profit only, not prices | Scenario or DM effect (12-month lag); manual shock |
| `wildcard` | One-off money with a named cause, EUR M | 0 | One-offs only (since 2026-11-29; service income about 7.2 and interest on cash are booked as `other_income` in profit) | Profit only | Named one-offs, capped at 12 months of revenue (about EUR 345M); manual shock |

Multiplicative effects on one input in one round are clipped together to 0.5× to 2×. With the DM on, unfunded scenario lines are small: a lucky side consequence of a firm's own move at most +2%, a bad one at most −5%, and a hit from another firm's colliding move at most 5% (10% only under `dm.external_rule: free`).

## 4. Stocks (per firm)

| Stock | Units | Start | Law per month | Feeds | Changed by |
| --- | --- | --- | --- | --- | --- |
| Capacity K | Units per month | 32.84 | Decays 10%/yr; base maintenance keeps it level; investment arrives 1 month after payment at EUR 6M per unit of monthly capacity (6 months of unit cost) | Capacity input | `invest_capacity`, DM-funded capacity, disruption |
| Knowledge R | EUR M of R&D | 97.9 | Decays 15%/yr; base R&D (3% of revenue, EUR 1.32M a month) keeps it level; investment arrives after 12 months with a lognormal success factor (sd 0.3) | Marginal cost and appeal | `invest_knowledge`, DM-funded appeal or cost |
| Customer base B | Customers | 1,279 | `B' = B × (1 − churn) + units sold`, with churn 17%/yr | Access, service income | Sales; `customer_base` effects; DM-funded (EUR 3.2M per +1%) |
| Cash | EUR M | 131.7 (3 months of total revenue) | `cash' = cash + profit`, where profit includes the wildcard and one-offs; no borrowing; it may go negative | Interest; the DM's headroom (cash minus 1 month of operating cost) and the cap on move budgets | Profit, investment outlays, move budgets |

## 5. Prices and market outputs (solved each month, not state)

| Output | Meaning | Base value | Where it shows |
| --- | --- | --- | --- |
| Price p | Bertrand-Nash price; nobody, LLMs included, sets it | 1.463 | `timeseries` |
| Share s, quantity q | CES share of market spending; units | 5%, 19.70 | `timeseries` |
| Utilisation u | q / K | 60% | `timeseries`; raises disruption odds above 90% |
| Gross profit | Revenue minus variable cost | EUR 9.11M | `timeseries` |
| Profit | Gross profit − fixed cost + other income (service, interest) + wildcard (one-offs) | about EUR 4.7M (9.11 − 11.87 + 7.16 service + 0.33 interest) | `timeseries`, then cash |
| NPV | Profit discounted at 8%/yr (`strategy.discount_rate_yr`) | | `manifest.final_npv`; impact previews over 120 months |

Calibrated constants: σ = 3.32 (from the 31.6% equipment margin), c0 = 1.0, appeal0 = 1.0, access0 = 0.9, R0 = 97.9, B0 = 1,279, F0 = 11.87, service rate 0.0056. Each run records them in `manifest.calibration` and `calibration.json`.

## 6. Moves, the DM and its rulebook

The path from a move to an effect:

1. A firm (LLM or human) writes a free-text move with a budget.
2. The DM rates the move's difficulty class (DC: routine 10, standard 15, hard 20, very hard 25, near impossible 30).
3. Code rolls a d20 + modifier against the DC: success, success at a cost, partial or failure (the live setup, `dm.outcome_source: d20`).
4. The narrator writes 4 scenarios around those outcomes: one quiet, one with an outside or rival driver, at least one tail event. They differ only in consequences.
5. Code prices what the move delivers at list price, plus capped side and interaction effects.
6. The decision model gives each scenario a probability, and code samples one.
7. The chosen scenario's effects enter x or the stocks through the lags above.

In `dm.outcome_source: scenarios` mode (the code default without `configs/dm_dynamics.json`) there is no roll: the DC sets how many scenarios show each move working, and the pick decides the outcome.

| Variable | Default | Where set | Role |
| --- | --- | --- | --- |
| List prices | +1% capacity about EUR 2.0M; +1% appeal about EUR 13M via R&D; −1% marginal cost 4.1M; −1% fixed cost 2.45M; +1% customer base 3.2M; access k = 60M | `dm.list_price`, engine stock laws ([dm-yardstick.md](dm-yardstick.md)) | Converts a budget into an allotment |
| d20 check | Modifier +4, plus 5 points per logit of ln(max(coverage, 1)) + stock terms; meet the DC = success; miss by 1-2 = success at a cost; 3-4 = partial; 5+ = failure | `sim/data/dm_params.json` (`dc_table`, `base_modifier`, `points_per_logit`, margins) | The odds of the roll (in `scenarios` mode: the scenario mix) and the stakes, kept in `ratings.json` |
| Payout | Partial delivers 0.5 of the allotment; failure delivers 0.1 of the budget; overruns are lognormal (plant) or Pareto (novel) | `dm.*` in `config.py` | Money is conserved on average |
| Rater multiplier | Menu 0.33× to 3×, bounded to ± ln 3 (narrower once a move type has 3 precedents), with a joint cap of 1.5 logits | `dm_params.json` | Moves the list price |
| Precedent book | Half-life 24 months, top 4 shown, 10% blind re-pricing, 24 anchor moves | `dm_params.json`, `sim/data/reference_moves.csv` | Consistency across rounds |
| No roll | Budget under EUR 0.5M, or a hold move | `dm.no_roll_threshold_eur_m` | Skips the check |

## 7. Outside-event pool (with `dm.dynamics.events`; code draws them, the LLM only narrates)

| Event | Fires when | Effect | Key numbers (label) |
| --- | --- | --- | --- |
| `tariff_regime` | Monthly Markov chain over +0, +10 and +25 pp above the configured tariff | `tariff_pct` add on **all firms** | From the base level: 2% a month to +10 pp, 0.5% to +25 pp (D). Odds of a change are doubled during uncertainty, and odds of a hike are doubled for 6 months after retaliation |
| `uncertainty` | 2.8% a month; persists 71% a month | Doubles the tariff-change odds | Bloom 2009 (S) |
| `ad_petition` | 0.3% a month per firm, with odds × 1.33 per 0.2 of 12-month share growth | 50% chance of a duty of +10 to 30 pp on **that firm**, 9 months later | Petition odds (S, transferred); duty range and lag (D) |
| `supply_disruption` | 0.75% a month per firm, with odds doubled above 90% use | Capacity −10 to 40% and marginal cost +5 to 15% for 1 to 6 months, then reversed | Sized from Hendricks & Singhal (D) |
| `retaliation` | 10% chance after a US hike, 3 months later | Doubles the odds of a further US hike for 6 months | Furceri et al. (U); lag (S) |

Labels: S sourced, S-dir sourced direction only, U unverified lead, D design value. To add an event or retune one, see [demo-live-hookup.md](demo-live-hookup.md) section 7. Each run logs every draw in `export/events.json`.

## 8. Who can change what

| Source | Exogenous | x inputs | Stocks | Money |
| --- | --- | --- | --- | --- |
| Firm move → DM → chosen scenario | No (outside lines cannot target exogenous variables) | Funded lines (lagged), side lines (+2% / −5%) and collision lines (5%) | Through funded capacity, appeal or cost, and customer base | The budget is paid next month |
| Legacy flow (DM off) → evaluator → chosen scenario | Yes (all exogenous targets) | Yes, clipped to 0.5× to 2× | `invest_*`, `customer_base` | Wildcard |
| Event pool | Tariff (all firms, or one firm via an AD duty) | Capacity and cost (disruption) | No | No |
| Manual shock (`ctl.py shock`, `POST /shocks`) | `tariff_pct`, `input_cost_index`, `fx_usd_per_eur`, `interest_rate_pct_yr`, `growth_pct_yr`, `expenditure`; unlimited; optional duration | Labelled firm-input shocks, permanent | No | Wildcard (keeps its cap) |
| Decision model | No | `x_override` (ignored with the DM on) | No | No |
| Calibration mode (`calibrate.py`) | Fits σ, utilisation, rival cost and others to the case data, and writes them to its own output folder | Never applied automatically. To use them, run with `--config runs/calibration/<ts>/calibrated_overlay.json` (σ and utilisation) | | |
| Time laws | Expenditure growth; shocks with a duration expire | Scheduled DM changes arrive | Decay, churn, pipelines arrive | Interest |
