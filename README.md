# Market simulation

A monthly simulation of competing firms, combining an economic model with language-model agents and a pluggable transition scorer.

The backend solves prices using a Bertrand–Nash game, updates profits and firm stocks, then asks language-model agents to propose strategic moves and possible consequences. A decision-model interface scores the proposed scenarios before the simulation applies an outcome and advances to the next month. Uniform, random, and HTTP scorer stubs are included; a trained scorer can be connected separately.

## Quick start

```bash
cd sim-backend
pip install numpy scipy requests jsonschema pytest

# Run locally without model calls or credentials.
python run.py --mock --rounds 3

# Run with live language-model agents.
OPENROUTER_API_KEY=... python run.py --rounds 3

# Run the backend tests.
python -m pytest tests
```

See the [backend README](sim-backend/README.md) for configuration and the decision-model interface.

## Documentation

All documentation is indexed in [docs/README.md](docs/README.md). The main entries:

- [Technical specification](docs/technical-spec.md): interfaces, simulation loop, equations, and parameters.
- [Decision-model handoff](docs/decision-model-handoff.md): for the scorer builder. Inputs, outputs, plug-in and on/off switch.
- [Output protocol](docs/output-protocol.md): for the demo builder. The `runs/<run_id>/export/` files and every field.
- [Dungeon-master spec](docs/dm-spec.md): build spec for code-priced moves, die checks and pass criteria.
- [Economic model design](docs/economic-model-design.md): modelling choices and supporting literature.
- [Testing](docs/testing/): shock tests and the review of the live language-model runs.
- [Vireon dataset guide](docs/vireon-dataset-guide.md): the case data, its traps and file map.
- [Research notes](docs/research/): reviews behind the simulation design; [ideation](docs/research/ideation/) holds proposals not yet built.
- [Archive](docs/archive/): superseded designs, kept for history.
- **Strategic Decision Simulation with Language Models and Learned Transition Scoring:** [PDF](docs/strategic_decision_simulation.pdf) · [LaTeX source](docs/strategic_decision_simulation.tex). A half-page note describing the proposed scoring interface and the causal-scenario data-generation pipeline.

The technical note documents dataset generation and a proposed scorer. It does not report a trained scorer, calibrated outcome probabilities, or measured performance improvements.
