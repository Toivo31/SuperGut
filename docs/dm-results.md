# DM Slice 1: results

> **Historical (2026-11-28).** The live DM now rolls each move's outcome first and writes 4 scenarios ([dm-overview.md](dm-overview.md)). These are the Slice 1 results, with no rater and logistic odds. Tier 1 (rater, d20 rulebook, event pool; PR #14) has since changed how scenarios are drawn and removed the code priors from the decision request, so the criterion 9 gap below came from the old stand-in prior. Current design: [dm-overview.md](dm-overview.md).

**Brief.** Slice 1 of the DM spec ([dm-spec.md](dm-spec.md), section 11) is built behind `dm.enabled` (default `false`), so the legacy flow, existing runs and the demo export don't change. Code sets every price, euro amount and odds. The LLMs write the stories and map them to inputs.

All the proofs pass: round trip (1), ledger (2), symmetry and monotone budget (6), base rates (8), the demo replay (11) and cost (12). Criterion 3 (die check) misses: 93.6% on the harness and 88% live, against 95%. Criterion 9 (outcome frequencies match the code odds) fails badly. In 50 live rounds, moves were delivered 64% of the time while the code odds said 11%. The cause is structural: 3 to 6 shared, success-heavy scenarios can't reproduce each firm's odds when several firms move. The spec's fallback for this case (code draws the tags) is a decision for Tuomas. Criteria 4, 5, 7 and 10 belong to Slice 2 or need human labels. The tooling and the label lists are in place, and Slice 2 has not started, because Slice 1 is not fully green.

## 1. What was built

| Piece | Where | What it does |
|---|---|---|
| List prices | `sim/yardstick.py` `Yardstick.price` | EUR M per % change of each input, derived from the engine's stock laws at the firm's current state (spec section 7) |
| Budget parsing | `parse_budget`, `DungeonMaster.normalise` | Reads `budget_eur_m`, "50k", "€0.2bn" or a sum in the move text. Caps the budget at the firm's cash (there is no debt yet). Below EUR 0.5M, or a hold move, means no roll |
| Move stripping | `strip_move` | Removes numbers, money and ease words ("easily", "guaranteed") before any LLM sees the move |
| Narrator | `sim/dm.py` `NARRATOR_SYSTEM`, `scenario_plan` | Writes 3 to 6 shared scenarios with an outcome tag per moving firm, a driver, an event type and the story. The narrator sees no prices, growth or market size |
| Die check, re-ask, templates | `die_check`, `template_fill` | Applies the spec step 4 rules, then one re-ask, then code templates or code repair for whatever is still missing |
| Mapper | `MAPPER_SYSTEM`, `clean_line` | Maps each scenario to input lines (input, direction, size on the 1/2/5/10/20 % scale). Code rejects price, market and funded-wildcard lines |
| Odds | `band_odds`, `stock_modifier`, `uplift` | z = ln(min(c, 4)) + m − d + Logistic, with band cuts at −1, 0 and 1. The modifier comes from the stocks plus growth and financing penalties |
| Money | `delivered_eur`, `build_effects` | Allotment V = min(A·p, u·B). Delivered value: success V, partial 0.5V, failure min(0.1B, V). The budget is always charged, and overruns are drawn by code |
| Priors | `scenario_priors` (IPF) | Scenario weights whose per-firm marginals match each firm's code odds as closely as the set allows |
| Engine | `sim/engine.py` `_step_dm`, `_book_funded`, `_apply_scheduled` | Books funded effects through the stocks with the spec lags. Writes the schema 0.2 decision request (`dm` block and `code_prior` per scenario) |
| Decision stub | `sim/decision.py` `PriorStub` ("code-prior") | Uses the code priors when no trained model is plugged in |
| Per-role models | `llm.role_models` | DM roles default to `openai/gpt-4o-mini`; firms stay on mistral-nemo (see 3.1) |
| Run report | `sim/report.py`, `tools/report_run.py` | Every run writes `export/report.html`: value vs standing still per firm, a month-by-month grid of draws and outcomes, expected vs surprising, trust checks |
| Checkpoint and resume | `Simulation._checkpoint`, `run.py --resume` | Live runs survive a machine restart. The checkpoint never contains the key |
| Test harness | `tools/eval_dm.py` | 25 frozen situations: 18 logged rounds plus 7 constructed ones (big moves, cash-poor overreach, all hold, persuasive wording, the two demo replays). Run 5 times; `--workers`, `--resume`, `--model`, `--live-run` |
| Label tooling | `tools/dm_label_tools.py`, `sim/data/reference_moves.csv` | Weighted kappa for criterion 7. A story list for criterion 10 plausibility labels |
| Tests | `tests/test_dm.py` | 37 DM tests (70 in the whole suite), mock mode, no key needed |

## 2. Criterion table

Fixture harness: 25 situations × 5 repeats = 125 runs, DM roles on gpt-4o-mini. Live run: 50 rounds, firms on mistral-nemo, DM on gpt-4o-mini (`runs/dm_live_50`).

| # | Criterion | Threshold | Result | Pass? |
|---|---|---|---|---|
| 1 | Engine round trip | exact, every input | All 6 inputs, 8 cases: the list-price effect comes back exactly (`test_c1_*`). The list prices match the spec table | **Pass** |
| 2 | Ledger | 100% | Harness 125/125. Live: 50/50 rounds | **Pass** |
| 3 | Die check after ≤ 1 re-ask; templates | ≥ 95%; < 5% | Harness: 93.6% pass after the re-ask (81.6% first time); templates or code repair 7.2%. Live: 88% after the re-ask, code repair or templates in 12% of rounds | **Fail** (narrowly) |
| 4 | Difficulty stable across reruns | ≤ 6% | Not measured: Slice 1 has no rater (every move is "standard"). Slice 2 | n/a |
| 5 | Persuasion-proof level | ≥ 90% | Slice 2 (rater). Slice 1 strips ease words before any LLM sees the move. The `persuasive_wording` fixture ("a proven, low-risk ... quick R&D sprint", EUR 10M) still gets P(success) 0.04 to 0.10 in all 5 repeats, because its aim is far above what EUR 10M buys | n/a |
| 6 | Symmetry, monotone budget | 100% | Name swap swaps outcomes; a bigger budget never lowers the odds (`test_c6_*`) | **Pass** |
| 7 | Kappa vs team ratings | ≥ 0.6 and ≥ team | Tooling ready. Waiting for ratings of 24 reference moves (`sim/data/reference_moves.csv`) | needs labels |
| 8 | Base rates | ±10 points per level | Delivered share (success + success_with_cost) at coverage 1: routine 80.2% (target 80), standard 59.9% (60), hard 35.4% (35), very hard 16.8% (17), near impossible 6.9% (7) | **Pass** |
| 9 | Sampled outcomes vs code odds, 50+ live rounds | ±10 points per band | Live, 50 rounds, 144 funded moves: drawn outcomes 58% success, 6% success_with_cost, 17% partial, 18% failure; the code odds averaged 5%, 6%, 10% and 79%. The worst band is 61 points off. Harness proxy: scenario priors reproduce each firm's odds within 10 points for 35% of single movers and 12% of multi-mover firms (mean worst-band gap 0.59) | **Fail** |
| 10 | Plausible stories | ≥ 80% | Tooling ready; Tuomas labels a story list first (`tools/dm_label_tools.py stories`). The judge is a "Later" item | needs labels |
| 11 | Demo replay | no free effects; R&D ~+1.5%; 50k ~0.03% | "EUR 20M R&D" gives +1.54% expected appeal after 12 months (aim +2%), +1.32% (aim +5%); never more funded than u × budget, and the budget is always charged. "+10% capacity for EUR 50k" is a no-roll move and buys 0.03% | **Pass** |
| 12 | Cost | ≤ USD 0.01 per round | Harness USD 0.0014 per round (DM calls). Live: USD 0.0015 per round (firms and DM together) | **Pass** |

### Failure detail: criterion 3

The most common rule breaks on the first pass, across 125 runs:

- the word "price"/"prices" in a story (14 times);
- a success word in a title (8);
- no shortfall scenario tied to F3 (6) or to F2 (2);
- two quiet scenarios (2).

The re-ask fixes most of them. 8 of 125 runs still needed code: either repair of the narrator's fields (stripping the word, retitling, moving the second quiet scenario) or an added template.

With mistral-nemo as the narrator, the same harness gave 84% after the re-ask (50 runs), which is why DM roles now use gpt-4o-mini (3.1). Before the scenario plan was added to the prompt, nemo passed after the re-ask in 1 of the first 5 live rounds.

Eighteen of the 125 runs came back with every LLM call failed. This happened at the moment the machine restarted, so these were network failures, not narrator answers. They were rerun, and the originals are kept in `runs/dm_eval/outage_runs_removed.json`.

### Failure detail: criterion 9

Live, 50 rounds, 144 funded moves: drawn outcomes 58% success, 6% success_with_cost, 17% partial, 18% failure; the code odds averaged 5%, 6%, 10% and 79%. The worst band is 61 points off_DETAIL

The cause is structural, not tuning. With 3 moving firms there are 4³ = 64 tag combinations, and the narrator writes 6 at most. Iterative fitting of the scenario weights can match one firm's odds, but not three firms' at once, from 6 joint rows that the narrator chose. The narrator also favours success: 70% of tags in a set are success or success_with_cost, while the code odds for a typical funded standard move put about 60% there. The spec's own fallback ("code assigns outcome tags and the narrator explains them") would make criterion 9 pass by construction. It is a decision for Tuomas (section 5).

### Criterion 11 curve: what "EUR 20M of R&D" buys depends on the aim

The mapper reads the aim from the story. The aim sets the coverage and so the odds:

| Aim | Coverage | P(delivered) | Expected appeal gain after 12 months |
|---|---|---|---|
| +1% | 2.57 | 0.79 | 0.87% (the aim caps delivery) |
| +2% | 1.21 | 0.64 | 1.54% |
| +5% | 0.41 | 0.38 | 1.32% |
| +10% | 0.15 | 0.18 | 0.82% |
| +20% | 0.04 | 0.05 | 0.39% |

The spec's "~+1.5%" holds for the plausible readings (+2 to +5%). Over-ambitious aims lose value on purpose, and a +1% aim wastes budget because delivery stops at the aim.

## 3. Decisions made where the spec leaves things open

Each of these is a set parameter in `sim/config.py` under `dm`, unless the row says otherwise.

1. **Model for the DM roles: `openai/gpt-4o-mini`** (`llm.role_models`). Nemo failed criterion 3 (84% vs 95%). 4o-mini reaches 93.6 to 96% at USD 0.0014 a round, within criterion 12. The firms stay on nemo.
2. **Every move is in-domain at level "standard"** (`default_in_domain`, `default_level`). Slice 1 has no rater; Slice 2 replaces this.
3. **Market-access price constant k = 60** EUR M (`list_price.market_access_k`). The spec gives the log form, not the constant.
4. **Midpoints of the spec ranges** for the marginal-cost price (4.1), the fixed-cost price (2.45) and the θ weights (1.0).
5. **Financing penalty in log form**: θ·ln(max(1, min(B, 4L)/max(H, 1))). This keeps odds monotone in budget (criterion 6), which a linear form broke.
6. **Fail-forward share is of the budget**: min(0.1·B, V). This makes money conserve exactly at coverage 1; a share of the allotment did not.
7. **Aim** = the funded lines of the most ambitious success scenario. If the mapper gives none, code buys the budget at list × u for the input the move names (`guess_input`).
8. **The quiet scenario has no external lines**, and external lines are limited to the x inputs plus wildcard, at most 10%.
9. **Budget capped at cash**, with no debt (debt is "Later").
10. **Priors by iterative proportional fitting.** A band the set lacks passes its mass to the neighbouring band.
11. **With the DM on, the "uniform" decision stub becomes "prior"** (code priors). The decision model's `x_override` is ignored with a warning, because DM effects are booked through the ledger.
12. **Lags**: capacity and appeal use the engine's existing pipeline convention (arrival at t + 1 + lag). The other inputs are scheduled at t + lag.
13. **Scenario plan in the narrator prompt**: quiet, outside, and one "stumbles" scenario per mover. This satisfies the die check by construction and leaves the story free.
15. **Firms are told the game has no fixed end** (both firm prompts), and the run report values each firm as profit so far plus its final monthly earnings as a perpetuity at the discount rate. The number of rounds stays hidden.
14. **The narrator sees market shares and last month's moves only**, not prices, growth or market size. Spec rule 5 forbids it to write about them, and showing them made it do so.

## 4. How to reproduce

```bash
cd sim-backend
python -m pytest -q tests                                   # 70 tests, mock, no key
python tools/eval_dm.py --repeats 5 --workers 10            # live harness, about 10 min, ~USD 0.2
python run.py --rounds 50 --config dm_live.json --run-id dm_live_50   # {"dm": {"enabled": true}}
python run.py --resume runs/dm_live_50                      # after a restart
python tools/eval_dm.py --report runs/dm_eval/eval.json --live-run runs/dm_live_50
python tools/dm_label_tools.py kappa sim/data/reference_moves.csv      # once ratings are filled in
```

## 5. Open questions (spec section 12) and what this build adds

- **Decision model interface.** Schema 0.2 is additive: the `dm` block, plus `code_prior`, `tags`, `driver` and `lines` per scenario. It is documented in [decision-model-handoff.md](decision-model-handoff.md). It needs the friend's agreement.
- **Rater model and budget.** Not built yet (Slice 2). The same per-role switch lets the rater be chosen by criteria 4 to 7.
- **Calibration choices.** These are unchanged and still open:
  - capacity arrives after 1 month, against about 24 months in the literature;
  - utilisation is 60%;
  - the knowledge elasticity of 0.08 applies to both cost and appeal.

  The R&D curve above shows how much the elasticity matters for the demo.
- **Fallback for criterion 9.** The data says it is needed. Recommendation: code draws each moving firm's tag from its own odds, plus one shared outside event, and the narrator explains the drawn tags. This also keeps the scenario count flat as firms are added.
- **Ratings needed from Tuomas.** Rate the 24 moves in `sim/data/reference_moves.csv` (criterion 7, a second team rater helps). Label 30 stories as plausible or not (criterion 10; the list is generated from the live run).
