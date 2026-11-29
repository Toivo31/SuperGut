# Decision model handoff: inputs, outputs and integration

> **Current setup (2026-11-28, DM tier 1 merged).** The live demo runs the DM with the rater on (`sim-backend/configs/dm_dynamics.json`). In that mode the request does **not** carry the DM's difficulty, odds, coverage or code priors. Estimating how likely each scenario is belongs to the decision model alone. The DM's own view is kept in `export/ratings.json` for the audit. The fields marked *rater off only* below appear only with `dm.enabled` on and `dm.dynamics.rater` off. See [dm-overview.md](dm-overview.md).

Snapshot of the online doc https://claude.ai/artifact/Qpt5sgNf7jfPBr1dF5LTQf (2026-11-28, updated for the dungeon-master design, schema 0.2). This repo copy is the current version; the online doc may lag behind. Related: [technical-spec.md](technical-spec.md), [output-protocol.md](output-protocol.md), [dm-spec.md](dm-spec.md).

## Brief

The decision model is one function: it receives a JSON object describing this month's market, the firms' moves and 3 to 6 possible scenarios for next month, and returns a probability for each scenario. The simulation then draws one scenario with those odds (or, in expected-value mode, blends them) and applies its effects. Nothing else is required.

- **Write:** a class with `evaluate(request) -> response`, or an HTTP endpoint that accepts the request as a POST body and returns the response.
- **Return:** `probabilities` keyed by every `scenario_id` in the request, each 0 or more; renormalised if they do not sum to 1.
- **Optional:** `x_override` to set a firm's inputs directly, and free-text `notes`.
- **Optional second job, the DC rater:** a `rate_moves(request)` method lets the decision model also rate how hard each move is (see [Optional: rating moves](#optional-rating-moves-rate_moves)). The Project CALM bridge has one, and `configs/dm_dynamics.json` uses it.
- **Safe to fail:** if the model errors, times out or returns a bad reply, the round uses the fallback (equal odds) and logs a warning; the run never stops.
- **Switch:** `decision_model_enabled` turns the model on or off without touching anything else.
- **What changes with the dungeon master (DM):** with `dm.enabled` on, the request becomes schema **0.2**. Every field of 0.1 stays. New fields describe each move (a neutral paraphrase, its aim, its list value, the allotment a success delivers, the budget and the firm's headroom) and each scenario's outcome tags and effect lines. The response format does not change. With the rater on (the live setup), that is all you get. With the rater off, the request also carries the code's own view: difficulty, coverage, band odds and a **code prior** per scenario.

**Status.** All of this is on main. Since 2026-11-28 the default config has the DM on with the rater (schema 0.2); `dm.enabled: false` gives the legacy schema 0.1. The demo config `configs/dm_dynamics.json` turns the DM and its rater on (schema 0.2 without code odds or priors). Fields marked **0.2** below exist only when `dm.enabled` is true.

Schemas: `sim-backend/schemas/decision_request.schema.json`, `decision_response.schema.json`. Interface code: `sim-backend/sim/decision.py`.

## Where it sits in the monthly loop

One round is one month. The model is called once per round, at step 7:

1. Code computes each firm's inputs x from its stocks and modifiers.
2. Code solves the Bertrand-Nash prices, then volumes and profits.
3. Code updates the stocks (cash, capacity, knowledge, customer base).
4. Three firm LLMs each propose a strategic move (private this round).
5. The scenario-generator LLM writes 3 to 6 scenarios for next month.
6. The effect-evaluator LLM maps each scenario to effects; code validates them and computes an impact preview per scenario.

With the DM on (schema 0.2), steps 5-6 are instead:

5. Code reads each move's budget, caps it at cash, and marks small moves (under EUR 0.5M, or holding course) as **no roll**. The narrator LLM writes 3 to 6 scenarios. Each scenario tags every roll move as `success`, `success_with_cost`, `partial` or `failure`. A code **die check** makes sure every roll move can fail and can succeed. It also requires one outside or rival-driven scenario and exactly one quiet scenario. It allows one re-ask, then fills any gap from code templates.
6. The mapper LLM names which inputs each scenario changes, choosing sizes from a fixed scale. Code prices the move's aim at list price. It computes coverage (budget ÷ list budget) and the four band odds, then resizes every funded effect to what the money buys. It turns the odds into a **code prior** per scenario, runs ledger checks and computes the impact preview. No generative LLM sets an odd, a euro amount or a price; your decision model gives the final probabilities.
7. **Decision model: request in, probabilities out.** The request is saved as `runs/<run_id>/decision_round_NNN_request.json`.
8. Code draws one scenario with those probabilities (seeded) or blends all of them (`ev` mode), applies its effects for next month, and applies any `x_override`.

The call is synchronous. HTTP timeout defaults to 60 seconds (`decision_model_timeout_s`).

## Plugging in

| Setting (under `strategy`) | Values | Meaning |
| --- | --- | --- |
| `decision_model_enabled` | true (default) / false | false skips the model and uses the fallback every round. CLI: `--no-decision-model` |
| `decision_model` | `uniform`, `random`, `prior` (0.2), `http`, `python:module:ClassName` | Which model to call when enabled. CLI: `--decision ...`. With the DM on, `uniform` is replaced by `prior` |
| `decision_model_url` | URL | For `http` |
| `decision_model_timeout_s` | seconds, default 60 | For `http` |
| `decision_model_fallback` | `uniform` (default), `random` or `prior` (0.2) | Used when disabled, and for any round where the model fails. With the DM on, `uniform` becomes `prior` |

**Option A, Python class.** Template: `sim-backend/examples/decision_model/my_model.py`.

```python
class MyDecisionModel:
    model_id = "my-model-v0"

    def __init__(self, seed=0):      # load weights here; seed is the run's seed
        ...

    def evaluate(self, request: dict) -> dict:
        ids = [s["scenario_id"] for s in request["scenarios"]]
        return {"schema_version": request["schema_version"], "round": request["round"],
                "model_id": self.model_id, "probabilities": {i: 1 / len(ids) for i in ids}}
```

Run from `sim-backend/`: `python run.py --decision python:examples.decision_model.my_model:MyDecisionModel`, or in code `Simulation(cfg, decision_model=MyDecisionModel())`.

**Option B, HTTP service.** Accept `POST` with the request as JSON body, reply `200` with the response JSON. Config: `{"strategy": {"decision_model": "http", "decision_model_url": "http://localhost:8000/decide"}}`.

**Option C, off.** `--no-decision-model` or `{"strategy": {"decision_model_enabled": false}}`. With the DM off, the fallback gives every scenario equal odds. With the DM on and the rater off, it uses each scenario's `code_prior`. With the rater on, there are no priors in the request, so it gives equal odds. The DC has already shaped how many scenarios show each outcome, so a uniform pick roughly follows the difficulty.

**Option D, Project CALM.** The experimental learned scorer has its own bridge and checker (`tools/verify_calm.py`). See [project-calm.md](project-calm.md).

## Input: the DecisionRequest

About 14 KB per round with 3 firms and 5 scenarios. Money is EUR million per month; a firm's equipment revenue is about 29 and total revenue about 44 per month. Ids: firms `F1..FN`, markets `M1..`, scenarios `s1..sK` (new every round).

| Field | Meaning |
| --- | --- |
| `schema_version`, `run_id`, `round` | Echo `schema_version` and `round` back; round = month from 1 |
| `apply_mode` | `sample` (one scenario drawn) or `ev` (effects blended by your odds) |
| `state.exogenous[m]` | `expenditure` (EUR m/month), `growth_pct_yr`, `input_cost_index`, `tariff_pct` per firm, `fx_usd_per_eur`, `fx_exposure`, `interest_rate_pct_yr`, `outside_option_weight` |
| `state.markets[m]` | `prices`, `quantities`, `shares`, `revenue`, `gross_profit`, `utilisation`, `outside_share`, per firm in `firm_ids` order |
| `state.firms[f]` | `cash`, `stocks`, `x` (marginal_cost, appeal, capacity, market_access, fixed_cost, wildcard), `last_profit`, `utilisation`, `profit_breakdown`, `npv_to_date` |
| `state.parameters` | `sigma` (~3.3), `discount_rate_yr` (0.08), `round_length` |
| `strategic_moves[f]` | `move`, `rationale`; from prompt v1 also `budget_eur_m`, `diagnosis`, `main_risk` |
| `scenarios[]` | 3-6 scenarios, below |

| Scenario field | Meaning |
| --- | --- |
| `scenario_id` | Key for `probabilities` |
| `title`, `narrative` | Generator text; with the DM on also `driver` (moves, rival_reaction, outside_event, none = quiet), `event_type`, `cause`, `mechanism` and an outcome tag per firm |
| `effects[]` | `{firm_id, market_id, target, op, value, note}`; `mul` 0.95 = 5% lower. Targets: the inputs, `invest_capacity` / `invest_knowledge` (EUR m, pay off after 1 / 12 months), `customer_base`, `wildcard` (one-off money), exogenous targets |
| `rejected[]` | Effects the code refused, with reasons |
| `impact_preview[f]` | Code-only: `delta_profit_from_x`, `one_off_money` (includes investment outlays), `wildcard_share`, `high_wildcard_share`, `horizon_months` (120), `delta_npv_horizon` |

`one_off_money` counts investment spending, so an R&D scenario shows a large negative one-off and a high wildcard share although it is legitimate; judge it by `delta_npv_horizon`.

### Added in schema 0.2 (DM on)

All additive: a 0.1 model keeps working if it ignores them. `schema_version` is `"0.2"`.

| Field | Meaning |
| --- | --- |
| `strategic_moves[f]` | Unchanged (`move`, `rationale`). The budget and its handling are under `dm.moves` |
| `dm.moves[f].paraphrase` | The move with numbers, money amounts and claims of ease stripped (what the narrator saw) |
| `dm.moves[f].budget_eur_m` | Budget after parsing ("50k" = 0.05) and capping at available cash |
| `dm.moves[f].level` *(rater off only)* | Difficulty: `no_roll`, `routine`, `standard`, `hard`, `very_hard`, `near_impossible`. With the rater off, always `standard` for roll moves |
| `dm.moves[f].modifiers`, `m` *(rater off only)* | Ability modifier m (proficiency +0.4, stock terms vs rivals, growth and financing penalties) and its parts |
| `dm.moves[f].aim`, `aim_source`, `aim_list_value` | What the move tries to achieve (input lines from its success scenario), where that came from (`mapper` or `code_heuristic`), and its list cost in EUR M |
| `dm.moves[f].u`, `list_budget`, `coverage` *(rater off only)* | Band uplift u (1.34 to 3.0 by level), list budget = aim cost ÷ u, coverage = budget ÷ list budget |
| `dm.moves[f].allotment` | EUR M of list value a success delivers: min(aim cost, u × budget) |
| `dm.moves[f].odds` *(rater off only)* | Code band odds `{success, success_with_cost, partial, failure}`; the four sum to 1. A `no_roll` move has success = 1 |
| `dm.firms[f]` | `headroom` (cash minus one month of operating cost), `debt` (always 0 for now), `open_projects` (capacity, R&D and scheduled changes still to arrive) |
| `scenarios[].tags` | Outcome tag per roll move in this scenario |
| `scenarios[].code_prior` *(rater off only)* | Code probability of the scenario, matching each move's band odds across the set; sums to 1. With the rater off, start from this |
| `scenarios[].cause`, `driver`, `event_type`, `mechanism` | Narrator fields. `driver` is `moves`, `rival_reaction`, `outside_event` or `none` (the quiet scenario) |
| `scenarios[].lines` | Effect lines: funded lines (`kind: funded`, `tag`, `share`, `eur_m` actually delivered) and external lines (`kind: external`, `size_pct`) |
| `scenarios[].effects[]` | As in 0.1, plus two targets: `dm_funded` (EUR M of list value turned into stock or input changes by the engine) and `dm_cash` (the budget, plus any overrun, paid next month) |
| `scenarios[].overrun[f]` | In `success_with_cost`: drawn overrun multiplier and extra EUR M |
| `scenarios[].source` | `narrator` or `template` (filled by code after a failed die check) |

**What your model should do with 0.2.** *Rater on (the live setup):* you are the only judge of likelihood. Use the narrative, the outcome tags, the stakes (aim, allotment, budget against headroom) and the impact previews. The DM shaped the scenario mix by difficulty (for example, 4 of 6 scenarios show a standard move working), so equal odds is a reasonable baseline. *Rater off:* the code prior already holds the rulebook (difficulty, funding and stocks), and returning it is a good default when you have no view. In either mode, probabilities far from the baseline are allowed, but they change how often moves succeed, and the run report checks outcomes against the DM's odds.

**`x_override` with the DM on** is ignored and logged, because it would create effects nobody paid for.

## Output: the DecisionResponse

```json
{"schema_version": "0.1", "round": 3, "model_id": "my-model-v0",
 "probabilities": {"s1": 0.40, "s2": 0.25, "s3": 0.20, "s4": 0.10, "s5": 0.05},
 "notes": "optional free text"}
```

Required: `schema_version`, `round`, `probabilities` (exactly the request's ids, each >= 0). Optional: `model_id`, `x_override` (`{firm_id: {market_id: {input: value}}}`, applied after the scenario as a permanent modifier), `notes`.

## Optional: rating moves (`rate_moves`)

Added 2026-11-29. With `dm.rater_source: "decision_model"` (on in `configs/dm_dynamics.json`), the DM asks the decision model, not the LLM rater, how hard each move is. The simulation calls `rate_moves(request)` on the same Python class (for a `python:` model) before the dice are rolled, once a month, with every move that needs a roll. The request is blind: labels instead of firm ids, a paraphrase with numbers and hype words removed, no budgets, no market state and no precedents.

```json
{"moves": {"A": {"move": "Open a sales and service office in Texas", "aims_at": ["market_access up"], "similar": 0}},
 "levels": ["routine", "standard", "hard", "very_hard", "near_impossible"],
 "dc_table": {"routine": 10, "standard": 15, "hard": 20, "very_hard": 25, "near_impossible": 30},
 "multipliers": [0.33, 0.5, 0.7, 1.0, 1.4, 2.0, 3.0]}
```

Return, for every label, `level` (one of `levels`) and `multiplier` (snapped to the nearest menu value); optional extras such as `dc_expected` are kept in `ratings.json`. The Project CALM bridge (`examples/decision_model/project_calm.py`) asks two multiple-choice questions per move in one `/predict` call, "How hard is this move?" over the five levels and "How does its real cost compare with a typical project?" over the seven multipliers. It takes the level nearest the expected DC and the multiplier nearest the probability-weighted geometric mean. The simulation bounds the multiplier exactly as it bounds the LLM rater's (decision-model rulings count as novel). If the method is missing, raises, times out or returns a bad level, the LLM rater rates that month and `ratings.json` shows `rater: llm` with a `rater_note`. `python tools/try_dc_rater.py --url http://127.0.0.1:8765/predict` checks it against a running service.

## Errors and fallback

The round uses the fallback when the model raises, the HTTP call fails or times out, `probabilities` is missing, an id is missing or unknown, a value is negative, or all sum to 0. The round record then has `decision_response.fallback_used: true` and `probability_warning` names the error. A sum other than 1 is renormalised with a warning.

## Examples and tests

- Real requests: `sim-backend/examples/sonnet_3rounds/decision_round_00N_request.json` and `examples/live_3rounds/`.
- Offline loop: `python run.py --mock --rounds 3 --decision python:examples.decision_model.my_model:MyDecisionModel`.
- Tests: `python -m pytest tests/test_sim.py -k decision_model`; the rater: `python -m pytest tests/test_dm_rater_source.py`.
- `schema_version` is "0.1" with the DM off and "0.2" with it on; fields are only added, so read what you need and ignore the rest.
- Schema 0.2 example (offline): `python run.py --mock --rounds 3 --config configs/dm_dynamics.json` (rater on), or `--dm` alone (rater off). The requests land in `runs/<run_id>/decision_round_NNN_request.json`.
