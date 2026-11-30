# Market simulation backend

Full spec: [docs/technical-spec.md](../docs/technical-spec.md). Economics (model choices, x_i rationale, literature, set parameters): [docs/economic-model-design.md](../docs/economic-model-design.md). The online copies of both are older snapshots.

Monthly loop: Nash prices (code) -> profits -> stocks -> outside-event draw -> firm LLM moves -> rater LLM (DC)
-> d20 roll per move (code) -> narrator LLM (4 scenarios) -> mapper LLM -> code prices the effects
-> decision model probabilities -> apply one sampled scenario (or EV) -> next month. How the DM works:
[docs/dm-overview.md](../docs/dm-overview.md). With `dm.enabled: false` the older scenario LLM -> effect LLM flow runs.

```
pip install -r requirements.txt
python run.py --rounds 3          # live, OpenRouter, Claude Haiku 5.5 by default (~$0.002 per round)
python run.py --mock --rounds 3   # no network, no cost
python -m pytest tests            # about 155 tests, no LLM calls (add -n auto to run in parallel)
python run.py --mock --rounds 3 --config configs/dm_dynamics.json   # the live DM setup: roll first, 4 scenarios
python sanity_checks.py           # print the single-shock table and tariff pass-through
python tools/render_llm_log.py runs/<run_id>   # readable log of every LLM call
python calibrate.py --data-dir <vireon-data>   # optional: strategy-off calibration (docs/calibration.md)
```

- `sim/config.py`  every parameter with its source (data / lit / assumption); full table in [docs/config-reference.md](../docs/config-reference.md)
- `configs/`       ready-made override files (`dm_dynamics.json`: the live DM setup)
- `sim/market.py`  CES demand, soft capacity cap, Bertrand-Nash solver, calibration
- `sim/engine.py`  state, stocks -> x mapping, the loop, JSON output
- `sim/agents.py`  prompts + validators for firm, scenario and effect LLMs
- `sim/effects.py` allowed effect targets, validation, sample/EV application
- `sim/calibration/` optional calibration mode (never imported by the sim); CLI `calibrate.py`
- `sim/decision.py` decision-model interface + uniform/random/prior/HTTP stubs
- `sim/dm.py`, `yardstick.py`, `rulebook.py`, `rater.py`, `precedents.py`, `events.py`  the dungeon master ([docs/dm-overview.md](../docs/dm-overview.md))
- `sim/data/`      `dm_params.json` (DM parameter registry, each value labelled and sourced) and `reference_moves.csv` (24 anchor moves)
- `sim/control.py`, `shocks.py`, `serve.py`, `ctl.py`  human controls and the UI API
- `sim/report.py`  the run report `export/report.html`
- `schemas/`       JSON Schemas for the decision request and response
- `examples/`      example runs with their exports (`dm_dynamics_live_5/` is the live DM setup)
- `runs/<run_id>/` output of each run; `runs/<run_id>/export/` is the demo-facing part
- `sim/export.py`  the output protocol writer

Plug in the trained decision model: subclass `DecisionModel` with `evaluate(request) -> response`,
or serve it over HTTP and set `strategy.decision_model = "http"` and `decision_model_url`.
LLM key: set `OPENROUTER_API_KEY`, or put the key in a file `.openrouter_key` here (git-ignored). Without a key, use `--mock`.


## Human controls (pause, manual moves, shocks, UI API)

Off by default. Spec: [docs/control-protocol.md](../docs/control-protocol.md).

```bash
python run.py --mock --dm --rounds 12 --interventions plan.json      # planned moves and shocks
python run.py --mock --dm --rounds 12 --pause-at 6:moves             # stop before round 6's moves
python run.py --mock --dm --rounds 12 --control                      # pause any time with ctl.py
python ctl.py runs/<id> pause | status | view | list | resume
python ctl.py runs/<id> move F1 "Open a US assembly line" --budget 20
python ctl.py runs/<id> shock tariff_pct set 15 --firm F1 --headline "US duty on EU separators"
python serve.py --port 8770                                          # HTTP API for a UI (8765 is CALM's port)
```

The DM is on by default (since 2026-11-28; `--no-dm` for the legacy flow), so human moves are priced like LLM moves. `--pause-mode exit` saves and exits at a round end (exit code 3); continue with `run.py --resume runs/<id>`.

## Outputs

The main UI is `market_server.py` at the repo root ([docs/market-dashboard.md](../docs/market-dashboard.md)). Each run writes `runs/<run_id>/` with config.json (key redacted), round_NNN.json, decision_round_NNN_request.json, llm_calls_round_NNN.json (full prompts and replies) and summary.json. A real 3-round example is in `examples/live_3rounds/`.

**For the demo / visuals:** each run also writes `runs/<run_id>/export/`, a versioned set of tidy files (manifest.json, timeseries.csv/.json, markets, decisions by firm and round, scenarios with probabilities and the chosen one, applied effects, all LLM calls). It is refreshed after every round, and `runs/index.json` lists all runs. Field-by-field spec: [docs/output-protocol.md](../docs/output-protocol.md). Rebuild for an old run: `python tools/export_run.py runs/<run_id>`.
