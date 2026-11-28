# Documentation index

Start with the two design documents; everything else supports them. The online Claude Docs are the editable masters for the two design documents, and the Markdown files here are snapshots kept in step with them.

## Design (current)

| Document | What it answers | Online master |
| --- | --- | --- |
| [technical-spec.md](technical-spec.md) | How the backend works: decision-model interface, round loop, equations, stocks, parameters, outputs, open issues | [Simulation backend: technical spec](https://claude.ai/artifact/R9659x9Dg4MdTChtArkGLg) |
| [decision-model-handoff.md](decision-model-handoff.md) | For the decision-model builder: exact inputs and outputs, how to plug in (Python class, HTTP, off), errors and fallback | [Decision model handoff](https://claude.ai/artifact/Qpt5sgNf7jfPBr1dF5LTQf) |
| [output-protocol.md](output-protocol.md) | For the demo builder: the run output folder (`runs/<run_id>/export/`), every file and field, units, timing, suggested visuals | [Simulation output protocol](https://claude.ai/artifact/8ZwjuQ2tv8f6EQb9fyvKAZ) |
| [economic-model-design.md](economic-model-design.md) | Why: every modelling choice, its assumptions and the literature behind it; calibration table; cash ledger; how much each stock matters | [Economic model design](https://claude.ai/artifact/XdY3n4ZesSUwHTUaRt5nMP) |

## Testing and evaluation

| Document | What it answers |
| --- | --- |
| [testing/shock-tests.md](testing/shock-tests.md) | 8 shocks with predictions committed before running, results, and the re-check of the misses |
| [testing/llm-run-review.md](testing/llm-run-review.md) | First live LLM runs (mistral-nemo, then Sonnet): what went into and out of each call, problems found, prompt tuning plan ([online](https://claude.ai/artifact/TYREm4uCsZoKa6udvJkn2R)) |

Example runs with full LLM call logs are in [`sim-backend/examples/`](../sim-backend/examples/).

## Research (literature reviews the design rests on)

| Report | Used for | Notes |
| --- | --- | --- |
| [research/Firm stock variables for price sim.md](research/Firm%20stock%20variables%20for%20price%20sim.md) | The four stocks (capacity, knowledge, customer base, cash), their decay and lags | [notes](research/notes/Firm%20stock%20variables%20for%20price%20sim/) |
| [research/Prompt engineering for simulation LLMs.md](research/Prompt%20engineering%20for%20simulation%20LLMs.md) | Prompt design, coverage rules for the scenario generator, evaluation harness | [notes](research/notes/Prompt%20engineering%20for%20simulation%20LLMs/) |
| [research/Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md) | "Price the effects, not the moves": code-priced effects and the game-master design. Design only, not implemented | [notes](research/notes/Pricing%20strategic%20moves%20and%20stocks/) |

## Archive (superseded, kept for history)

See [archive/README.md](archive/README.md).
