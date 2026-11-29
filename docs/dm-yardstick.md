# Where the yardstick prices come from

The yardstick (`sim-backend/sim/yardstick.py`, class `Yardstick`) gives the **list price**: what it costs, on average, to change one firm input by a given percentage. The DM uses it to compute coverage (budget ÷ list price), and from that the odds and the delivered effect. This page shows, for each input, the formula, every number in it and where each number comes from. All prices are at the starting state (identical firms calibrated to Vireon); they move as the firm's stocks change.

**Labels:** [data] Vireon dataset · [lit] published source · [calibrated] fitted inside the model · [set] a set parameter with no direct source.

**One rule ties them together:** wherever the engine already has a stock law (capacity, R&D knowledge), the list price is the exact inverse of that law. Buying an effect at list price and booking it through the engine gives exactly that effect back (spec criterion 1, tested in `tests/test_dm.py`). The rulebook and the engine cannot disagree.

## Summary

| Input | List price at start | How it is derived | Weakest link |
|---|---|---|---|
| Capacity | **EUR 1.97M per +1%** (EUR 19.7M per +10%) | engine capex law | capex of 6 months of unit cost [set]; Damodaran check gives EUR 1.77M |
| Appeal (via R&D, also cuts marginal cost) | **EUR 13.0M per +1%**, **EUR 224M per +10%** | inverse of the knowledge-stock law | elasticity 0.08 [calibrated]; the price scales roughly with 1/elasticity |
| Marginal cost (restructuring) | **EUR 4.1M per −1%** | 1.5–2.0 × the annual saving | grey-literature payback from two restructuring cases |
| Fixed cost | **EUR 2.45M per −1%** | 1.5–2.0 × the annual saving | same cases; fixed cost itself comes from a 10% margin assumption |
| Market access | **EUR 6.3M per +1 point** at 90% access, rising steeply toward 100% | Arkolakis cost form, scaled to Vireon's region budget | scale k [set], anchored on a budget proposal, not an outcome |
| Customer base | **EUR 3.2M per +1%** | valuation inferred | no sourced B2B acquisition cost: the least grounded price |

## Capacity: EUR 1.97M per +1%

`price = a × K × capex_per_unit × n_markets`

- K = 32.8 units of monthly capacity per firm. It comes from base output q0 = 19.7 units/month at the target utilisation of 0.60 [calibrated: 0.60 gives the ~0.9 tariff pass-through seen in Vireon's 2025 pump surcharge]. Output is 28.82 EUR M revenue a month [data] at the Nash price.
- capex_per_unit = 6 months of base unit cost (`stocks.capex_months_of_base_cost`) [set].
- So +1% = 0.328 units × 6 = **EUR 1.97M**; +10% = EUR 19.7M.
- Cross-check: Damodaran's machinery sales-to-capital ratio of 1.95 gives EUR 17.7M for +10% [lit, [Damodaran capex data](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/capex.html)].
- Lag: 1 month in the engine. The literature says about 24 months for a new line; this is open (tier 2 adds lumpy capacity with realistic lags).

## Appeal via R&D: EUR 13.0M per +1%, EUR 224M per +10%

Appeal follows the knowledge stock: `appeal = (R / R0)^e`, with e = 0.08. Raising appeal by a fraction a therefore needs the stock to grow by (1 + a)^(1/e) − 1:

`price = R × ((1 + a)^(1/e) − 1)`

- **R0 = EUR 97.9M**, the steady-state knowledge stock: R&D spend ÷ monthly depreciation.
  - R&D spend = 3% of total revenue (EUR 43.89M a month [data]) = EUR 1.317M a month [set: R&D intensity 3%, against Damodaran's 2.03% for machinery].
  - Depreciation is 15% a year [lit: the convention in Hall, Mairesse & Mohnen 2010; estimates run 20–35%], or 1.345% a month.
- **e = 0.08** [calibrated]. With the same 0.08 on marginal cost, the total 0.16 gives about a 20% a year private return on R&D, inside the 20–30% range of Hall, Mairesse & Mohnen 2010 ([NBER w15622](https://nber.org/system/files/working_papers/w15622/w15622.pdf)).
- **+1% appeal:** 1.01^12.5 = 1.132, so the stock must grow 13.2% → 0.132 × 97.9 = **EUR 13.0M**.
- **+10% appeal:** 1.1^12.5 = 3.29, so the stock must more than triple → 2.29 × 97.9 = **EUR 224M**.
- The same knowledge also cuts marginal cost by the same percentage, so this price buys both.
- Lag: 12 months [lit: 1–2.5 years, lower end]. The effect then decays at 15% a year.
- **Sensitivity:** the price depends steeply on e. At e = 0.12, +10% appeal costs about EUR 119M; at e = 0.05, about EUR 561M. This is the most consequential number in the rulebook.

## Marginal cost via restructuring: EUR 4.1M per −1%

`price = pct × 4.1` (`dm.list_price.marginal_cost_eur_m_per_pct`)

- Annual variable cost = 28.82 × (1 − 0.316) × 12 = EUR 237M [data: revenue and gross margin], so 1% saves **EUR 2.37M a year**.
- Restructuring programmes pay back in about 1.5–2 years [lit, grey: Sandvik 2024, Electrolux 2014], giving **EUR 3.5–4.7M** per −1%; the midpoint 4.1 is used.
- Lag 12 months (spec range 12–24).

## Fixed cost: EUR 2.45M per −1%

`price = pct × 2.45`

- Fixed cost = EUR 11.9M a month (EUR 142M a year). It comes from the gross profit minus a 10% operating margin [set: opex is not in the data].
- 1% saves EUR 1.42M a year; × 1.5–2.0 payback = **EUR 2.1–2.8M**, midpoint 2.45. Same restructuring sources.

## Market access: EUR 6.3M per +1 point at 90%

`price = k × ln((1 − n0) / (1 − n1)) × n_markets`, with k = EUR 60M

- The form is Arkolakis's (2010) market-penetration cost: each extra point of reach costs more as access approaches 100% [lit, [NBER w14214](https://www.nber.org/papers/w14214.pdf)].
- Start access n0 = 0.90 [set]. 0.90 → 0.91 costs 60 × ln(0.10/0.09) = **EUR 6.3M**.
- k is set so that one new region costs about Vireon's own spearhead budget of **EUR 6M a year** (sales 2.5, distributors and service 1.5, marketing 1.2, engineering 0.8) [data: `spearhead_budget.csv`, a budget proposal, not an observed outcome].
- Near full access the price explodes (0.98 → 0.99 costs EUR 41.6M), which keeps access from being bought to 100%.
- Lag 3 months.

## Customer base: EUR 3.2M per +1%

`price = pct × 3.2`

- +1% of the base is about 12.8 installed units. Each brings service income (EUR 7.15M a month over the whole base [data]), so about EUR 0.86M a year. It also raises market access (elasticity 0.3 [set]).
- No sourced B2B customer-acquisition cost was found, so EUR 3.2M is an inferred valuation [set]. **This is the least grounded price** and the first to replace if better data appears.
- Lag 1 month. The base churns at 17% a year [lit + data: Vireon renewals falling from 94% to 84%].

## What is not for sale

Prices, market size, growth and tariffs cannot be bought from a firm's budget. Prices come from the Bertrand-Nash solver, and the others are exogenous or set by the event pool.

## What changes the price during a run

- **Stocks:** capacity and appeal prices scale with the current capacity and knowledge stocks; the access price rises with current access.
- **Rater multiplier** (tier 1, `dm.dynamics.rater`): the rater (the decision model, or the LLM rater as fallback) can scale a move's price by a menu value from 0.33x to 3x. Code bounds it to a band (±ln 3 for new kinds of moves, ±ln 1.7 once 3 similar precedents exist; see `sim/precedents.py` and `sim/data/dm_params.json`).
- **Planned (tier 2):** learning curves (repeating a move type gets cheaper) and crowding (rivals chasing the same goal make it dearer).

Sources: research report "Pricing strategic moves and stocks" (`docs/research/`), table "List prices", and `sim-backend/sim/config.py`. The numbers above were printed from the code at the starting state; rerun `python -c` on `Yardstick.price` to check them.
