# Market simulation

A month-by-month simulation of competing firms. An economic model sets prices and profits. Language-model firms propose strategic moves. A "dungeon master" (DM) rolls a d20 for each move against its difficulty and writes 4 possible versions of what happens next. A separate decision model ([Project CALM](docs/project-calm.md)) says how likely each version is. One version is drawn, and the next month begins.

The case is Vireon, a fictional EU pump maker facing US tariffs. All code is in [`sim-backend/`](sim-backend/).

## How it works

Each round is one month. A round runs these steps in order:

1. **Price layer (no LLM).** The firms play a Bertrand-Nash price game with differentiated products (CES demand). Code solves for every firm's price at once from each firm's current traits: marginal cost, product appeal, capacity, market access and fixed cost. This gives sales, profit and cash. The tariff and FX rate enter through unit cost. Code: `sim/market.py`.
2. **Stocks.** Slow-moving firm state changes here: capacity, knowledge (R&D), customer base and cash. Investments arrive after a delay. The firm's traits are computed from its stocks, so a move pays off by changing a stock or a trait.
3. **Firm LLMs.** Each firm's language model reads the public information (prices, market data, last round's moves) and its own private state, then writes a move in plain text with a budget.
4. **The dungeon master.** The DM plays the role a D&D game master plays. A rater LLM sets how hard each move is (a d20 difficulty class), and code rolls a d20 for each move against it: success, success at a cost, partial or failure. Knowing those outcomes, a narrator LLM writes 4 scenarios of what happens next (one quiet, one tail event), and code prices what each costs and earns. Code bounds every number the LLMs propose. Outside events (tariff changes, policy uncertainty, anti-dumping duties, supply disruptions, EU retaliation) come from a written pool with sourced probabilities. The LLM only narrates the event that is drawn. Code: `sim/dm.py`, `sim/events.py`, numbers in `sim/data/dm_params.json`.
5. **The decision model.** A separate model, which you plug in, gives a probability to each of the 4 scenarios. It never sees the difficulty or the dice. The default stub gives equal odds. The friend's model, [Project CALM](docs/project-calm.md), can be attached over HTTP. If the model fails, the round falls back to the stub and logs it, so the run never stops.
6. **Apply.** One scenario is drawn from those probabilities, and its effects are applied to stocks and traits. Then the next round starts.

**Human controls (optional).** You can pause a run at set points, add your own move for a firm, or inject a shock, through `ctl.py` on the command line or the HTTP API in `serve.py` (which a demo UI uses).

**Calibration (optional).** `calibrate.py` fits the price layer alone (no LLMs) to the Vireon data. Its results are never applied to a run unless you pass them in.

**Outputs.** Each run writes `runs/<run_id>/`. Its `export/` folder holds clean JSON files for a UI, and `tools/report_run.py` makes a readable report.

## Quick start

```bash
cd sim-backend
pip install -r requirements.txt

python run.py --mock --rounds 3                 # no LLM calls, no key needed
OPENROUTER_API_KEY=... python run.py --rounds 3 # live LLM firms
OPENROUTER_API_KEY=... python run.py --config configs/dm_dynamics.json  # live, with the full DM
python -m pytest tests                          # tests, mock LLM only
```

The same tests run on GitHub for every pull request and every push to main (`.github/workflows/tests.yml`).

**How-tos:** [run calibration and read its outputs](docs/howto.md#1-run-calibration-mode), and [attach a decision model](docs/howto.md#2-attach-a-decision-model) (a Python class, an HTTP service, or Project CALM, checked with `tools/verify_calm.py`).

## Main UI

The main UI is the demo page [MarketSimulation.html](MarketSimulation.html), served by `market_server.py` with the live simulation embedded. To run it with the local simulator and the Project CALM bridge, see [Market dashboard](docs/market-dashboard.md).

## Where to find documentation

Everything is indexed in [docs/README.md](docs/README.md). Pick by what you need:

| You want to | Read |
| --- | --- |
| Understand the sim: every variable, what affects it and what can change it | [Simulation variables](docs/sim-variables.md) (start here) |
| Know how the DM decides scenarios, costs and difficulty, including everything code does on its own (fallbacks, caps, retries, random draws) | [How the DM works](docs/dm-overview.md) |
| Build or attach a decision model | [How-to](docs/howto.md#2-attach-a-decision-model), then [decision-model handoff](docs/decision-model-handoff.md) for every field; [Project CALM](docs/project-calm.md) for the friend's model |
| Run or change the main UI | [Market dashboard](docs/market-dashboard.md) (`market_server.py`, the pages, the API) |
| Build another UI on the backend | [Output protocol](docs/output-protocol.md) (export files), [demo live hookup](docs/demo-live-hookup.md) and [control protocol](docs/control-protocol.md) (live runs, pause, inject) |
| Calibrate the price layer | [How-to](docs/howto.md#1-run-calibration-mode), then [calibration mode](docs/calibration.md) for the method and results |
| Change a setting | [Configuration reference](docs/config-reference.md): every config key, DM parameter and CLI flag |
| See the equations and the round loop | [Technical specification](docs/technical-spec.md) |
| See why each modelling choice was made, with literature | [Economic model design](docs/economic-model-design.md) |
| Check test results | [Testing](docs/testing/) (shock tests, live-run review, audits) |
| Use the case data | [Vireon dataset guide](docs/vireon-dataset-guide.md) |
| Read background research or unbuilt ideas | [Research](docs/research/), [ideation](docs/research/ideation/), [archive](docs/archive/) |

The Markdown in this repo is the current version. Online copies of some docs may lag behind.

**Paper:** *Strategic Decision Simulation with Language Models and Learned Transition Scoring* ([PDF](docs/strategic_decision_simulation.pdf), [LaTeX](docs/strategic_decision_simulation.tex)). It describes the proposed scoring interface and the data pipeline. It does not report a trained scorer, calibrated outcome probabilities or measured gains.

## Project CALM scorer

[Project CALM setup and handoff](docs/project-calm.md) covers the public 30M head, MLX inference on Apple Silicon, context caching and LoRA/head switching. The simulation bridge is opt-in, and its scores are experimental and not calibrated for market outcomes. Weights live in [Toivo31/Project-CALM](https://huggingface.co/Toivo31/Project-CALM).
