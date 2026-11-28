# Simulation backend: technical spec

Snapshot of the live doc (https://claude.ai/artifact/R9659x9Dg4MdTChtArkGLg), 2026-11-28, updated for code-side pricing and the dungeon master. The economics behind every choice is in [economic-model-design.md](economic-model-design.md).

## Brief

The backend runs the full monthly loop end to end: 3 identical firms, Nash prices, stocks, 5 cheap LLM calls a round, and a stub decision model behind the final interface. A 3-round live test cost $0.0009 with zero invalid LLM outputs.

- **Code:** `sim-backend/` (Python 3, numpy, scipy, requests). Run `python run.py --rounds 3`.
- **Price layer:** Bertrand-Nash with CES demand and an outside option, solved by iterated best responses. Calibrated to Vireon's equipment revenue (EUR 28.8M a month) and gross margin (31.6%).
- **Strategy layer:** firm LLMs write free-text moves; a game-master LLM writes 3-6 scenarios; an evaluator LLM maps them to effects on x, stocks, the wildcard or exogenous variables. This legacy flow is the default.
- **Dungeon master (DM), behind `dm.enabled`, on main:** firms add a budget, a narrator LLM tags each move's outcome, a mapper LLM names the inputs, and code prices every effect and sets the odds. Tier 1 (the live setup, `configs/dm_dynamics.json`) adds a rater LLM for the difficulty class, a precedent book, the d20 rulebook and an outside-event pool, and keeps the DM's odds out of the decision request. How it works now: [dm-overview.md](dm-overview.md). Original build spec: [dm-spec.md](dm-spec.md). Every setting: [config-reference.md](config-reference.md).
- **Decision-model interface:** we send one JSON request per round (state + scenarios); the model returns scenario probabilities, and optionally x values. Schema 0.1 with the DM off, 0.2 (additive: code odds and priors) with it on. JSON Schemas are in `sim-backend/schemas/`.
- **Output:** clean JSON per round plus a summary time series, ready for the demo page.

## Decision model interface

Once per round the sim calls `evaluate(request) -> response`. In code this is the `DecisionModel` class in `sim/decision.py`; over the network it is a POST of the request JSON to a URL (`decision_model: "http"`). Until the trained model exists, `uniform` (default) or `random` (Dirichlet) stubs answer; with the DM on, `prior` (the code priors) replaces `uniform`. A Python class can be plugged in as `decision_model: "python:module:ClassName"`. The switch `decision_model_enabled` (default true; CLI `--no-decision-model`) turns the model off; then the fallback `decision_model_fallback` (equal odds, `uniform`) answers every round. The same fallback answers any round where the model raises, times out or returns an invalid reply, so the run never stops; the round record shows `fallback_used` and a warning. Full handoff for the model builder: [decision-model-handoff.md](decision-model-handoff.md).

**What we send** (`schemas/decision_request.schema.json`, example in `examples/decision_request_example.json`):

| Field | Content |
| --- | --- |
| `schema_version`, `run_id`, `round` | "0.1" ("0.2" with the DM on), run name, round number t (one round = one month) |
| `state.exogenous` | per market: expenditure, growth, input-cost index, FX, interest rate, outside-option weight, tariff and FX exposure per firm |
| `state.markets` | per market, arrays in `firm_ids` order: prices, quantities, shares, revenue, gross profit, utilisation; outside share |
| `state.firms` | per firm: cash, stocks (capacity, knowledge, customer base, pipelines), x per market, last profit with breakdown, NPV so far |
| `state.parameters` | sigma, discount rate, round length |
| `strategic_moves` | each firm's free-text move this round and its one-line rationale |
| `scenarios[]` | `scenario_id`, title, narrative, validated `effects[]`, rejected effects, and `impact_preview` per firm |
| `apply_mode` | `sample` or `ev` |
| `dm`, `scenarios[].code_prior`, `scenarios[].tags` | Schema 0.2 only: per move the paraphrase, budget, aim and allotment; per firm the headroom and open projects; per scenario the outcome tag per move. With the rater off, also coverage, band odds and the code prior per scenario. Field list in [decision-model-handoff.md](decision-model-handoff.md) |

Each effect is `{firm_id, market_id, target, op, value, note}`, with op `add` or `mul`. The `impact_preview` gives, per firm, the change in next-round profit from the scenario's x and exogenous effects (prices re-solved), the one-off money, the wildcard share and a high-wildcard flag. It also gives `delta_npv_horizon`: the change in discounted profit over 120 months versus no scenario, from a code-only projection, so investments show their lagged payoff.

**What we get back** (`schemas/decision_response.schema.json`):

```json
{"schema_version": "0.1", "round": 4, "model_id": "friend-v1",
 "probabilities": {"s1": 0.5, "s2": 0.3, "s3": 0.2},
 "x_override": {"F1": {"M1": {"appeal": 1.05}}}}
```

- `probabilities` is required. It must cover exactly the request's scenario ids and be non-negative. If it does not sum to 1 we renormalise and log a warning; anything else is an error.
- `x_override` is optional. It sets x1-x5 directly after the scenario is applied and is stored as a permanent modifier. Use it only if the decision model predicts x rather than probabilities.
- The sim then samples one scenario (default) or applies the probability-weighted effects (`ev`).

## Loop and components

1. Solve prices (code): Nash, per market.
2. Profits (code): gross profit - fixed cost + wildcard.
3. Update stocks (code): capacity, knowledge, customer base, cash.
4. Firm LLMs: one move each.
5. Scenario LLM: 3-6 scenarios.
6. Effect LLM: effects per scenario.
7. Decision model: probabilities.
8. Apply effects (code): sample or EV, then recompute x. Next month starts at step 1.

With the DM on, steps 4-6 become: firm LLMs give a move and a budget; code normalises the budgets; the narrator LLM writes 3-6 scenarios with outcome tags; code runs the die check; the mapper LLM names the inputs; code prices the aims, computes coverage, odds, resized funded effects and (rater off) a prior per scenario. With tier 1 on, a rater sets each move's DC before the narrator writes, code draws outside events from the pool, and the DC sets how many of the 6 scenarios show each move working. Steps 1-3, 7 and 8 do not change.

Effects chosen in step 8 land in the next month: one-off money is paid then, x modifiers hold from then on, and investments enter the stock pipelines. The engine is `sim/engine.py`, and `Simulation.step()` runs one month.

## Price layer

Prices come from a Bertrand-Nash game with CES demand and an outside option; no LLM touches them. Each market is solved separately (`sim/market.py`).

```
s_i = w_i p_i^(1-sigma) / (A0 + sum_j w_j p_j^(1-sigma)),   q_i = s_i E / p_i,   w_i = appeal_i * access_i
VC_i(q) = c_i q (1 + kappa/(rho+1) (q/K_i)^rho),            c_i = mc_i * input_index * (1 + tariff_i) * FX_ratio^exposure_i
pi_i = sum_m [p_im q_im - VC_im(q_im)] - F_i + W_i
```

- **Solver:** damped best-response iteration (damping 0.6). Each best response is a bounded 1-D maximisation over log price with `scipy.optimize.minimize_scalar`. It converges to 1e-9 in about 24 iterations, and every round logs `converged`, iterations and the last change.
- **Soft capacity cap:** marginal cost is c(1 + kappa u^rho) with kappa = 1 and rho = 10. It is nearly flat below 80% utilisation and steep above it; at the calibrated 60% it adds 0.6% to cost.
- **Calibration:** 3 identical firms, each at a 5% market share and 60% utilisation, with Vireon's equipment revenue of EUR 28.82M a month. The symmetric first-order condition p = mc(u) eps/(eps-1), with eps = sigma - (sigma-1)s, gives E = 576.4, A0 = 6.33 and p0 = 1.463. Utilisation 60% is calibrated so tariff pass-through is 0.91, matching Vireon's roughly 0.9; 80% gave 0.30.
- **Sigma:** chosen so the Nash gross margin equals the data's 31.6%. That gives sigma = 3.32, close to the earlier spec's ~3. A fixed sigma can be set in the config instead.
- **Check:** the numerical Nash solver reproduces the analytic price to a relative error of 4e-11, and a unit test checks the textbook CES markup when kappa = 0.

## Stocks and the x mapping

Stocks update each month after profits; x is then recomputed from the stocks, and permanent scenario modifiers are applied on top (x = x(stocks)·mul + add). Stocks set the base, scenarios move it.

| Stock | Law of motion (monthly) | Feeds | Base value |
| --- | --- | --- | --- |
| Capacity K (per market) | K' = (1-δ)K + maintenance + arrivals; δ = 10%/yr | x3 directly | K0 = 32.8 units (60% utilisation) |
| Knowledge R | R' = (1-δ)R + base R&D + arrivals × lognormal success (sd 0.3); δ = 15%/yr; lag 12 months | x1 = c0 (R/R0)^-0.08, x2 = (R/R0)^0.08 | R0 = 97.9 (R&D at 3% of revenue) |
| Customer base B (per market) | B' = (1-δ)B + units sold; churn 17%/yr | x4 = min(1, 0.9 (B/B0)^0.3); service income in x6 | B0 = 1,279 units (steady state) |
| Cash | cash' = cash + total profit (investment outlays are inside profit via x6) | no price input; caps investment | EUR 131.7M (3 months of revenue) |

- **Fixed cost x5:** EUR 11.87M a month, set so the base operating margin is 10% of total revenue (set parameter; opex is not in the data). It includes maintenance capex and base R&D, which replace depreciation, so stocks stay flat unless a scenario adds investment.
- **Wildcard x6 per round:** service gross profit (EUR 7.15M a month at base, from Vireon's lifecycle-service line), plus interest on cash (3%/yr), plus one-off scenario money and investment outlays.
- **Investment cost:** 1 unit of monthly capacity costs 6 months of base unit cost (EUR 6M per unit), a set parameter. R&D money enters R one to one.
- **Cash gate:** an investment larger than available cash, net of outlays already committed for next round, is scaled down to that cash. The scaled amount is logged.

**Cash ledger, step by step.** Cash is an account, not a productive asset, so it has no depreciation; it earns interest instead. In `_update_stocks` each round: cash += gross profit - fixed cost + x6, where x6 = service income + interest (3%/yr on positive cash only) + the one-offs due that round. An investment chosen in round t is booked in `apply_effects` as a negative one-off due in round t+1 (after the cash gate), and its pipeline item arrives after the stock's lag. Start cash is 3 months of total revenue (EUR 131.7M). There is no borrowing, no interest on negative cash and no bankruptcy: cash can go negative and the firm continues. `tests/test_economics.py::test_cash_equals_start_plus_profits` checks the booking exactly.

**Stock use today.** All four stocks work as specified (see `tests/test_shocks.py`), but at the current calibration capacity is slack (60% utilisation, so a capacity build barely changes prices), R&D pays only after 12 months, and cash rarely binds (start cash is above the 2-month investment cap). In the first live run the evaluator never used invest_capacity or invest_knowledge and gave free multipliers instead, so the stocks and cash were bypassed. The DM flow fixes this by booking every funded effect through the stock pipelines at list price; the legacy flow still relies on the prompt. The review is in [testing/llm-run-review.md](testing/llm-run-review.md), the pricing in the economics doc.

## Strategy layer

In the legacy flow each round makes 5 LLM calls: 3 firms in parallel, then the generator, then the evaluator. The DM flow also makes 5 (firms, narrator, mapper), plus at most one narrator re-ask. All go to OpenRouter's `mistralai/mistral-nemo` ($0.03 per million tokens) in JSON mode (`sim/agents.py`, `sim/llm.py`).

| Role | Sees | Returns |
| --- | --- | --- |
| Firm LLM (one per firm) | Public: prices, shares, market size and growth, tariffs, last round's moves of all firms. Private: own cash, stocks, pipelines, x, last profit, utilisation | `{move (≤ 60 words), rationale}`. Private this round, public next round. Objective: discounted profit at 8%/yr |
| Scenario generator (game master, not a player) | Full state plus all moves | 3-6 scenarios `{title, narrative}`, always one near status quo; no probabilities. Judges feasibility from cash and stocks |
| Effect evaluator | Full state, moves, scenarios, the allowed targets with their units | Per scenario a list of effects |

**Effect rules** (`sim/effects.py`):

- **One-period money:** `wildcard`, EUR M, paid next round.
- **Permanent on x:** `marginal_cost`, `appeal`, `capacity`, `market_access`, `fixed_cost`, as op `mul` or `add`.
- **Through stocks:** `invest_capacity` and `invest_knowledge` (EUR M, paid next round, benefit after the stock's lag and decay); `customer_base` as a one-off shock to the stock.
- **Exogenous, permanent:** `expenditure`, `growth_pct_yr`, `input_cost_index`, `tariff_pct` (per firm), `interest_rate_pct_yr`, `outside_option_weight`, `fx_usd_per_eur`. Each change is written to a separate `exogenous_log`.
- **Validation:** unknown targets and bad values are rejected and logged per scenario. `mul` is clipped to 0.5-2.0, one investment to 2 months of revenue, and wildcard money to 0.25 months of revenue (EUR 7.2M). A wildcard must name a concrete cause in its note; luck words such as "windfall" are rejected. The prompt tells the evaluator that capacity or R&D build-ups must go through priced investments, not free multipliers; code does not check this in the legacy flow (the DM flow resizes funded effects itself). A `firm_id` of "all" expands to every firm.
- **Wildcard share:** for each scenario and firm, |one-off money| / (|money| + |profit change from x and exogenous effects|), from a one-round counterfactual solve. It is logged in `impact_preview`.
- **Failures:** an invalid LLM reply is retried once with the error, then replaced by a logged fallback (status-quo move, status-quo scenarios, or no effects). A run stops at $0.10 of LLM spend.
- **EV mode:** each effect is weighted by its probability (mul: 1 + p(v-1); add: p·v). All current targets are continuous, so EV applies to all of them.

**Dungeon-master pricing (DM flow, `sim/dm.py`, `sim/yardstick.py`, `sim/rulebook.py`, `sim/rater.py`).** The rule is "price the effects, not the moves". Code holds every number; the LLMs narrate and classify.

- **List prices** per input are derived from the stock laws where they exist: capacity about EUR 2.0M per +1% (6 months of unit cost per unit), appeal via R&D about EUR 13M per +1% at the base knowledge stock. Marginal cost (EUR 4.1M per -1%), fixed cost (2.45M per -1%), customer base (3.2M per +1%) and market access (k = EUR 60M in k ln((1-n0)/(1-n1))) are set parameters. The firm prompt shows these prices.
- **Odds (`odds_model: logistic`, the Slice 1 default):** coverage = budget ÷ list cost of the aim; z = ln(min(coverage, 4)) + stock modifiers − difficulty + logistic noise, cut at −1, 0 and +1 into failure, partial, success with extra cost and success. Stock modifiers: proficiency +0.4, knowledge or customer base against rivals (weight 0.5, clipped ±1), growth above 20%/yr and spending beyond headroom count against.
- **Effects:** funded lines are resized to the allotment (full in either success, plus a drawn overrun in a success with extra cost; half in a partial; 10% of the budget in a failure) and booked through the capacity and knowledge pipelines or as scheduled modifiers after the input's lag. External lines are capped at 10% per input. The budget is paid next month in every outcome.
- **Odds (`odds_model: d20`, the live setup):** d20 + modifier against the rater's DC (routine 10 to near impossible 30); meet it = success, miss by 1-2 = success at a cost, 3-4 = partial, 5+ = failure. Numbers in `sim/data/dm_params.json`; see [dm-overview.md](dm-overview.md) step 9.
- **Priors (rater off only):** each scenario's code prior matches every move's band odds across the scenario set (iterative proportional fitting).
- **Rater off:** every move that needs a roll is "standard" and in the firm's domain. `x_override` is ignored with the DM on.

## Parameters and modelling choices

Every value lives in `sim/config.py` and can be overridden with a JSON config file. Source key: data = Vireon dataset Dec 2025 to Nov 2026; lit = research reports in `docs/research/`; set parameter = our choice. The full table with reasons is in [economic-model-design.md](economic-model-design.md#calibration-and-set-parameters).

| Parameter | Value | Source |
| --- | --- | --- |
| Firms N | 3, identical at start | set parameter |
| Round length | 1 month | set parameter |
| Markets | 1 (code supports several) | set parameter |
| Equipment revenue per firm | EUR 28.82M a month | data |
| Equipment gross margin | 31.6% | data |
| Service gross profit | EUR 7.15M a month | data |
| Operating margin (sets fixed cost) | 10% | set parameter |
| Share per firm | 5% | set parameter |
| Demand elasticity sigma | 3.32, calibrated to the margin | data + model |
| Capacity curve kappa, rho | 1.0, 10 | lit (soft cap) |
| Base utilisation | 60%, calibrated to pass-through | set parameter |
| Base market access | 0.9 | set parameter |
| Market growth | 3%/yr | data (Europe pumps 2.8-3.1%) |
| Interest rate | 3%/yr | set parameter |
| FX | 1.16 USD/EUR, exposure 0 | data (ECB); neutral by default |
| Capacity depreciation, lag | 10%/yr, 1 round | lit |
| Capex per unit of capacity | 6 months of base unit cost | set parameter |
| Knowledge depreciation, lag, noise | 15%/yr, 12 months, sd 0.3 | lit; noise set parameter |
| Knowledge elasticities (mc, appeal) | 0.08 (about 20%/yr R&D return) each | lit (0.08 split) |
| R&D intensity | 3% of revenue | set parameter |
| Customer churn | 17%/yr | lit + data |
| Access elasticity to customer base | 0.3 | set parameter |
| Starting cash | 3 months of revenue | set parameter |
| Discount rate | 8%/yr | set parameter |
| Scenarios per round | 3-6 | design |
| Apply mode | sample (EV optional) | design |
| Effect limits | mul 0.5-2.0; investment ≤ 2 months, wildcard ≤ 0.25 months of revenue | set parameter |
| Preview horizon | 120 months | set parameter |
| DM list prices (cost, fixed cost, customer base, access) | EUR 4.1M, 2.45M, 3.2M per 1%; k = 60 | set parameter (DM spec midpoints) |
| DM band cuts, ladder step, coverage cap | −1/0/+1, 1 logit, 4× | set parameter (DM spec) |
| DM partial share, fail-forward share | 50%, 10% | set parameter (DM spec) |
| LLM model, temperature | mistral-nemo, 0.7 | cheapest reliable |
| LLM budget | $0.10 per run | set parameter |

Units are EUR million per month for money, and normalised units for quantity, where base marginal cost is 1.0 per unit.

## Running it, outputs and open issues

```
cd sim-backend
pip install numpy scipy requests jsonschema pytest
export OPENROUTER_API_KEY=...               # or put it in sim-backend/.openrouter_key (git-ignored)
python run.py --rounds 3                    # live LLM calls
python run.py --mock --rounds 3             # canned LLM output, no network, no cost
python run.py --apply-mode ev --decision random
python -m pytest tests                      # 63 tests, about 3 minutes (under 1 minute with -n auto)
```

Tests come in five files: `test_sim.py` (plumbing and schemas), `test_economics.py` (Nash correctness, steady state, cash ledger, pass-through and shock directions), `test_shocks.py` (8 dynamic shocks whose predictions were committed in `docs/testing/shock-tests.md` before they ran), `test_export.py` (the export files) and `test_integration.py` (cross-module checks: broken decision-model replies, effect bounds, investment timing, preview against realised NPV, EV against sampling, firm symmetry, N firms, two markets, failed-run export and the round call log; see `docs/testing/audit-2026-11-28.md`). Each run also writes `llm_calls_round_NNN.json` with every LLM call's full system prompt, user message, raw reply and parsed output; `python tools/render_llm_log.py runs/<run_id>` renders them into `llm_call_log.md`. The API key is replaced by `<redacted>` in `config.json`.

From Python: `Simulation(load_config(path)).step()` returns one round record; `.run()` runs all rounds.

**Output in `runs/<run_id>/`:**

- `config.json` holds the exact parameters used.
- `round_NNN.json` holds x, market results, profit breakdown, stocks, moves, scenarios with effects, probabilities, the chosen scenario, applied effects, next-round x and exogenous variables, and the LLM call log with raw replies.
- `decision_round_NNN_request.json` is the exact payload sent to the decision model.
- `summary.json` holds the calibration, NPV per firm, LLM cost and fallback count, the exogenous log and a flat time series for the demo page.
- Examples of each are in `examples/`.

**Live test (3 rounds):** 15 LLM calls, 0 fallbacks, $0.0009 in total, about 30 seconds a round. Round 1 reproduces the calibration exactly (price 1.463 at today's 60% utilisation, share 5.0%, profit EUR 4.72M per firm; the first test, at 80% utilisation, gave price 1.476).

**Open issues:**

- **Move costs (fixed in the DM flow):** in the legacy flow the evaluator states investment amounts and only the cash gate checks them. The DM flow (behind `dm.enabled`) replaces this with code list prices, coverage and odds, and tier 1 adds the rater for difficulty. See the economics doc and [dm-spec.md](dm-spec.md).
- **Wildcard (fixed 2026-11-28):** stricter prompt, named cause required, smaller cap, flag when money dominates a scenario. In a 2-round re-test, no scenario used the wildcard.
- **Several markets:** one market for now. Capacity is per market and is not pooled.
- **Long-run preview (fixed 2026-11-28):** `delta_npv_horizon` per firm and scenario, from a 120-month code-only projection. It ignores value beyond 120 months.
- **Set parameters:** fixed cost, utilisation, access, capex price and others are marked as set parameters in the economics doc.
