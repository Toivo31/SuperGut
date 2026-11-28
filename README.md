# Market simulation

A monthly simulation of competing firms, combining an economic model with language-model agents and a pluggable transition scorer.

The backend solves prices using a Bertrand–Nash game, updates profits and firm stocks, then asks language-model agents to propose strategic moves and possible consequences. A decision-model interface scores the proposed scenarios before the simulation applies an outcome and advances to the next month. Uniform, random, and HTTP scorer stubs are included; a trained scorer can be connected separately.

## Quick start

```bash
cd sim-backend
pip install -r requirements.txt

# Run locally without model calls or credentials.
python run.py --mock --rounds 3

# Run with live language-model agents.
OPENROUTER_API_KEY=... python run.py --rounds 3

# Run the backend tests (mock LLM only, no key needed).
python -m pytest tests
```

The same tests run on GitHub for every pull request and every push to main (`.github/workflows/tests.yml`).

See the [backend README](sim-backend/README.md) for configuration and the decision-model interface.

## Interactive dashboard

The browser prototype is in [MarketSimulation.html](MarketSimulation.html). To run it with the local simulator and Project CALM bridge, see [Market dashboard setup](docs/market-dashboard.md).

## Documentation

All documentation is indexed in [docs/README.md](docs/README.md). The main entries:

- [Technical specification](docs/technical-spec.md): interfaces, simulation loop, equations, and parameters.
- [Decision-model handoff](docs/decision-model-handoff.md): for the scorer builder. Inputs, outputs, plug-in and on/off switch.
- [Output protocol](docs/output-protocol.md): for the demo builder. The `runs/<run_id>/export/` files and every field.
- [Dungeon-master spec](docs/dm-spec.md): build spec for code-priced moves, die checks and pass criteria.
- [Calibration mode](docs/calibration.md): optional strategy-off fit of the price layer to the Vireon data (`sim-backend/calibrate.py`).
- [Economic model design](docs/economic-model-design.md): modelling choices and supporting literature.
- [Testing](docs/testing/): shock tests, the review of the live language-model runs, and the spec and code audit.
- [Vireon dataset guide](docs/vireon-dataset-guide.md): the case data, its traps and file map.
- [Research notes](docs/research/): reviews behind the simulation design; [ideation](docs/research/ideation/) holds proposals not yet built.
- [Archive](docs/archive/): superseded designs, kept for history.
- **Strategic Decision Simulation with Language Models and Learned Transition Scoring:** [PDF](docs/strategic_decision_simulation.pdf) · [LaTeX source](docs/strategic_decision_simulation.tex). A half-page note describing the proposed scoring interface and the causal-scenario data-generation pipeline.

### Pending in open pull requests

These documents are not on main yet:

- [Control protocol](https://github.com/Toivo31/SuperGut/pull/7) (`docs/control-protocol.md`): design for pausing a run, writing a firm's move by hand, injecting shocks, and the API a UI uses.
- [Dungeon master, Slice 1](https://github.com/Toivo31/SuperGut/pull/9) (`docs/dm-results.md`): the code for the dungeon-master spec behind `dm.enabled`, its results, and a 50-round live example run.

The technical note documents dataset generation and a proposed scorer. It does not report a trained scorer, calibrated outcome probabilities, or measured performance improvements.

## Project CALM scorer

[Project CALM setup and handoff](docs/project-calm.md) covers the public 30M head,
MLX inference on Apple Silicon, context caching, and paired LoRA/head switching.
The simulation bridge is opt-in; its scores are experimental and uncalibrated for
market outcomes. Weights live in [Toivo31/Project-CALM](https://huggingface.co/Toivo31/Project-CALM).
