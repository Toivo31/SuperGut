# Context: the simulation as it stands (for the report writer)

Source: repo Toivo31/SuperGut, branch calibration-and-tests (PR #1), docs/technical-spec.md, docs/economic-model-design.md, docs/llm-run-review.md, sim-backend/sim/agents.py, effects.py, engine.py. Read 2026-11-28.

## Architecture
- 3 identical firms (copies of Vireon equipment business), 1 market, round = 1 month. Revenue EUR 28.8M/month per firm, gross margin 31.6%, CES Bertrand-Nash solved in code (sigma ~4.2), soft capacity cap mc = c(1 + kappa u^10).
- Inputs x per firm: marginal cost, appeal, capacity, market access, fixed cost, wildcard (one-off money, needs named cause, capped at 0.25 months revenue).
- Stocks: capacity K (10%/yr decay, 1-month build lag, capex 6 months of unit cost per unit ≈ EUR 6M per unit of monthly capacity); knowledge R (15%/yr decay, lag now 12 months, lognormal success sd 0.3, elasticity now 0.08 on mc and 0.08 on appeal, ~20%/yr return); customer base B (17%/yr churn, feeds access with elasticity 0.3 and service income); cash ledger (starts EUR 132M = 3 months revenue; interest 3%/yr; no borrowing, no bankruptcy).
- x = x(stocks) * mul + add: stocks set the base, scenario modifiers are permanent on top.
- Calibration on PR branch: utilisation 60% (so capacity is slack), long-run preview 120 months.
- Loop: firm LLMs write free-text moves (≤60 words) -> generator LLM writes 3-6 scenarios (title + narrative, no probabilities, told to "judge feasibility from cash and stocks") -> evaluator LLM maps each scenario to effects {firm, market, target, op add|mul, value, note} -> decision model (friend's; stubbed uniform) returns probabilities per scenario (optional x_override) -> one scenario sampled (or EV) -> applied next month.
- Decision model receives: full state (stocks, cash, x, profits), moves, scenarios with validated effects and impact_preview per firm (next-round profit change, one-off money, wildcard share, delta NPV over horizon from a code-only projection).
- Validation in code: target whitelist; mul clipped to 0.5-2.0; investment ≤ 2 months revenue; wildcard cap and cause check; cash gate scales an investment down to available cash. That is the only place cash or stocks constrain anything.
- Model: mistral-nemo via OpenRouter (very cheap). Budget now USD 30.

## Observed failures (live 3-round run, docs/llm-run-review.md)
1. Investments never paid for: 0 uses of invest_capacity/invest_knowledge in 3 rounds though 5 of 9 moves were investments. "Invest 20M in R&D" became free, immediate appeal x1.1 (true cost via the stock ≈ EUR 225M and 12 months). "+10% capacity for EUR 50k" became free capacity x1.1 (capex parameter implies ~EUR 15M).
2. Market growth double counted (expenditure x1.03 per month on top of configured 3%/yr).
3. Price-setting by narrative ("price war" mapped to a 5% cost cut).
4. Units mixed up (EUR 50k vs EUR million).
5. Status-quo scenario carried permanent gifts (market_access x1.02 for all).
6. Success-biased scenario titles ("Bears Fruit", "Pays Off"); no failure scenarios.
7. Filler no-op effects; 8. moves converge, firms stay symmetric.
- Stocks underused: capacity slack at 60% utilisation; cash almost never binds (no borrowing/bankruptcy); stocks do not shape what scenarios are written or how likely they are.
- Backend thread's proposed next fix (code): an investment detector in the effect validator that converts a spending firm's free multipliers into invest_* with the stated amount; plus prompt price list and an eval set of ~20 fixed situations.

## Tuomas's preferences
- Every modelling choice grounded in literature and stated transparently; set parameters labelled as such.
- Standalone docs, short high-level brief first, compact well-specified recaps.
- His friend owns the decision model (trained on data); we send it state + scenarios, so any new features for it must go through the request JSON.
- Open issues known but parked: LLMs gaming the judge, RL training of firm LLMs, judge realism, calibration of the strategy layer.
