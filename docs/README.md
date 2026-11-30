# Documentation index

Start with [sim-variables.md](sim-variables.md), then go to the section for your role. The Markdown files in this repo are the current versions. The online Claude Docs linked below were the first drafts, and some lag behind the repo.

## Start here

How the simulation works: what state it has, the monthly loop, and why each modelling choice was made.

| Document | What it answers | Online master |
| --- | --- | --- |
| [sim-variables.md](sim-variables.md) | Every state variable (global exogenous, firm inputs, stocks, outputs, DM rulebook, event pool), its default, what it affects and what can change it, with a dependency diagram | repo only |
| [technical-spec.md](technical-spec.md) | How the backend works: decision-model interface, round loop, equations, stocks, parameters, outputs, open issues | [Simulation backend: technical spec](https://claude.ai/artifact/R9659x9Dg4MdTChtArkGLg) |
| [economic-model-design.md](economic-model-design.md) | Why: every modelling choice, its assumptions and the literature behind it; calibration table; cash ledger; how much each stock matters | [Economic model design](https://claude.ai/artifact/XdY3n4ZesSUwHTUaRt5nMP) |
| [howto.md](howto.md) | Step-by-step: run calibration mode and read its outputs; attach a decision model (Python class, HTTP, Project CALM) and check it ran with `verify_calm.py` | repo only |

## For the UI builder

The main UI is the legacy demo page `MarketSimulation.html`, served by `market_server.py`: read `market-dashboard.md`. To build another UI on the backend's control API, read `demo-live-hookup.md`; the other two are the full reference for the export files and the API.

| Document | What it answers | Online master |
| --- | --- | --- |
| [market-dashboard.md](market-dashboard.md) | **The main UI:** how to start `market_server.py`, the pages (Market round with the live snippet, Market model, Stories, Case study), the abandoned war-room view at `/sim`, endpoints, model choice and inference caching | repo only |
| [demo-live-hookup.md](demo-live-hookup.md) | For the demo builder: start a live run from the UI, pause it, enter a firm's move or a shock, and draw the export | (repo only) |
| [output-protocol.md](output-protocol.md) | For the demo builder: the run output folder (`runs/<run_id>/export/`), every file and field, units, timing, suggested visuals | [Simulation output protocol](https://claude.ai/artifact/8ZwjuQ2tv8f6EQb9fyvKAZ) |
| [control-protocol.md](control-protocol.md) | Human controls, built: pause a run, write a firm's move by hand, inject exogenous shocks, and the HTTP API a UI uses (`serve.py`, `ctl.py`). Section 13 lists what differs from the design | [Simulation control protocol](https://claude.ai/artifact/Lsmhfw4pRh5h37iVoAiWbn) |

## For the decision-model builder

| Document | What it answers | Online master |
| --- | --- | --- |
| [decision-model-handoff.md](decision-model-handoff.md) | For the decision-model builder: exact inputs and outputs, how to plug in (Python class, HTTP, off), errors and fallback | [Decision model handoff](https://claude.ai/artifact/Qpt5sgNf7jfPBr1dF5LTQf) |
| [project-calm.md](project-calm.md) | Project CALM, the decision model (30M head on a Qwen3-8B encoder): weights, MLX inference on Apple Silicon (`mac_inference/`), the 1,536-token input limit, the opt-in simulation bridge. Scores are uncalibrated for market outcomes. Inference optimisation results: [project-calm-optimization.json](project-calm-optimization.json) | Repo only |
| [strategic_decision_simulation.pdf](strategic_decision_simulation.pdf) ([LaTeX source](strategic_decision_simulation.tex)) | Half-page note on the learned transition scorer: the scoring interface and the causal-scenario data pipeline. Proposal; no trained scorer or measured results yet | PDF in repo only |

## The dungeon master (DM)

`dm-overview.md` describes the DM as it runs now (roll first, 4 scenarios). The spec and the Slice 1 results are kept because the tests and pass criteria cite them.

| Document | What it answers | Online master |
| --- | --- | --- |
| [dm-overview.md](dm-overview.md) | **Start here for the DM:** one month step by step, the inner logic with a worked example (DC, d20 roll, stakes, side effects), everything code does on its own, who decides what, how to audit it | [How the DM works](https://claude.ai/artifact/LTscmMwZNcL6ynYZfKpXv9) |
| [dm-yardstick.md](dm-yardstick.md) | Where every list price comes from: formula, numbers, sources and the weakest link per input | repo only |
| [dm-spec.md](dm-spec.md) | *Historical build spec.* The dungeon-master spec: code-priced moves, die checks, odds, money conservation, pass criteria. Slice 1 and tier 1 are built; where they differ, dm-overview.md is current | [Dungeon master spec](https://claude.ai/artifact/DGtCyyN8zwHTcBjqfksXTg) |
| [dm-results.md](dm-results.md) | *Historical.* Slice 1 results against the 12 pass criteria and the 50-round live run (historical: before the rater and the d20 rulebook) | repo only |

## Reference and tools

| Document | What it answers | Online master |
| --- | --- | --- |
| [config-reference.md](config-reference.md) | Every setting: all `config.py` keys with defaults, the DM parameter registry `sim/data/dm_params.json` with labels and sources, the ready-made `configs/`, and every CLI flag | repo only |
| [calibration.md](calibration.md) | Optional calibration mode (strategy off): what is fitted to the Vireon data, the frozen 2026 test, and what can and cannot be calibrated | Repo only |

## Case data

| Document | What it answers | Online master |
| --- | --- | --- |
| [vireon-dataset-guide.md](vireon-dataset-guide.md) | The Vireon case in one minute, its hidden traps, which files matter for the sim, inconsistencies, full file map. The CSVs themselves are in the project files (`vireon-data/`), not in this repo | [Vireon dataset guide](https://claude.ai/artifact/WKVkt7aj8VST6i8DdMrvo5) |

## Testing and evaluation

| Document | What it answers |
| --- | --- |
| [testing/shock-tests.md](testing/shock-tests.md) | 8 shocks with predictions committed before running, results, and the re-check of the misses |
| [testing/llm-run-review.md](testing/llm-run-review.md) | *Historical, legacy flow before the DM.* First live LLM runs (mistral-nemo, then Sonnet): what went into and out of each call, problems found, prompt tuning plan ([online](https://claude.ai/artifact/TYREm4uCsZoKa6udvJkn2R)) |
| [testing/audit-2026-11-28.md](testing/audit-2026-11-28.md) | Audit of specs against each other and against the code: what was stale, the 9 bugs found by cross-module tests, run-time profile |
| [testing/docs-audit-2026-11-29.md](testing/docs-audit-2026-11-29.md) | Docs sweep against the code on the main line: what was out of date (roll-first DM, 4 scenarios, caps, models, CALM limit, main UI), what was fixed, and what is still open |

Example runs with full LLM call logs are in [`sim-backend/examples/`](../sim-backend/examples/). The test suite runs on GitHub for every pull request ([workflow](../.github/workflows/tests.yml)).

## Research (literature reviews the design rests on)

| Report | Used for | Notes |
| --- | --- | --- |
| [research/Firm stock variables for price sim.md](research/Firm%20stock%20variables%20for%20price%20sim.md) | The four stocks (capacity, knowledge, customer base, cash), their decay and lags | [notes](research/notes/Firm%20stock%20variables%20for%20price%20sim/) |
| [research/Prompt engineering for simulation LLMs.md](research/Prompt%20engineering%20for%20simulation%20LLMs.md) | Prompt design, coverage rules for the scenario generator, evaluation harness | [notes](research/notes/Prompt%20engineering%20for%20simulation%20LLMs/) |
| [research/Nonlinear dynamics for the DM.md](research/Nonlinear%20dynamics%20for%20the%20DM.md) | Grounding for the DM dynamics: bounded LLM pricing, precedent book, event pool with sourced hazards, learning curves, story assets, rival chains, and further nonlinear mechanisms with a build order | [notes](research/notes/Nonlinear%20dynamics%20for%20the%20DM/) |
| [research/Pricing strategic moves and stocks.md](research/Pricing%20strategic%20moves%20and%20stocks.md) | "Price the effects, not the moves": code-priced effects and the game-master design, plus a 12-step testing roadmap for the DM; its build spec is [dm-spec.md](dm-spec.md) | [notes](research/notes/Pricing%20strategic%20moves%20and%20stocks/) |

## Ideation (proposals, not built)

| Document | What it answers | Online master |
| --- | --- | --- |
| [research/ideation/Gaming, calibration, borrowing and RL.md](research/ideation/Gaming,%20calibration,%20borrowing%20and%20RL.md) | Is judge-gaming a problem without RL; exploit table and defences; strategy-layer calibration; credit line, covenant and default rules | [online](https://claude.ai/artifact/TYLU8nnrSojVPEwrCCRrCw) |
| [research/ideation/Should we train our firms with RL.md](research/ideation/Should%20we%20train%20our%20firms%20with%20RL.md) | Whether and how to use RL: three routes, benefits, risks, time and cost, verdict and gates | [online](https://claude.ai/artifact/S9tUEY74piDHnUy2S69PxE) |

## Archive (superseded, kept for history)

See [archive/README.md](archive/README.md).
