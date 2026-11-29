# Market dashboard

`market_server.py` serves two browser UIs for the same runs and connects each submitted move to the simulator in this checkout:

- **The demo page** at <http://127.0.0.1:8766/> (`MarketSimulation.html`). One page, Market round: a short story about Vireon and the live simulation snippet in a window, with Full screen. The old Setup and Market model pages are gone from the menu; the round log (exports and LLM calls) is still at `/#brief`, linked from the sim's Analysis → Exports.
- **The live simulation** at <http://127.0.0.1:8766/sim> (files in `ui/`). With `?embed=1`, as inside the demo page, it shows only a snippet in the Daylight theme: Vireon's four stocks and six inputs in a sidebar, a move box with a budget and Run month, and the live round as each step finishes. An Open full sim link at the top right opens the whole game at `/sim`.

The wrapper enables Project CALM as the scenario scorer; the separate CALM service must be running.

## The war-room UI

Each page has one job, and no action appears on two pages. Game-master controls live in a drawer on Command rather than on a page of their own:

| Page | What it is for |
|---|---|
| Command (default) | Play Vireon for one month. Your six inputs (read only) and what is coming up, the market map, your rivals and this month's news. The actions are **End month** and **Skip · hold course**; an empty move also holds course with a budget of 0. The **Game master** button pulls up a drawer over the map with four tabs: Rival moves (write a move for Firm 2 or Firm 3 instead of its AI), Shocks, Auto-run (separate from End month, with an optional fixed Vireon move) and Engine & status. Nothing is injected unless you add it there. |
| Round report | Opens after every month: Moves, Rolls (DC, d20, odds), Scenarios (with the one that happened) and Effects. While a month runs it shows the dungeon master's six steps live. Analysis → History reopens it for any past month. |
| Analysis | Read only: overview charts, firm comparison, a ledger per firm, history, market conditions, the event log, and exports (a link to the classic page). |
| Setup | Settings for a new run, and the only place that starts one. |
| Manual | One page per topic in four groups: Intro (the big picture and the oligopoly core), Rules and mechanics (a month step by step, budgets and odds, the ten numbers, the map, glossary), Technical (dungeon master, market engine, the decision model, outside events, who decides what) and Economics (the full model with equations, calibration and references, in `ui/econ.js`). |

The map has two views: **Territory** (an isometric grid where each firm's raised cluster, in its muted player colour, grows with market share, with a card per firm showing its six inputs as a radar and its four stocks as bars) and **Strategy space** (price against appeal × access, with equal-share lines).

**Themes.** Every colour, font, radius and shadow lives in `ui/theme.css` as a token inside a `[data-theme="…"]` block; components in `ui/app.css` and `ui/map.js` use only those tokens. To add a theme, copy a block, rename it, change the values and add it to `THEMES` in `ui/app.js`. The theme menu in the top bar switches between War room (default), Signal and Daylight. The variable definitions used by tooltips, dials, map cards and the Manual are in `ui/vars.js`. Colours follow one rule: each stock has its own colour (cash blue, knowledge violet, customers orange, plant green), and each input uses a shade of the stock that feeds it; the second input from the same stock is drawn hollow on the radar. The old `#gm` link opens the drawer on Command.

**Game-master decisions.** `POST /api/round` accepts `overrides: {"F2": {"move": "...", "budget": 15}}`. Those firms skip their AI for that month and the DM prices the written move like any other. F1 can be overridden only in an auto round. The response marks each move's `moveSource` as `human`, `game_master` or `llm`, and `dm[firm].roll` carries the d20 details.

**Starting values.** `POST /api/start {session, setup}` creates the run if needed and returns each firm's inputs and stocks before the next month, so the Command page shows numbers before month 1.

**Pausing.** The UI always stops between months. Stopping inside a month (after the moves, or before the market update) needs the control server in `docs/control-protocol.md`; this server does not offer it.

## Start it

Install the backend dependencies if needed:

```bash
cd sim-backend
python3 -m pip install -r requirements.txt
cd ..
```

Start the CALM inference service using the instructions in [Project CALM](project-calm.md), on its default port `8765`. Then, from the repository root, start the dashboard:

```bash
python3 market_server.py
```

Open <http://127.0.0.1:8766/> and leave the server running while using the UI. The dashboard runs the OpenRouter agents; configure `OPENROUTER_API_KEY` or `sim-backend/.openrouter_key` as described in the backend README. For canned firm, generator and evaluator replies, start with `python3 market_server.py --mock`; CALM still needs to be available at `8765`.

`PROJECT_CALM_URL` can point the CALM bridge at another prediction endpoint. The UI server listens on `8766`, separate from CALM's default `8765`.

## How it connects to the simulator

`market_server.py` wraps `Simulation.step()` directly (it does not go through `serve.py`). Each browser session is one run in `sim-backend/runs/ui_<session>/`, with the main dungeon master on (`configs/dm_dynamics.json`: d20 rulebook, rater, code-priced moves, payoff caps, build delays through stocks and the sourced outside-event pool). The player's move replaces F1's firm agent and is priced by the DM like any other move.

- **Budget.** Give the move a budget in EUR million (the Budget field, or an amount such as `40M` in the text). Without one the server asks for it, because the DM prices moves by their budget. Use `0` to hold course.
- **Models.** Pick the firm-agent model and the judge model (scenario writer, mapper, briefing, and the fallback rater used when the decision model can't rate moves) in the decision panel. `GET /api/models` lists the options with a rough cost per round. The default is Claude Haiku 5.5.
- **Restarts.** The run is checkpointed after every month, so a restarted server continues the same session.
- **Warning.** If a run ever has the DM off, the round outcome shows a warning.

## What the classic page shows and lets you do

- **What happened to each firm's move.** At the top of each round result: did the move work (success, success at a cost, partial, failure), what it cost, the odds of full success, and the real change it buys (for example "Product appeal +3.4% from round 14"), plus any hit from another firm or an event.
- **Scenario cards.** Each candidate scenario is a collapsed card with its probability, a one-line summary and an outcome badge per firm. Click it to open a full-width drawer with one column per firm: each funded change as now → after, % change and when it takes effect; the move cost as its own cash line; outside effects marked with their cause (a rival or an event); and the scenario's next-month profit change and long-run NPV. Funded lines show what the roll delivered, not the move's aim, so a failure reads as a failure.
- **Firm state.** Pick a firm to see its inputs x (unit cost, appeal, capacity, market access, fixed cost, wildcard money, tariff) this month and next month, its stocks (capacity, knowledge, customer base, cash), this month's result, what is in the pipeline, the change since last round, market-wide variables and a per-round history.
- **Auto-run.** Run 1 to 100 rounds where the agents decide for every firm, Vireon included. Stop ends the run after the current round. Live runs cost about $0.003 a round and take about a minute each with the DM.
- **Shocks.** Queue a manual shock for the start of the next round: a tariff (one firm or all), the input-cost index, market size, growth, FX, the interest rate, a permanent change to one firm's input, or one-off money (capped, needs a headline). "Random shock" fills the form from a list of plausible shocks. Shocks go through the control protocol's validation (`sim/shocks.py`); the round result lists the shocks applied.
- **Setup page** (`#setup`). Settings for the next new run, kept in the browser: the main run parameters, the outside-event pool (edit any probability or size, or switch an event off), the DM rulebook parameters, the full default config (read only) and a calibration toggle. Switching an event off sets its trigger odds to zero, so the other events keep their random numbers.
- **Calibration toggle.** Starts the run from the price layer fitted to the Vireon data with the strategy layer off (`sim/calibration`): σ 3.71 and utilisation 0.775. The fit is cached in `sim-backend/sim/data/vireon_calibration.json`; "Re-run calibration" refits it (about 20 s) when the Vireon CSVs are on the machine. Read [calibration](calibration.md) for its limits: at 0.775 utilisation the tariff pass-through is lower than at the default 0.60.

Server endpoints: `POST /api/round` (with `auto: true` for an agent round, and `setup` used when the run starts), `POST /api/shock` (queue or `cancel`), `GET /api/setup`, `POST /api/calibrate`. The helpers live in `market_setup.py`.

## Inference reuse and timing

The dashboard keeps each simulation alive between rounds and saves completed
round responses and company briefings. Reopening an already completed month does
not rerun inference. The browser sends moves to the Python server; model context
caches live in the inference services, not the browser.

CALM already keeps bounded in-memory caches for tokenization, embeddings, head
projections, and shared encoder prefixes. The bridge serializes state and moves
consistently. Identical contexts can hit the cache; changing monthly state needs
fresh encoding. Switching bundles or clearing/restarting CALM clears its caches.

The OpenRouter client reuses HTTP connections across rounds and parallel firm
calls. With `llm.prompt_cache: true` (default), Claude requests mark the system
instructions as a reusable five-minute prefix. Firm identity, prices, cash
headroom, and changing state stay outside that explicit breakpoint. A hashed
system-prompt ID keeps provider routing stable.
Other models use their provider's implicit caching. Cache hits depend on model
minimum token lengths, matching prefixes, and expiry; a short or changing firm
system prompt may have no hits. Disable the option to omit explicit markers and
routing hints. See [OpenRouter's caching rules](https://openrouter.ai/docs/guides/best-practices/prompt-caching).
Validation retries append only correction instructions, without duplicating the
original user context. Each request still obtains a fresh model response.

`POST /api/round` returns an `inference` object. `llm` lists per-role elapsed time
(including retries/backoff), prompt/completion tokens, cached read/write tokens,
and fallback status. `decision` contains CALM's service timing and cache counters
when the service reports them. These are also retained in round logs. Missing
provider cache counts appear as zero, which does not prove caching was disabled.
Check these counters on successive live rounds before claiming a speedup; tests
use fake model responses and do not measure provider latency or cache hit rates.
