# Docs audit, 2026-11-29

A sweep of every doc on the main line (`codex/classic-stories-ui`) against the code. Research notes and the archive were left as they are, since they are records.

## What was out of date, and is now fixed

| Topic | Was in the docs | The code now | Fixed in |
|---|---|---|---|
| DM flow | The DC sets how many of 6 scenarios show a move working; the decision model's pick decides the outcome | The live setup (`configs/dm_dynamics.json`, used by the main UI) rolls a d20 per move first, then the narrator writes 4 scenarios around the fixed outcomes, one quiet and at least one tail | dm-overview (rewritten step by step, inner logic and worked example), README, technical-spec, handoff, economics, sim-variables |
| Scenario count | 3 to 6, or exactly 6 | 4 in the live setup | same |
| Side effects | Outside lines up to 10% for any firm | Lucky side gain +6%, bad side effect -15%, collision hit 15% and only for firms whose moves chase the same input (tripled by Tuomas on 2026-11-29) | dm-overview, technical-spec, economics, sim-variables |
| Wildcard cap | 0.25 months of revenue | 12 months of revenue (Tuomas, 2026-11-29) | dm-overview, economics |
| Default models | mistral-nemo for firms | Claude Haiku 5.5 for firms; DM roles on gpt-4o-mini unless a judge model is chosen (the main UI defaults to Haiku 5.5) | dm-overview, technical-spec, config-reference, backend README |
| LLM spend cap | USD 0.10 per run | USD 0.50 | dm-overview, technical-spec, config-reference |
| Config defaults | `odds_model: logistic`, rater and events off; six new DM keys missing | d20, rater and events on; `outcome_source`, `external_rule`, `collision_max_pct`, `side_downside`, `side_cost_max_pct`, `serendipity_max_pct`, `firm_model`, `judge_model` | config-reference |
| CALM input limit | 2048 (base-30m) or 8192 (ANLI) | 1,536 tokens (`broad-step400`); `tools/verify_calm.py` defaulted to 2048 | how-to, config-reference, handoff; the tool's default is now 1536 |
| Main UI | The war-room redesign described as the current UI, with the word "JEV" | The legacy page `MarketSimulation.html` is the main UI (Market round with the live snippet, Market model, Stories, Case study); the war room at `/sim` is abandoned | market-dashboard, README, docs index |
| Roadmap | "Per-firm code draw dropped" | Roll first is that draw, built and live | dm-overview |
| Online copies | Several docs said they were snapshots of online Claude Docs | The repo files are current; the online copies are older | headers of dm-overview, technical-spec, economics, backend README |

## Open, not changed here

- The abandoned war-room UI (`ui/app.js`, `ui/manual.js`) still says the narrator writes "three to six" versions. It only shows at `/sim` without `?embed=1`. (Its "JEV" wording was replaced on the main line in PR #44.)
- The root README on `main` is a short "STRATEGYMASTER" overview; the main line keeps the longer README. They will need reconciling when the main line merges into `main`.
- The default config without `configs/dm_dynamics.json` still uses `outcome_source: scenarios` and 3 to 6 scenarios, so `python run.py` alone does not match the main UI.
- The decision model as the DC rater is being built on a separate branch and is not described here yet.
- Online Claude Docs (technical spec, economics, handoff, DM overview, output protocol) were not updated.
