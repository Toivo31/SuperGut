# SuperGut: market simulation

A monthly market simulation for the Atenos challenge (Vireon case, Aalto prompt strategy hackathon, Nov 2026).
Prices come from a Bertrand-Nash game solved in code; LLM firms propose strategic moves; an LLM game master writes
scenarios; an LLM evaluator maps them onto each firm's inputs; a trained decision model weighs the scenarios.

- `sim-backend/` - Python backend: run it, test it, plug in the decision model (see its README)
- `docs/` - all documentation; start at [docs/README.md](docs/README.md)
  - `docs/technical-spec.md` - how the backend works (decision-model interface, loop, equations, parameters)
  - `docs/decision-model-handoff.md` - for the decision-model builder: inputs, outputs, plug-in, on/off switch
  - `docs/output-protocol.md` - for the demo builder: the `runs/<run_id>/export/` files and every field
  - `docs/dm-spec.md` - dungeon-master build spec (code-priced moves, die checks, pass criteria)
  - `docs/economic-model-design.md` - every modelling choice, why, and the literature behind it
  - `docs/testing/` - shock tests and the review of the live LLM runs
  - `docs/vireon-dataset-guide.md` - the Vireon case data: story, traps, file map
  - `docs/research/` - literature reviews the design rests on; `docs/research/ideation/` - proposals not built (anti-gaming, borrowing, RL)
  - `docs/archive/` - superseded designs, kept for history

Quick start:

```
cd sim-backend
pip install numpy scipy requests jsonschema pytest
python run.py --mock --rounds 3                       # no LLM calls, no key needed
OPENROUTER_API_KEY=... python run.py --rounds 3       # live LLM calls via OpenRouter
```
