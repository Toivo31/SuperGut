# Hooking the live simulation up to the demo UI

For anyone building a UI on the backend's control API. The main UI (`MarketSimulation.html`) does not use this: it runs through `market_server.py`, which wraps the engine directly ([market-dashboard.md](market-dashboard.md)). Project CALM also defaults to port 8765, so pick another port for `serve.py` when both run. It shows how to start a live run, attach the UI, pause it, enter a firm's move or an outside shock, and draw the results. Field-level detail lives in two specs: [control-protocol.md](control-protocol.md) (steering a run) and [output-protocol.md](output-protocol.md) (what a run writes).

**In short:** run `python serve.py` next to the UI. The UI talks to one local HTTP API. `POST /runs` starts a run. `GET /runs/<id>/status` is polled once a second. `POST /pause`, `POST /moves`, `POST /shocks` and `POST /resume` steer it. All charts come from `GET /runs/<id>/export/<file>`. The UI never imports Python or touches the engine.

## 1. Start the server

```bash
cd sim-backend
pip install -r requirements.txt
python serve.py --port 8765          # binds to 127.0.0.1; CORS is open for localhost pages
```

For live LLM runs the OpenRouter key must be in `sim-backend/.openrouter_key` (git-ignored) or in `OPENROUTER_API_KEY`. Mock runs need no key and cost nothing, so use them while building the UI.

## 2. Start a run from the UI

```http
POST /runs
{"run_id": "demo_01", "rounds": 12, "mock": false, "dm": true,
 "pause_at": ["1:moves"],
 "config": {}}
```

- `mock: true` uses canned LLM replies (free, about a second per round). `mock: false` is the live model.
- `dm: true` turns on the dungeon master, which prices every move (human or LLM) the same way. Keep it on.
- `pause_at` is optional. `"1:moves"` stops before the firms decide in month 1, so the user can type F1's move straight away. Leave it out to run freely and pause later.
- `config` takes any override from `sim/config.py`, for example `{"n_firms": 3, "strategy": {"preview_horizon_months": 0}}` for faster rounds.

The reply is `201 {"run_id": "demo_01", "status_url": "/runs/demo_01/status"}`.

## 3. Watch it

Poll `GET /runs/demo_01/status` every second:

```json
{"state": "running", "round": 4, "rounds_total": 12, "at": "review",
 "accepts": ["move", "shock"], "firm_ids": ["F1", "F2", "F3"], "export_updated": "2026-11-28T18:40:02Z"}
```

`state` is one of `starting`, `running`, `pausing`, `paused`, `complete`, `stopped` or `failed`. When `export_updated` changes, refetch the export files you draw from (section 6).

## 4. Pause and enter a firm's strategic move

1. **Pause button:** `POST /runs/demo_01/pause` (optionally `{"at": "moves"}`). The state goes to `pausing`, then to `paused` at the next of the four points in a round: `round_start`, `moves`, `review`, `round_end`.
2. **Show the decision screen:** `GET /runs/demo_01/view` returns the market (prices, shares, tariffs, news) and each firm's private view: cash, cash headroom, stocks, inputs, open projects, and the price list the firm LLM sees. At `review` it also has `llm_move`, what the LLM just decided, which the user can replace.
3. **Submit the move:**

```http
POST /runs/demo_01/moves
{"firm_id": "F1", "move": "Open a US assembly line to avoid the duty.", "budget_eur_m": 20, "rationale": "tariff looks permanent"}
```

Use `"firm_id": "*"` to set every firm's move at once. The reply lists `accepted` and `rejected` records, with reasons for any rejection, so you can show errors inline. The move replaces that firm's LLM, and its budget is capped at the firm's cash headroom. The DM then prices it like any LLM move, so it cannot hand out free effects.

4. **Resume:** `POST /runs/demo_01/resume`.

Enable the move form only when `accepts` contains `"move"` (at `moves` and `review`).

### Round-by-round mode ("Run next round" button)

Start the run with `"pause_every": ["moves"]` in `POST /runs`. It then stops before the firms decide in every round. The "Run next round" button is `POST /runs/<id>/resume`. Before pressing it the user can post moves or shocks, or post nothing so the LLMs decide. To stop after each round's results instead, use `"pause_every": ["round_end"]`.

## 5. Inject an outside event (shock)

At any pause point:

```http
POST /runs/demo_01/shocks
{"target": "tariff_pct", "firm_id": "F1", "op": "set", "value": 15,
 "headline": "US raises duty on F1's imports to 15%"}
```

| target | what it is | firm_id |
| --- | --- | --- |
| `tariff_pct` | ad valorem duty on the firm's unit cost | one firm, or omit for all |
| `input_cost_index`, `fx_usd_per_eur`, `interest_rate_pct_yr`, `growth_pct_yr`, `expenditure` | market-wide variables | not used |
| `marginal_cost`, `appeal`, `capacity`, `market_access`, `fixed_cost` | one firm's input, as an outside event (permanent) | required |
| `wildcard` | one-off money with a named cause, capped at 12 months of revenue | required |

- `op` is `set`, `add` or `mul`.
- `duration_rounds` makes a market-variable shock temporary.
- `headline` is shown to the firm LLMs and the narrator, so they can react.

A shock at `round_start` hits this month's prices. A shock at the other points hits next month's prices.

## 6. Draw the results

Everything is under `GET /runs/<id>/export/<file>` and is described in [output-protocol.md](output-protocol.md). The ones a demo needs most:

| file | use |
| --- | --- |
| `manifest.json` | run status, firms, rounds done, `controls_used`, intervention counts |
| `timeseries.json` | price, share, profit, stocks per month and firm (main charts) |
| `rounds.json` | story timeline: moves, `move_sources` (llm, human, fallback), the scenario drawn, and `interventions` lines such as "Human set F1's move: ..." |
| `decisions.json` | each firm's moves with `move_source` and the DM's odds and outcome |
| `scenarios.json` | the options each month with probabilities and which one happened |
| `interventions.json` | every human move and shock, applied or rejected |
| `report.html` | a ready-made run report, if you want to embed or link it |

A badge on rounds where `move_sources` has `human`, or where `interventions` is not empty, makes human input visible in the demo.

## 7. DM dynamics: outside events, ratings and the event pool

Turn it on with `sim-backend/configs/dm_dynamics.json` (`dm.enabled`, `dm.odds_model: "d20"`, `dm.dynamics.rater` and `dm.dynamics.events` true). Pass it as `"config"` in `POST /runs`, or use `--config` on the command line. Human moves and shocks work the same with it on.

**Where the outside-event pool lives.** There are two parts, both in `sim-backend/sim/`:

| What | File | Edit it to |
|---|---|---|
| The list of events and how each one fires | `events.py`: `POOL` (id, cause, what it affects, which parameters it uses) and `EventPool.draw()` (the hazard rule for each event) | add or remove an event type |
| Every number: probabilities, lags, effect sizes | `data/dm_params.json`: each entry has `value`, `label` (S sourced, S-dir sourced direction, U unverified lead, D design) and `source` | retune an event without touching code |

The pool in tier 1 has 5 events:
- `tariff_regime`: a Markov chain over +0, +10 and +25 pp;
- `uncertainty`: tariff changes become twice as likely;
- `ad_petition`: an anti-dumping petition, likelier after share growth, which may become a duty after 9 months;
- `supply_disruption`: capacity down and cost up for 1 to 6 months, likelier above 90% utilisation;
- `retaliation`: EU retaliation, after which a further US hike is likelier.

Code draws every event. The LLM only narrates the one that fired and never invents one.

**Adding an event, for example a new regulation.**
- *A one-off in the demo:* no code needed. Inject it as a shock (section 5), for example `tariff_pct set 25`, or a `fixed_cost` change for a compliance cost. It shows up in `interventions`.
- *A recurring random event:* add a `POOL` entry and a hazard block in `draw()` (copy `supply_disruption`), and put its numbers in `dm_params.json` with a label and a source. `tests/test_dynamics.py` fails if a parameter has no label or source. Effects must use the engine's targets (`tariff_pct`, `capacity`, `marginal_cost`, `fixed_cost`, `appeal`, `market_access`). A temporary effect needs a scheduled inverse.

**What the export gains:**
- `events.json`: one row per round, with what fired (`event_id`, `firm_id`, `text`), the regime state, and every draw (`mechanism`, `p`, `draw`, `outcome`). "Why did this fire?" always has a number.
- `ratings.json`: the DM's difficulty class and price multiplier for each move. With the rater on, these are no longer in the decision request, so read them here.
- `precedents.json`: the precedent book.
- `parameters_used.json`: every parameter the run read, with its label and source.

Suggested UI: an "outside events" strip per round from `events.json`, and a tooltip showing `p` for each event.

## 8. Without the UI

The same controls work from a terminal: `python run.py --dm --control --rounds 12`, then `python ctl.py runs/<id> pause`, `view`, `move F1 "..." --budget 20`, `shock tariff_pct set 15 --firm F1`, and `resume`. A planned script of moves and shocks can be given at the start with `--interventions plan.json`.
