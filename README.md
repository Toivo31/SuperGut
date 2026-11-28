# SuperGut: market simulation

A monthly market simulation for the Atenos challenge (Vireon case, Aalto prompt strategy hackathon, Nov 2026).
Prices come from a Bertrand-Nash game solved in code; LLM firms propose strategic moves; an LLM game master writes
scenarios; an LLM evaluator maps them onto each firm's inputs; a trained decision model weighs the scenarios.

- `sim-backend/` - Python backend: run it, test it, plug in the decision model (see its README)
- `docs/technical-spec.md` - interface for the decision model, loop, equations, parameters, open issues
- `docs/economic-model-design.md` - every modelling choice, why, and the literature behind it
- `docs/shock-tests.md` - shock predictions (committed before running) and their results
- `docs/llm-run-review.md` - first live LLM run: what went into and came out of each call, problems found, prompt tuning plan
- `docs/research/` - the literature reviews the design rests on

Quick start:

```
cd sim-backend
pip install numpy scipy requests jsonschema pytest
python run.py --mock --rounds 3                       # no LLM calls, no key needed
OPENROUTER_API_KEY=... python run.py --rounds 3       # live LLM calls via OpenRouter
```
