# Simulation output protocol (for the demo)

**Brief.** Every simulation run writes a folder `runs/<run_id>/export/` with tidy, versioned files made for visualisation: one time-series table of all variables, every firm decision (by firm, then by round), every scenario with its probability and whether it was chosen, the effects that were applied, all LLM prompts and replies, and the run config. A `manifest.json` describes the run and every file. `runs/index.json` lists all runs, newest first. The demo only needs to read these files; it never has to touch the raw `round_NNN.json` files.

To steer a run from a UI (pause, human moves, shocks), see [control-protocol.md](control-protocol.md) (design, not built yet).

Protocol name `supergut-sim-output`, version **1.0**. A new field may be added without a version bump; a renamed or removed field bumps the version. Check `manifest.protocol_version` when loading.

## 1. Run the sim

```bash
cd sim-backend
pip install numpy scipy requests jsonschema pytest
python run.py --mock --rounds 12       # free, canned LLM replies, about 30 s; good for building the UI
python run.py --rounds 12              # live LLMs via OpenRouter (needs OPENROUTER_API_KEY or .openrouter_key)
python run.py --rounds 12 --run-id my_demo   # choose the folder name
python tools/export_run.py runs/<run_id>     # rebuild export/ for an older run
```

The export folder is refreshed after **every round** with `manifest.status = "running"`, and once more at the end with `"complete"`, or with `"failed"` if the run stops on an error (for example the LLM budget is reached). A demo can poll `manifest.json` and redraw while a live run is in progress.

Ready-made example exports are in the repo: `sim-backend/examples/mock_12rounds/export/` (12 rounds, canned LLM replies), `examples/live_3rounds/export/` (cheap model) and `examples/sonnet_3rounds/export/` (Claude Sonnet). `examples/demo_12rounds/export/` is a 12-round live run with the cheap model (USD 0.007).

## 2. Folder layout

```
runs/
  index.json                 list of runs: folder, run_id, status, rounds, firms, model, path to manifest
  <run_id>/
    export/                  <- the demo reads only this
      manifest.json
      timeseries.csv  .json  round x firm x market
      markets.csv     .json  round x market
      decisions.json  .csv   firm moves
      scenarios.json  .csv   scenarios per round
      rounds.json            one entry per round, the "story" timeline
      effects_applied.csv    effects that changed the sim
      llm_calls.json         full prompts and replies
      config.json            run configuration, API key redacted
      report.html            human-readable run report: verdict, charts, turning points, health checks
      interventions.json .csv  human moves and shocks (only with human controls on)
      events.json            DM dynamics only: outside events fired and every hazard draw
      ratings.json           DM rater only: difficulty class and price multiplier per move
      precedents.json        DM rater only: the precedent book at the end of the run
      parameters_used.json   DM dynamics only: every dm_params.json entry the run read
    round_001.json ...       raw engine records (internal, may change)
```

CSV and JSON versions of a table hold the same rows. JSON tables are arrays of flat objects, so `fetch('.../timeseries.json')` gives chart-ready rows.

## 3. Entities, units and timing

- **Firms**: `F1`, `F2`, `F3` (count set by config; read `manifest.firms`). **Markets**: `M1` (read `manifest.markets`, display names in `manifest.market_names`).
- **Round** = one month. Round 1 is the first simulated month.
- **Money**: EUR million per month. Stocks such as cash are EUR million.
- **Price**: an index where 1.0 is the start-state unit cost, so `markup = price / x_marginal_cost`. Start price is about 1.46.
- **Quantity and capacity**: index units per month; revenue = price × quantity.
- **Share**: fraction of the whole market including the outside option. Each firm starts at 0.05; the outside option holds about 0.85.
- **Timing within a round t**: prices and profits use the inputs x at the start of t. Stocks are reported after t's profit and investment arrivals. The chosen scenario's effects are applied at the end of t, so they first show in round t+1. Firm moves of round t are made after seeing round t's results.

## 4. Files and fields

### manifest.json
`protocol`, `protocol_version`, `run_id`, `status` (running | complete | failed | paused), `exported_at` (UTC), `rounds_completed`, `rounds_planned`, `round_length`, `firms`, `markets`, `market_names`, `apply_mode` (sample | ev), `decision_model`, `decision_model_enabled`, `llm_model` (null in mock mode), `llm_mock`, `llm_cost_usd`, `final_npv` (per firm), `calibration` (sigma, start price p0, quantity q0, capacity K0, market size E0), `units`, `files` (name → description), `timing_note`, `controls_used` (true when a human moved or shocked anything). With human controls on, also `interventions` (`moves`, `shocks`, `rejected` counts).

### timeseries.csv / .json (main chart table), one row per round × firm × market

| Group | Columns |
|---|---|
| Keys | `round`, `firm_id`, `market_id`, `chosen_scenario` (scenario applied at the end of this round) |
| Market outcome | `price`, `quantity`, `share`, `revenue`, `variable_cost`, `gross_profit_market`, `utilisation`, `effective_unit_cost`, `markup` |
| Inputs x (what the moves change) | `x_marginal_cost`, `x_appeal`, `x_capacity`, `x_market_access`, `x_fixed_cost`, `x_wildcard` |
| Profit | `profit_gross`, `profit_fixed_cost`, `profit_wildcard`, `wildcard_service_income`, `wildcard_interest`, `wildcard_one_offs`, `profit_total`, `profit_discounted`, `npv_cumulative` |
| Stocks | `stock_capacity`, `stock_capacity_pipeline` (units on order), `stock_knowledge`, `stock_knowledge_pipeline` (EUR m of R&D not yet arrived), `stock_customer_base`, `stock_cash` |
| Investment | `invest_capacity_applied`, `invest_knowledge_applied` (EUR m booked this round by the chosen scenario, paid next round) |

Profit identity: `profit_total = profit_gross − profit_fixed_cost + profit_wildcard`. With one market, firm totals appear once per row; with several markets the profit and firm-level stock columns repeat on each market row, so take them from one row per firm.

### markets.csv / .json, one row per round × market
`round`, `market_id`, `market_name`, `expenditure` (market size, EUR m per month), `outside_share`, `growth_pct_yr`, `input_cost_index`, `fx_usd_per_eur`, `interest_rate_pct_yr`, `avg_price` (share-weighted), `total_revenue` (all modelled firms), `solver_converged`, `tariff_pct_<firm>`.

### decisions.json / decisions.csv
JSON: `{ "F1": [ {round, move, rationale, ...}, ... ], "F2": [...] }`, ordered by round. CSV: one row per round × firm. `move` is the firm's free-text strategic move (at most about 60 words); `rationale` is its stated reason. Newer prompt versions add `diagnosis`, `budget_eur_m` and `main_risk`; treat unknown fields as optional text. `move_source` is `llm`, `human` (typed by a person through the control protocol) or `fallback` (the LLM failed and the safe default move was used).

### scenarios.json / scenarios.csv
JSON: one entry per round: `{round, chosen_scenario, scenarios: [...]}`. Each scenario has:
- `scenario_id` (s1, s2, ...; unique only within a round), `title`, `narrative`
- `effects`: list of `{target, op (add | mul), value, firm_id (null = all firms / market), market_id, note, clipped}`. Targets: `marginal_cost`, `appeal`, `capacity`, `market_access`, `fixed_cost`, `wildcard` (one-off money), `invest_capacity`, `invest_knowledge`, `customer_base`, and market variables such as `expenditure`, `tariff_pct`, `input_cost_index`.
- `rejected`: effects the validator dropped, with a reason
- `probability` from the decision model, `chosen` (true for the applied one; null for every scenario in `ev` mode)
- `impact_preview` per firm: `delta_npv_horizon` (EUR m change in discounted profit over `horizon_months`, 120 by default), `delta_profit_from_x` (EUR m per month), `one_off_money`
- the DM narrator (dm.enabled) adds `driver` (moves | rival_reaction | outside_event | none, where none is the quiet scenario), `event_type`, `cause`, `mechanism` and an outcome tag per firm (success | success_with_cost | partial | failure). The legacy flow leaves these null.
- with the DM, also `tail` (negative | positive | none; at least one non-quiet scenario is a tail), `lines` (the mapper's lines after code sizing, each with `effect_class`: individual, serendipity, side_cost, interaction or event), `overrun` (success at a cost only) and `source` (narrator | template). Each effect also carries `effect_class`, and funded effects carry `pct_equiv` (the % change, or access points, at list price; negative for a cost cut) and `lag_months`. In the live setup (roll first) every scenario carries the same outcome tag for a given firm. The roll itself (d20, modifier, DC, margin, outcome) is in the round record `runs/<id>/round_NNN.json` under `dm.moves[f].roll`, not in the export.

CSV: one row per round × scenario with `title`, `driver`, `probability`, `chosen`, `n_effects`, `n_rejected`, `narrative`, `delta_npv_<firm>`.

### rounds.json (the story timeline), one entry per round
`round`, `moves` (firm → move text), `scenario_ids`, `probabilities`, `chosen_scenario`, `chosen_title`, `chosen_narrative`, `apply_mode`, `decision_model_id`, `decision_model_fallback_used`, `probability_warning`, `applied_effects`, `x_override`, `critic_violations` (reserved: always null, no critic is built yet), `profit_total` and `npv_cumulative` per firm, `llm_calls`, `llm_fallbacks`, `llm_cost_usd_cumulative`, `move_sources` (firm → llm | human | fallback). With human controls on, also `interventions`: readable lines such as "Human set F1's move: ..." or "Shock: tariff_pct for F1 0 -> 15".

### interventions.json / interventions.csv (only when human controls were on)
Every move and shock record a person entered ([control-protocol.md](control-protocol.md)): `id`, `kind` (move | shock | shock_end), `firm_id`, `market_id`, `target`, `op`, `value`, `move`, `budget_eur_m`, `headline`, `before` and `after` (per market), `origin` (plan | live | auto), `status` (applied | rejected | cancelled | superseded), `reason`, `applied_round`, `applied_at` (pause point). The CSV adds a readable `line`.

### report.html
A self-contained page from `sim/report.py`, rebuilt after each export (`report: true` in the config): verdict ("Can we trust this run?"), charts, turning points and health checks (money adds up, outcomes follow the odds, stories follow the rules, LLM fallbacks, solved prices). A UI can link to it or show it in an iframe.

### DM dynamics files (only with `configs/dm_dynamics.json` or the same keys set)
Example: `sim-backend/examples/dm_dynamics_live_5/export/`. Background: [dm-overview.md](dm-overview.md).

- **events.json**, one entry per round (with `dm.dynamics.events`): `round`, `fired` (list of `event_id`, `firm_id`, `text`, `detail`), `state` (`tariff_state`, `uncertainty_high`, `escalation_until`), and `draws`: every hazard draw with `mechanism`, `firm_id`, `p`, `draw` (the uniform number), `outcome` and `detail`. Event ids: `tariff_regime`, `uncertainty`, `ad_petition`, `supply_disruption`, `retaliation`.
- **ratings.json**, one entry per round × firm (with `dm.dynamics.rater`): `round`, `firm_id`, `level` (routine | standard | hard | very_hard | near_impossible), `m_llm` (the rater's menu multiplier), `m_final` (after the band and the joint cap), `decision` (novel | follow | distinguish), `precedent_id`, `reason`, `pid`, `precedents_shown`, `coverage`, `odds` (`success`, `success_with_cost`, `partial`, `failure`), `blind_recheck` and `audit` (the bounding steps). With the rater on, the difficulty and odds are only here, not in the decision request.
- **precedents.json**: the precedent book at the end of the run. Each entry has `pid`, `round` (0 for the anchors), `move`, `level`, `m_llm`, `m_final`, `decision`, `reason`, `outcome` and `status` (constitutional for the 24 anchors, active for rulings, unverified for a ruling that failed its blind recheck and is no longer shown).
- **parameters_used.json**: `{name: {value, label, source}}` for every `dm_params.json` entry the run read. Labels and their meaning: [config-reference.md](config-reference.md), section 2.

### effects_applied.csv
Every effect that actually changed the simulation: `round`, `scenario_id`, `target`, `op`, `value`, `firm_id`, `market_id`, `note`, `clipped`, `spend_after_cash_gate` (investments: the amount a firm could afford).

### llm_calls.json
Every LLM call: `round`, `role` (`firm:F1`, `generator`, `evaluator`), `model`, `ok`, `fallback`, `attempts`, `system` and `user` prompts, `raw` reply, `parsed` output, `prompt_tokens`, `completion_tokens`, `cost_usd`, `latency_s`. Useful for a "behind the scenes" panel.

## 5. Suggested visuals

- **Price and share lines** per firm from `timeseries` (`price`, `share`), with markers on rounds where a scenario hit that firm (`effects_applied.firm_id`).
- **Profit stack** per firm: gross profit, minus fixed cost, plus wildcard, with `profit_total` as a line; **cumulative NPV race** from `npv_cumulative`.
- **Stocks dashboard**: capacity vs quantity (utilisation), knowledge with its pipeline, customer base, cash.
- **Round cards** from `rounds.json` and `scenarios.json`: the three moves, the scenario options as bars sized by `probability`, the chosen one highlighted with its narrative and its applied effects.
- **Firm pages** from `decisions.json`: each firm's moves over time next to its own price, share and NPV.

## 6. Stability promise

Fields listed here keep their names and meaning within protocol 1.x. The raw `round_NNN.json` and `decision_round_NNN_request.json` files are internal and may change. If the demo needs something not listed, ask for it to be added to the export rather than reading raw files.
