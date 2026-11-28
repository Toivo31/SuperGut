# Simulation control protocol: pause, human moves, shocks, UI API (design)

Status: **built in two parts** (2026-11-28, on top of `dm-slice1`). Part 1 (this PR): pause points, the control folder, human strategic moves, the CLI and the HTTP API. Part 2 (stacked PR): exogenous shocks (section 7 and the shock rows of sections 2, 5 and 8), added in `sim/shocks.py`. Online: https://claude.ai/artifact/Lsmhfw4pRh5h37iVoAiWbn. Code: `sim-backend/sim/control.py`, the four hooks in `sim/engine.py`, `ctl.py`, `serve.py`, tests in `tests/test_control.py`. Companion to [output-protocol.md](output-protocol.md): that doc says what a run writes, this one says how a person or a UI steers a run. Section 13 lists where the build differs from the design below.

## Brief

- **One concept, "interventions".** A human move (write one firm's or all firms' strategic decision) and a shock (change an exogenous variable, such as a tariff on firm A) are both small JSON records with a round, a step and a payload.
- **Two ways in, same record.** Planned ones go in a file given at start (`--interventions plan.json`). Live ones are dropped into the run's `control/` folder while it runs, by a small CLI (`python ctl.py ...`) or by a UI through a small HTTP API (section 5).
- **Pausing.** The engine stops only at four named points per round. You can preset them (`--pause-at 6:moves`) or pause on the fly (`ctl.py pause`), and the engine stops at the next point it reaches. While paused it waits (live demo) or saves a checkpoint and exits (cloud or long runs), and `--resume` continues.
- **No free effects.** A human move replaces the firm LLM's text and budget, and then goes through exactly the same DM pricing, die roll and decision model as an LLM move. A shock changes only exogenous variables (or, explicitly labelled, a firm's input as an outside event), never stocks or cash for free.
- **UI attach.** `python serve.py` starts runs, reports status, pauses, takes a typed move for one firm or all firms, takes shocks, resumes, and serves the export files. A UI needs only these endpoints and never touches the engine.
- **Off by default, logged, replayable.** With no interventions the code path is unchanged. Every intervention is written to `export/interventions.json`, tagged in decisions and the story timeline, and the applied list replays the run.

Recommendation: build the file protocol, the four pause points, the CLI and the HTTP API together (about a day, after `dm-slice1` merges). The API is a thin layer over the same control folder, so the CLI, the UI and a hand-edited file all behave the same.

## 1. What exists today

- A round in `Simulation.step()` (`sim/engine.py`): (1) compute x, solve Nash prices, profits; (2) update stocks; (3) firm LLMs write moves in parallel; (4) with `dm.enabled`: narrator, die check, mapper, code-priced effects (`sim/dm.py`); legacy: generator and evaluator LLMs; (5) decision model gives probabilities; (6) one scenario is sampled and applied; exogenous variables grow; round files and export are written.
- After each round the whole `Simulation` is pickled to `runs/<id>/checkpoint.pkl`, and `run.py --resume <run_dir>` continues it.
- Exogenous state per market (`cfg.markets[*]`): `expenditure`, `growth_pct_yr`, `input_cost_index`, `tariff_pct` (per firm, ad valorem on marginal cost: `c * input_cost_index * (1 + tariff/100)`), `fx_usd_per_eur` with per-firm `fx_exposure`, `interest_rate_pct_yr`. Scenario effects can already change them (`EXO_TARGETS` in `sim/effects.py`), and changes go to `state.exogenous_log`.
- Firm x inputs (`X_TARGETS`): marginal cost, appeal, capacity, market access, fixed cost, plus the wildcard. Scenario effects change them as permanent `mul`/`add` modifiers.

So the hooks exist: a shock is an exogenous effect applied outside the scenario draw, and a human move is a replacement for one `call_json("firm:..")` result.

## 2. The intervention record

```json
{"id": "iv-001", "round": 6, "at": "round_start", "kind": "shock",
 "market_id": "M1", "firm_id": "F1", "target": "tariff_pct", "op": "add", "value": 15,
 "duration_rounds": null, "headline": "US raises duty on EU separators to 15%", "note": "demo shock"}

{"id": "iv-002", "round": 6, "at": "moves", "kind": "move", "firm_id": "F1",
 "move": "Open a US assembly line to avoid the duty; budget EUR 20M over the year.",
 "rationale": "Tariff is expected to last", "budget_eur_m": 20, "skip_llm": true}
```

Fields:

| field | values | meaning |
|---|---|---|
| `round` | int, or `"next"` (live only) | round the intervention takes effect in |
| `at` | `round_start`, `moves`, `review`, `round_end` | pause point where it is applied (section 3) |
| `kind` | `move`, `shock` | |
| `firm_id` | `F1`.. or `"*"` | `"*"` = all firms (one record each in the log) |
| move: `move`, `rationale`, `budget_eur_m` | same fields the firm LLM returns | validated by the same `validate_firm_dm` |
| move: `skip_llm` | bool, default true | at `moves`, do not call the LLM for that firm (saves cost); at `review` the LLM move is already written and is replaced |
| shock: `target` | `tariff_pct`, `input_cost_index`, `fx_usd_per_eur`, `interest_rate_pct_yr`, `growth_pct_yr`, `expenditure`; or a firm x input (`marginal_cost`, `appeal`, `capacity`, `market_access`, `fixed_cost`); or `wildcard` (one-off cash, named cause, capped) | |
| shock: `op` | `set`, `add`, `mul` | `set` is new; scenario effects only have `add`/`mul` |
| shock: `duration_rounds` | null = permanent, or N | temporary shocks are undone after N rounds (the engine stores the exact delta) |
| shock: `headline` | optional text | added to that round's public news, so firm LLMs and the narrator can react |

The engine fills in `source: "human"`, `applied_round`, `applied_at`, the before and after values, and `origin` (`plan` or `live`).

## 3. Pause points

Pausing is allowed only between steps, never inside an LLM call or inside the DM chain (narrator to mapper), because an edit there would skip the pricing.

| point | when | what a human can do there |
|---|---|---|
| `round_start` | before x and prices of round t | shocks that hit round t's prices and profits |
| `moves` | after the stock update, before firm LLMs | write moves for one or all firms (LLM skipped for those) |
| `review` | after the LLM moves, before the DM | read the LLM moves, replace any of them |
| `round_end` | after the scenario is applied and round files are written | look at results; shocks queued for round t+1 |

Timing rule for shocks: a shock at `round_start` of round t changes round t's prices. A shock at `round_end` of round t is the same as `round_start` of t+1. Firm-input shocks (`marginal_cost` etc.) are permanent modifiers, as for scenario effects.

## 4. How pausing works

### 4.1 Preset

`run.py --pause-at 6:moves --pause-at 9:round_start`, or `"control": {"pause_at": ["6:moves"]}` in the config. Also `--pause-every-round moves` for a fully hands-on game. Planned interventions from `--interventions plan.json` do not need a pause: they apply on their own at their round and point.

### 4.2 On the fly

While the run is going: `python ctl.py runs/<id> pause`. This writes `runs/<id>/control/pause`. The engine checks the folder at every pause point (a few file reads, no measurable cost), so it stops at the next point it reaches. In the worst case that is one LLM step later, a few seconds. `ctl.py pause --at review` stops only at that kind of point.

### 4.3 While paused

The engine writes `control/status.json`:

```json
{"state": "paused", "round": 6, "at": "moves", "since": "2026-11-28T17:40:02Z",
 "view": "control/view_r006_moves.json", "accepts": ["move", "shock"]}
```

`view_*.json` holds what a human needs to decide: the public view, every firm's private view (stocks, x, cash headroom), and at `review` the LLM moves. The human then adds interventions and resumes:

```
python ctl.py runs/<id> status
python ctl.py runs/<id> move F1 "Open a US assembly line..." --budget 20
python ctl.py runs/<id> move all "Cut prices 5% to defend share" --budget 0
python ctl.py runs/<id> shock tariff_pct add 15 --firm F1 --headline "US duty on EU separators"
python ctl.py runs/<id> resume
```

Each command writes one JSON file to `control/inbox/` (written to a temp name, then renamed, so the engine never reads half a file). On resume the engine reads the inbox in file-name order, validates each record, moves it to `control/applied/` or `control/rejected/` with a reason, and continues.

Two pause modes, set by `control.pause_mode`:

- `wait` (default): the process sleeps in a loop (0.5 s) until `control/pause` is gone. Good for a live demo on a laptop.
- `exit`: at the pause point the engine saves a checkpoint and exits with code 3. You add interventions, then `run.py --resume runs/<id>`. Good for cloud runs and for pauses that last hours. Exit happens only at a round boundary (`round_end`, which is the same moment as the next `round_start`), where the existing checkpoint is already complete. To change round t+1's moves, pause at the end of round t and queue `move` records for `round: t+1, at: moves`; on resume they apply there. Nothing is lost or paid twice.

### 4.4 From a UI

See section 5. The UI calls `POST /runs/<id>/pause`, reads `GET /runs/<id>/status` until it says `paused`, shows the firm view, posts moves or shocks, then `POST /runs/<id>/resume`.

### 4.5 Options considered

| option | for | against | verdict |
|---|---|---|---|
| control folder polled at pause points | no dependencies, works with the CLI, a page or a hand-edited file, survives crashes, easy to log | needs a polling loop while paused | **recommended core** |
| HTTP endpoint inside the engine | page-friendly | threads in the engine, harder to test, dies with the run | no: the API runs as its own process over the folder |
| HTTP API process over the folder (`serve.py`) | UI-friendly, engine stays simple, CLI and UI see the same state | one more process | **recommended UI interface** |
| interactive terminal prompt (`input()`) | simplest | blocks headless and cloud runs, nothing to log or replay | no |
| checkpoint, edit pickle, resume | already exists | pickles are not human-editable | use only as `pause_mode: exit` with interventions in files |
| signal (SIGUSR1) to pause | instant | not on Windows, can land inside an LLM call | no |

## 5. UI interface (HTTP API)

`python serve.py --port 8765` (stdlib `http.server` plus a thread per run; no new dependencies). It is a separate layer: it starts the sim as a child process (`run.py ...`), and steers it only by writing the control folder and reading `status.json` and `export/`. If the server dies, the run keeps going; if the run dies, the server reports `failed`.

Rules: JSON in and out, protocol name `supergut-sim-control` version 1.0 (same stability rule as the output protocol), CORS open for `localhost` origins so a page on another port can call it, no auth (local use only; bind to 127.0.0.1 by default). Every error is `{"error": "<code>", "message": "..."}` with HTTP 400, 404 or 409.

### 5.1 Endpoints

| method and path | body | returns |
|---|---|---|
| `GET /runs` | | `runs/index.json` plus live status of each run |
| `POST /runs` | `{"config": {...overrides}, "rounds": 12, "mock": true, "pause_at": ["1:moves"], "interventions": [...], "run_id": "opt"}` | `201 {"run_id", "status_url"}` |
| `GET /runs/<id>/status` | | status object (5.2) |
| `POST /runs/<id>/pause` | `{"at": "moves"}` optional (default: next point) | `202` status; becomes `paused` at the next point |
| `POST /runs/<id>/resume` | | `202`; `409 not_paused` if running |
| `POST /runs/<id>/stop` | | ends after the current round, export marked `complete` with `stopped_early: true` |
| `GET /runs/<id>/view` | | while paused: the decision view (5.3) |
| `POST /runs/<id>/moves` | one move or `{"moves": [...]}`; `firm_id: "*"` for all firms | `200 {"accepted": [...], "rejected": [...]}` with per-record reasons |
| `POST /runs/<id>/shocks` | one shock record or a list | same as moves |
| `GET /runs/<id>/interventions` | | queued, applied and rejected records |
| `DELETE /runs/<id>/interventions/<iv_id>` | | removes a queued (not yet applied) record |
| `POST /runs/<id>/preview` | a list of queued moves and shocks | optional, later: next-month profit change per firm, from the existing `impact_preview` (code only, no LLM, nothing applied) |
| `GET /runs/<id>/export/<file>` | | any file of `export/` (output protocol), so the UI loads results from the same server |
| `GET /runs/<id>/events` | | optional: Server-Sent Events stream of status changes; polling `status` every second is enough |

Records posted to `moves` and `shocks` use the schema in section 2. The server validates them (firm exists, `at` allowed at the current pause point, budget a number, target allowed) before writing them to the inbox, so the UI gets an error at once; the engine validates again when it applies them.

### 5.2 Status object

```json
{"protocol": "supergut-sim-control", "protocol_version": "1.0", "run_id": "demo_01",
 "state": "running | pausing | paused | complete | failed | stopped",
 "round": 6, "rounds_total": 12, "at": "moves",
 "paused_since": "2026-11-28T17:40:02Z",
 "accepts": ["move", "shock"], "firm_ids": ["F1", "F2", "F3"],
 "queued": 2, "llm_cost_usd": 0.004, "export_updated": "2026-11-28T17:39:58Z"}
```

`pausing` means a pause was asked and the engine has not reached a point yet. `accepts` tells the UI which forms to enable at this point: `move` at `moves` and `review`, `shock` at all four.

### 5.3 Decision view (what the move form needs)

`GET /runs/<id>/view` while paused:

```json
{"round": 6, "at": "moves",
 "public": {"markets": {...}, "last_round_moves": {...}, "news": [...]},
 "firms": {"F1": {"private": {"stocks": {...}, "x": {...}, "cash_eur_m": 81.2, "headroom_eur_m": 52.3,
                              "open_projects": [...]},
                  "llm_move": null,
                  "price_list": "text the firm LLM sees: EUR per % change of each input"}},
 "limits": {"move_max_words": 60, "budget_max_eur_m": 52.3},
 "shock_targets": {"exogenous": ["tariff_pct", "input_cost_index", "fx_usd_per_eur", "interest_rate_pct_yr", "growth_pct_yr", "expenditure"],
                   "firm_inputs": ["marginal_cost", "appeal", "capacity", "market_access", "fixed_cost"]}}
```

At `review`, `llm_move` holds the LLM's move so the UI can show it and offer "replace". The view gives the human the same information a firm LLM gets (plus the other firms' private views, since the human is the operator), so a human move is written from the same facts.

### 5.4 A typical UI flow

1. `POST /runs` with `pause_at: ["1:moves"]`, or start without pauses and press Pause later.
2. Poll `GET /status`. When `state` is `paused`, load `GET /view` and show a form per firm (move text, rationale, budget) plus a shock form (target, firm, op, value, duration, headline).
3. `POST /moves` and `POST /shocks`; show rejections inline.
4. `POST /resume`. Charts refresh from `GET /export/timeseries.json` and `rounds.json` after each round (`export_updated` changes).
5. The round card in `rounds.json` shows "human move" and "shock" badges (section 8).

## 6. Human moves use the same pricing

- A human move is a dict `{move, rationale, budget_eur_m}`, the same shape as the firm LLM's reply. It goes through `validate_firm_dm`, then `gm.normalise` (budget parsed and capped at cash headroom), the narrator, the die check, the mapper and the code price list, exactly like an LLM move. The decision model sees it like any other move. So a human cannot buy more than the price list gives for the budget, and cannot spend cash the firm does not have.
- The narrator and the decision model are **not** told a move is human, so they treat it the same. The source shows only in logs and the export.
- With the DM off (legacy generator and evaluator), the evaluator can still hand out unpriced effects. That is a known flaw for LLM moves too. Recommendation: allow human moves only when `dm.enabled` is true, and refuse them otherwise with a clear message.
- Not offered: forcing a scenario, setting probabilities, or writing effects directly. Each would hand out free effects.

## 7. Shocks

- Exogenous shocks are applied by a new `apply_shock()` that reuses the exogenous branch of `apply_effects` and adds `op: set` and `duration_rounds`. Example: firm A tariff from 0 to 15% means `{"target": "tariff_pct", "firm_id": "F1", "op": "set", "value": 15}`; with the calibrated pass-through of about 0.9, A's price rises by roughly 13% and it loses share to B and C.
- Firm-input shocks (`marginal_cost`, `capacity`, ...) model outside events such as a supplier fire. They become permanent modifiers like a scenario's `external` line, but the DM's 10% cap (`dm.external_max_pct`) does not apply, because the human chose them on purpose. They are labelled `source: human` everywhere.
- Shocks never change cash, customer base or knowledge stocks directly. A cash hit is a shock on `wildcard` with a named cause, under the existing 0.25-months-of-revenue cap. (Open: whether the human may lift that cap.)
- Shocks do not draw random numbers, so they do not shift the random stream by themselves.
- Data paths: a small loader can turn a CSV path (for example `tariff_schedule.csv`) into a list of `set` shocks, one per month. That gives a "real tariff path" run with no new engine code.
- Public info: a tariff is already in the public view (`markets.tariff_pct`); `headline` adds a news line. Firm-input shocks are private to the firm unless a headline is given.

## 8. Logging, export and replay

- `rec["interventions"]` in each `round_NNN.json`: every applied or rejected record with before and after values.
- New `export/interventions.json` and `.csv` (one row per record: round, at, kind, firm, target, op, value, before, after, origin, status, reason).
- `decisions.csv/json` gain `move_source`: `llm`, `human` or `fallback`. `rounds.json` story lines say "Human set F1's move" and "Shock: F1 tariff 0 -> 15%". `manifest.json` gains `interventions: {moves, shocks, rejected}` and `controls_used: true/false`. The run report shows a "Human interventions" section and marks those rounds.
- `runs/<id>/interventions_applied.json` is the full list in apply order. `run.py --config runs/<id>/config.json --interventions runs/<id>/interventions_applied.json` replays the run: exact with `--mock`, same code randomness with live LLMs (LLM text itself is not deterministic).
- Live records are rewritten with their actual `round` and `at` when applied, so a replay does not need the pauses.

## 9. Counterfactual branches (small add-on)

For the demo, "same history, but the tariff hits in round 6" is the strongest use. Keep a checkpoint per round (`checkpoint_r005.pkl`, a few MB each) and add `run.py --fork runs/<id> --from-round 5 --run-id <id>_tariff --interventions shock.json`. The fork's manifest names its parent run and round, so the report can draw both lines. Recommended, but after the core.

## 10. Off by default and safety

- Config: `"control": {"enabled": false, "pause_at": [], "pause_mode": "wait", "interventions": [], "poll_s": 0.5}`. With `enabled: false` and no `--interventions`, `--pause-at` or `ctl.py`, the engine never looks at the folder. (`--pause-at` or `--interventions` turn it on.)
- Tests: a seed snapshot test (run with no controls equals today's output, byte for byte on the export); human move priced the same as an identical LLM move; budget above cash is capped; tariff shock moves prices in the expected direction (reuse the pre-registered shock tests in `docs/testing/shock-tests.md`); temporary shock is undone exactly; malformed inbox files go to `rejected/` and do not stop the run; replay from `interventions_applied.json` reproduces a mock run.
- Bad input never stops the run: an invalid record is rejected with a reason and logged.

## 11. Build plan

1. `sim/control.py`: record schema and validation, inbox reader, pause loop, `status.json` and views (about 200 lines).
2. Engine: four `self._control_point(t, "...")` calls in `step()`, `apply_shock()` with `set` and durations, human move substitution before the DM, `rec["interventions"]`.
3. `ctl.py` CLI; `run.py` flags `--interventions`, `--pause-at`, `--pause-mode`.
4. `serve.py` HTTP API (section 5) with tests that drive a mock run through pause, move, shock and resume.
5. Export, report and output-protocol doc updates.
6. Tests above.
7. Later: `preview` endpoint, SSE events, `--fork`, CSV path loader.

This touches `engine.py` and `run.py`, which the backend thread is changing on `dm-slice1`, so the build should start from `dm-slice1` after it merges.

Notes from the backend thread (2026-11-28): with the DM on, `step()` hands over to `_step_dm()` after collecting moves, so the `review` point and human-move substitution sit between move collection and `self.gm.run`; human moves are passed to the DM as `budget_raw` (EUR M), the key `validate_firm_dm` produces from `budget_eur_m`; any pause or inbox state kept on the `Simulation` must be picklable, because `run()` checkpoints after every round; `move_source` goes next to the new `dm_*` fields in the decisions export, and `sim/report.py` can show interventions as a row in its month grid. This thread owns the control hooks in the engine.

## 12. Open questions for Tuomas

1. Pause mode default: `wait` (live demo) or `exit` (checkpoint and resume)? Recommended: `wait`, with `exit` available.
2. Human moves only with the DM on? Recommended: yes.
3. May a human shock exceed the wildcard cap or the DM's 10% outside-event cap? Recommended: exogenous variables unlimited, firm inputs uncapped but labelled, wildcard keeps its cap.
4. Build the counterfactual fork now or later? Recommended: right after the core.

Decided 2026-11-28 (Tuomas: "go ahead" with the recommendations): `wait` is the default pause mode, human moves need the DM, exogenous shocks are unlimited, firm-input shocks are uncapped but labelled, the wildcard keeps its cap. The fork is not built yet.

## 13. As built: differences and details

- **Not built yet:** `POST /runs/<id>/preview`, the `events` stream (poll `status`), `--fork`, the CSV path loader.
- **`duration_rounds`** works for exogenous targets only. Firm-input shocks are permanent, like a scenario's outside event, and a record asking for a duration on them is rejected.
- **Exit mode** exits only at `round_end`. A pause at another point in exit mode waits instead.
- **Market-wide variables** (`input_cost_index`, `fx_usd_per_eur`, `interest_rate_pct_yr`, `growth_pct_yr`, `expenditure`) are one record whatever `firm_id` says. `tariff_pct` without a firm applies to every firm.
- **Live records without a round** apply at the next point that accepts their kind (and their `at`, if given). A record whose point has passed (for example after a resume) moves to the next such point and is marked `late`.
- **Cancel:** an inbox record `{"kind": "cancel", "id": "iv-003"}` removes a queued record (and its `*` copies). `DELETE /runs/<id>/interventions/<id>` writes one.
- **Stop:** `POST /runs/<id>/stop` (or a `control/stop` file) ends the run after the current round; status `stopped`, export `complete` with fewer rounds.
- **Two moves for one firm at one point:** the later wins; the earlier is logged `superseded`.
- **Headlines** go to the firm LLMs (`public.news`) and the narrator (`news`) for that round. Without headlines the prompts are byte-identical to a run without controls (tested).
- **Mock runs** can be resumed when the DM is on (the mock DM is deterministic); legacy mock runs still cannot.
- **Logs:** `control/interventions.json` (queued and handled), `runs/<id>/interventions_applied.json` (replay plan), `rec["interventions"]` in each round file, and the export files in [output-protocol.md](output-protocol.md). The run report gets a "Human interventions" section.
- **Tests** (`tests/test_control.py`, 17): no-records run equals a run with controls off; a human move gets the same allotment, odds and effects as the same LLM move; over-cash budgets are capped; moves rejected without the DM; all-firm moves skip every firm LLM; a 15% tariff raises F1's price 10-16% and cuts its share; a market-wide shock applies once; a temporary shock is undone exactly; bad records and unreadable inbox files are rejected without stopping the run; replay from the applied log reproduces prices and moves; wait-mode pause with a live move; exit mode and resume; stop; CLI; HTTP API through pause, move, shock, resume and export.
