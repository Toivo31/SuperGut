# Decision model handoff: inputs, outputs and integration

Snapshot of the online doc https://claude.ai/artifact/Qpt5sgNf7jfPBr1dF5LTQf (2026-11-28); the online doc is the editable master. Related: [technical-spec.md](technical-spec.md), [output-protocol.md](output-protocol.md), [dm-spec.md](dm-spec.md) (upcoming request fields, schema 0.2).

## Brief

The decision model is one function: it receives a JSON object describing this month's market, the firms' moves and 3 to 6 possible scenarios for next month, and returns a probability for each scenario. The simulation then draws one scenario with those odds (or, in expected-value mode, blends them) and applies its effects. Nothing else is required.

- **Write:** a class with `evaluate(request) -> response`, or an HTTP endpoint that accepts the request as a POST body and returns the response.
- **Return:** `probabilities` keyed by every `scenario_id` in the request, each 0 or more; they are renormalised if they do not sum to 1.
- **Optional:** `x_override` to set a firm's inputs directly, and free-text `notes`.
- **Safe to fail:** if the model errors, times out or returns a bad reply, the round uses the fallback (equal odds) and logs a warning; the run never stops.
- **Switch:** `decision_model_enabled` turns the model on or off without touching anything else.

Code: [github.com/Toivo31/SuperGut](https://github.com/Toivo31/SuperGut), folder `sim-backend/`. JSON schemas: `sim-backend/schemas/decision_request.schema.json` and `decision_response.schema.json`. Interface code: `sim-backend/sim/decision.py`.

## Where it sits in the monthly loop

One round is one month. The decision model is called once per round, at step 7, after all LLM calls and before anything is applied:

1. Code computes each firm's inputs x from its stocks and modifiers.
2. Code solves the Bertrand-Nash prices, then volumes and profits.
3. Code updates the stocks (cash, capacity, knowledge, customer base).
4. Three firm LLMs each propose a strategic move (private this round).
5. The scenario-generator LLM writes 3 to 6 scenarios for next month.
6. The effect-evaluator LLM maps each scenario to effects; code validates them and computes an impact preview per scenario.
7. **Decision model: request in, probabilities out.** The request is also saved as `runs/<run_id>/decision_round_NNN_request.json`.
8. Code draws one scenario with those probabilities (seeded, so runs repeat) or blends all of them (expected-value mode), applies its effects for next month, and applies any `x_override`.

The call is synchronous: the round waits for the reply. With the HTTP option the default timeout is 60 seconds (`decision_model_timeout_s`).

## Plugging in

All settings live under `strategy` in the config (`sim-backend/sim/config.py`), and each can be overridden from a JSON file (`python run.py --config my.json`) or the command line.

| Setting | Values | Meaning |
| --- | --- | --- |
| `decision_model_enabled` | true (default) / false | false skips the model entirely and uses the fallback every round. CLI: `--no-decision-model` |
| `decision_model` | `uniform`, `random`, `http`, `python:module:ClassName` | Which model to call when enabled. CLI: `--decision ...` |
| `decision_model_url` | URL | For `http`: where the request is POSTed |
| `decision_model_timeout_s` | seconds, default 60 | For `http` |
| `decision_model_fallback` | `uniform` (default) or `random` | Used when disabled, and for any round where the model fails |

**Option A, Python class (simplest).** Put a class anywhere importable from `sim-backend/` and point the config at it. A template is in `sim-backend/examples/decision_model/my_model.py`:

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

Run: `python run.py --decision python:examples.decision_model.my_model:MyDecisionModel`. A class can also be passed directly in code: `Simulation(cfg, decision_model=MyDecisionModel())`.

**Option B, HTTP service (any language).** Accept `POST` with the request as the JSON body, reply `200` with the response JSON. Config: `{"strategy": {"decision_model": "http", "decision_model_url": "http://localhost:8000/decide"}}`.

**Option C, switched off.** `--no-decision-model` or `{"strategy": {"decision_model_enabled": false}}`. The fallback today gives every scenario equal odds. When the move-pricing design lands, the fallback may become code-computed odds from each firm's stocks; this document will say so when it changes.

## Input: the DecisionRequest

About 14 KB of JSON per round with 3 firms and 5 scenarios. Money is EUR million per month everywhere; a firm's equipment revenue is about 29 and total revenue about 44 per month. Ids: firms `F1..FN`, markets `M1..`, scenarios `s1..sK` (new ids every round).

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | "0.1" | Echo it back |
| `run_id`, `round` | string, integer | Round = month, starting at 1; echo `round` back |
| `apply_mode` | "sample" or "ev" | sample: one scenario drawn with your odds; ev: effects blended by your odds |
| `state.firm_ids`, `state.market_ids` | lists |  |
| `state.exogenous[m]` | object | Market size `expenditure` (EUR m/month), `growth_pct_yr`, `input_cost_index`, `tariff_pct` per firm, `fx_usd_per_eur`, `fx_exposure`, `interest_rate_pct_yr`, `outside_option_weight` |
| `state.markets[m]` | object | This month's `prices`, `quantities` (units/month), `shares`, `revenue`, `gross_profit`, `utilisation` (0-1), `outside_share`, one value per firm in `firm_ids` order |
| `state.firms[f]` | object | `cash`; `stocks` (capacity per market in units/month, knowledge, customer\_base, pipelines); `x` (the six inputs: marginal\_cost, appeal, capacity, market\_access, fixed\_cost, wildcard); `last_profit`; `utilisation`; `profit_breakdown`; `npv_to_date` |
| `state.parameters` | object | `sigma` (demand elasticity, about 3.3), `discount_rate_yr` (0.08), `round_length` |
| `strategic_moves[f]` | object | Each firm's free-text `move` and `rationale` this round. From prompt v1 also `budget_eur_m`, `diagnosis`, `main_risk` |
| `scenarios[]` | list of 3-6 | See below |

Each scenario:

| Field | Meaning |
| --- | --- |
| `scenario_id` | Key to use in `probabilities` |
| `title`, `narrative` | Text from the scenario generator. From prompt v1 also `kind` (quiet, falls\_short, external, reaction, upside, other), `firms` (most affected) and `cause` |
| `effects[]` | Validated effects that would be applied: `{firm_id, market_id, target, op, value, note}`. `op` is `mul` (x 0.95 = 5% lower) or `add`. Targets: the inputs above; `invest_capacity` / `invest_knowledge` (EUR m spent, pays off after 1 / 12 months); `customer_base`; `wildcard` (one-off money next month); exogenous targets such as `expenditure`, `tariff_pct`, `input_cost_index` |
| `rejected[]` | Effects the code refused, with the reason (for information) |
| `impact_preview[f]` | Code-computed consequences per firm, with no LLM: `delta_profit_from_x` (change in next month's profit from input changes, prices re-solved), `one_off_money` (next month's one-off cash, including investment outlays), `wildcard_share`, `high_wildcard_share`, `horizon_months` (120) and `delta_npv_horizon` (change in discounted profit over 120 months versus no scenario) |

The preview is usually the most useful feature: it says, in money, what each scenario would do to each firm. Note that `one_off_money` counts investment spending, so an R&D scenario shows a large negative one-off and a high wildcard share even though it is legitimate; use `delta_npv_horizon` to judge it.

## Output: the DecisionResponse

```json
{"schema_version": "0.1", "round": 3, "model_id": "my-model-v0",
 "probabilities": {"s1": 0.40, "s2": 0.25, "s3": 0.20, "s4": 0.10, "s5": 0.05},
 "notes": "optional free text, saved in the round log"}
```

| Field | Required | Rule |
| --- | --- | --- |
| `schema_version` | yes | "0.1" |
| `round` | yes | The request's round |
| `probabilities` | yes | Exactly the request's scenario ids; each value 0 or more; renormalised with a warning if the sum is not 1 |
| `model_id` | no | Shown in logs and outputs |
| `x_override` | no | `{firm_id: {market_id: {input_name: value}}}` sets inputs (marginal\_cost, appeal, capacity, market\_access, fixed\_cost) to that value after the scenario is applied, stored as a permanent modifier. Use only if the model predicts inputs directly |
| `notes` | no | Free text |

The response is stored in `round_NNN.json` under `decision_response`, next to `probabilities` and `chosen_scenario`.

## Errors, fallback and validation

The simulation never stops because of the decision model. Any of these makes that round use the fallback (`decision_model_fallback`, equal odds by default):

- the class raises an exception, or the HTTP call fails, times out or returns a non-200 status;
- `probabilities` is missing or not an object;
- a scenario id is missing or an unknown id is present;
- a probability is negative, or they all sum to 0.

The round record then has `decision_response.fallback_used: true` and `probability_warning` names the error, so failures are easy to find in the logs. A sum other than 1 is not an error: the code renormalises and records a warning.

## Examples, test command and versioning

- Real requests from live runs, with the matching scenarios and outcomes: `sim-backend/examples/sonnet_3rounds/decision_round_00N_request.json` (Sonnet LLMs) and `examples/live_3rounds/` (mistral-nemo). These are good training-format samples.
- Minimal request and response: `sim-backend/examples/decision_request_example.json`, `decision_response_example.json`.
- Offline loop with no LLM cost: `python run.py --mock --rounds 3 --decision python:examples.decision_model.my_model:MyDecisionModel`, then read `runs/<run_id>/round_00N.json`.
- Automated check of the plug-in, the off switch and the fallback: `python -m pytest tests/test_sim.py -k decision_model`.

**Versioning.** `schema_version` stays "0.1" while fields are only added. Fields may be added to the request at any time (the v1 prompt fields above are the next ones), so read only what you need and ignore the rest. A removed or renamed field bumps the version and is announced in the repo's PR description.
