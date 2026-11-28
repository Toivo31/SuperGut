# LLM calls, prompts and tests: first live run review

Snapshot of the Claude Doc https://claude.ai/artifact/TYREm4uCsZoKa6udvJkn2R (2026-11-28); the doc is the editable version.

## Brief

The code does what the design says: 29 automated tests pass, and 8 shocks whose outcomes were predicted in writing before they ran all moved in the predicted direction, at the predicted time, with the predicted persistence. The weak link is the LLM layer: in a live 3-round run the effect evaluator never routed an investment through the stocks. It granted free permanent multipliers instead ("R&D bears fruit", appeal x1.1), so the stock mechanics were bypassed.

- **Code correctness (level 1):** Nash prices have no profitable deviation, a firm with no moves stays in steady state for 60 months, cash equals start cash plus profits, the same seed gives the same run, the API key is never written to output files.
- **Economic sanity (level 2):** tariff pass-through is 0.91 against roughly 0.9 in Vireon's 2025 data; cost cuts, appeal, access, capacity and demand move prices and shares the right way.
- **Pre-registered shocks:** 6 of 8 predictions held as written; one capacity prediction was off in size because of an arithmetic slip in the prediction, not the code; customer-base recovery was slower than predicted.
- **Live LLM run:** 15 calls, 0 fallbacks, 0.0008 USD. Outputs are valid JSON but economically loose: free multipliers, double-counted market growth, units mixed up (EUR 50k vs EUR M).
- **Prompts:** yes, they should be tuned, but by prompt engineering plus code-side guards, not by fine-tuning model weights. The most valuable fix is in code: turn investment-like effects into stock investments automatically.

## Output files (there is no UI)

The backend has no visual interface by design: it writes JSON files that the demo page (built by a friend) and the decision model read. Each run writes one folder, `runs/<run_id>/`. The live run shown here is copied to the repo as `sim-backend/examples/live_3rounds/`.

| File | One per | What is in it |
| --- | --- | --- |
| config.json | run | Every parameter used, including calibrated ones; the API key is replaced by `<redacted>` |
| round\_NNN.json | round | Prices, shares, profits, stocks, the three moves, all scenarios with their effects and rejected effects, probabilities, the chosen scenario, applied effects, next round's inputs, a short LLM call summary |
| decision\_round\_NNN\_request.json | round | Exactly what the friend's decision model receives: state, moves, scenarios, effects and impact previews |
| llm\_calls\_round\_NNN.json | round | New: every LLM call in full, with system prompt, user message, raw reply, parsed output, tokens and cost |
| summary.json | run | Calibration, NPV per firm, LLM cost and fallbacks, a flat time series (round x firm) for charts |
| llm\_call\_log.md | run | New: a readable rendering of the above, made with `python tools/render_llm_log.py runs/<run_id>` |

The terminal also prints one line per firm per round, for example `2 F1 p=1.4654 s=0.0498 profit=5.026 scen=s3 | Allocate EUR 20m to R&D for M1 ...`.

## Tests

Run everything with `python -m pytest` in `sim-backend/` (63 tests, about 3 minutes, under 1 minute with `-n auto`, no LLM calls and no cost). The first three files map to three levels; `test_export.py` and `test_integration.py` add export and cross-module checks:

| File | Level | What it proves |
| --- | --- | --- |
| tests/test\_sim.py (11) | Plumbing | The full loop runs; outputs match the JSON schemas; sample and EV modes work; effect validation, the wildcard rules and the long-run preview behave; the key never reaches output files |
| tests/test\_economics.py (10) | Correctness and economic sanity | No firm can gain by changing its own price at the solved prices; a no-move economy stays flat for 60 months; cash = start + profits; same seed, same run; tariff pass-through between 0.8 and 1.05 (Vireon data about 0.9); cost, appeal, access, capacity and demand shocks move the right way |
| tests/test\_shocks.py (8) | Pre-registered shocks | The 8 dynamic shocks below, each with timing and size checks |

**How the shock tests were done.** The predictions were written into [shock-tests.md](shock-tests.md) and committed to git (commit 468ce7f) before the shocks were run, so the history shows they were not fitted afterwards. Each shock is a scripted effect in the evaluator's own format, applied at month 3, compared with an unshocked run over 30 months.

| Shock | Predicted | Got | Verdict |
| --- | --- | --- | --- |
| A. One-off payment -2 | Only cash moves | Prices identical; cash gap 2.000, then grows by forgone interest only | Held |
| B. Capacity investment 10 | Arrives month 5, price down under 0.1% | Arrives month 5, price -0.20% | Size missed (my arithmetic, code right) |
| C. R&D investment 10 | Nothing for 12 months, then price -0.6 to -0.7% | Identical to baseline months 4 to 15, then -0.57%, fading | Held |
| D. Cost -5% permanent | Price about -3.8% and stays | -3.6%, stays | Held |
| E. Tariff 10% on one firm | Price about +9%, share to 0.041 | +9.07%, 0.0413 | Held |
| F. Demand growth 3%/yr | Volume about +3% | +2.5% | Held |
| G. Same tariff on all | Prices stay equal | Gap 1e-8 | Held |
| H. Lose 20% of customers | Share about -6%; a third of gap closed in 24 months | -5.5%; a quarter closed | Held, slower recovery |

These prove the code implements the design. They do not prove the design matches reality; the calibration check and, later, a backtest against Vireon's history do that.

## Walkthrough of a live 3-round run

Run `live_3rounds`: mistral-nemo on OpenRouter, uniform decision stub, sample mode, 3 firms, 1 market. Every round makes five calls in this order; the full prompts, inputs and replies are in `llm_call_log.md` (100 KB) next to the run.

| Call | Goes in | Comes out | Size (tokens in / out) |
| --- | --- | --- | --- |
| Firm strategist x3 | System: role, "prices are automatic", one free-text move, objective = discounted profit. User: public data (prices, shares, tariffs, last round's moves) + own private data (cash, stocks, x, last profit, utilisation) | `{"move", "rationale"}` | about 650 / 45 |
| Scenario generator | System: neutral game master, real mechanisms only, 3 to 6 scenarios incl. status quo, no probabilities. User: full state of all firms + all three moves | 5 titled scenarios with 2 to 3 sentence narratives | about 2,500 / 360 |
| Effect evaluator | System: allowed targets with meanings, mapping rules, wildcard only for named one-off payments, investments via invest\_\*. User: full state + moves + the scenarios | Per scenario a list of effects `{firm_id, market_id, target, op, value, note}` | about 3,500 / 750 |
| Decision model (not an LLM here) | The decision request file with impact previews | Probabilities; uniform 0.2 each | none |

**Round 1.** Moves: F1 "Reduce marginal cost in M1 through process improvement"; F2 "Invest 20M in R&D for M1 to improve appeal"; F3 "Hire skilled workforce to increase M1 capacity by 10% (EUR 50k investment)". The generator wrote five scenarios: F2's R&D bears fruit, F3's capacity pays off, F1's cost cut triggers a price war, market growth outpaces moves, status quo. The evaluator turned these into appeal x1.1 and cost x1.05 for F2; capacity x1.1 for F3; cost x0.95 for all three; expenditure x1.03; nothing. Sampled: s4, expenditure x1.03.

**Round 2.** Moves: F1 "Allocate EUR 20m to R&D"; F2 "Invest 10M in M1 marketing push"; F3 "Reinvest in R&D (EUR 50k)". Scenarios: rivalry intensifies, differentiation gains traction, market growth again, F2 runs out of cash, status quo. Effects included appeal x0.95 for all, appeal x1.05 for F1 and F3, market\_access x0.8 and customer\_base x0.8 for F2. Sampled: s3, expenditure x1.03 again.

**Round 3.** All three firms chose customer-acquisition or marketing moves. Every scenario became market\_access multipliers (x1.02 to x1.1 for all firms) or growth\_pct\_yr +5. Sampled: s5 "mostly status quo", which still carried market\_access x1.02 for every firm.

**Outcome.** Prices rose from 1.4628 to 1.4686 and profit from 4.72 to 5.35 per firm per month, all from the two expenditure jumps. The three firms ended with identical NPVs (14.896). Total LLM cost 0.0008 USD, 15 calls, no retries, no fallbacks.

## Problems found in the LLM outputs

All replies were valid JSON and passed validation, so these are problems of economic judgement, not format. Ordered by how much they distort the simulation.

| # | Problem | Seen in | Why it matters |
| --- | --- | --- | --- |
| 1 | Investments were never paid for. No effect used invest\_capacity or invest\_knowledge in 3 rounds, though 5 of 9 moves were explicit investments ("Invest 20M in R&D") | Evaluator, all rounds | The stocks and the cash ledger are bypassed: a firm gets appeal x1.1 for free, permanently and immediately. Getting +10% appeal through the knowledge stock would need roughly 225 EUR M of R&D and 12 months |
| 2 | Market growth double counted. "The market grows 3% a year" became expenditure x1.03 in one month, on top of the 3%/yr growth the code already applies; once growth\_pct\_yr +5 | Generator and evaluator, rounds 1 to 3 | Two such jumps in 3 months raised demand 6%, about two years of growth |
| 3 | Price-setting by narrative. "Price war" was mapped to a 5% cost cut for all firms; narratives say rivals "lower their prices" | Generator, evaluator | Prices are the Nash layer's job; the LLMs should change inputs, not imitate price moves |
| 4 | Units mixed up. Moves said "EUR 50k" in a model where money is EUR million | Firm strategists, rounds 1 to 3 | A real investment would be off by a factor of 1,000 once invest\_\* is used |
| 5 | Status quo is not status quo. The "mostly status quo" scenario carried market\_access x1.02 for every firm | Evaluator, round 3 | Small permanent gifts add up round after round |
| 6 | Success-biased titles: "Bears Fruit", "Pays Off", "Gain Traction" | Generator, rounds 1 and 2 | The scenario set leans optimistic before any probability is attached |
| 7 | Filler effects: marginal\_cost x1.0 "F1 maintains its marginal cost" | Evaluator, round 1 | Harmless, but it costs tokens and noise in logs |
| 8 | Moves converge. By round 3 all three firms chose marketing / customer acquisition; firms stay symmetric | Firm strategists | Not wrong, but a demo with identical firms is dull; it also means the private information barely differs |

No fallback was needed and no wildcard was used, so the earlier wildcard fix works: the evaluator now avoids the wildcard, but it moved the "free money" problem into free multipliers.

## Should the prompts be tuned, and how

**Status (2026-11-28, later):** the code guards below were folded into the dungeon-master design ([dm-spec.md](../dm-spec.md)): code parses budgets, prices every funded effect from list prices and books it through the stocks, and a die check forces a shortfall scenario. That flow is built behind `dm.enabled` (Slice 1); the legacy flow described here is still the default.

Yes, but "tuning" here should mean prompt engineering and code guards measured against a small evaluation set, not fine-tuning model weights. Fine-tuning needs hundreds of labelled examples of good effect mappings that we do not have, and it would lock us to one model. Most of the problems above are better fixed in code, because code rules hold every time and prompts only shift odds.

**1. Code guards first (most effect for the effort).**

- **Investment detector:** if a firm's own move spends money and a scenario gives that firm a positive appeal, capacity, access or cost multiplier, convert it to the matching invest\_\* with the move's EUR amount (or reject it and log why). This alone fixes problem 1 and makes the stocks and cash matter.
- **No double growth:** reject expenditure or growth\_pct\_yr effects whose note only restates the configured growth.
- **Status quo means no permanent effects:** the scenario marked status quo may carry at most exogenous noise, no firm multipliers.
- **Drop no-op effects** (mul 1.0, add 0) before they reach the logs.
- **Unit check on moves:** parse amounts like "50k" or "20M" and normalise to EUR million, flag anything under 0.1 or above the investment cap.

**2. Prompt changes.**

- **Firm prompt:** state the units with an anchor ("monthly revenue is about 44, cash about 136, a typical R&D budget 1.3 per month") and list what each kind of move costs and when it pays off (capacity arrives after 1 month; R&D after 12).
- **Generator prompt:** ban price talk ("prices are set by the market engine; describe changes to costs, demand, capacity, access"), require at least one scenario where a move fails or backfires, and use neutral titles.
- **Evaluator prompt:** add two or three short worked examples (few-shot) showing a move "invest 20 in R&D" becoming invest\_knowledge 20 and a rival reaction becoming a small market\_access change; say that the configured growth is already applied.

**3. Measure before and after.** Build an evaluation set of about 20 fixed situations (state + moves), run each prompt version on it with the same model, and score automatically: share of investment moves routed to invest\_\*, share of effects rejected by validation, double-growth count, status-quo cleanliness, wildcard share, cost per round. Keep a prompt change only if the scores improve. This is cheap: about 0.0003 USD per round with mistral-nemo, so 20 situations x 5 versions is about 0.03 USD.

**4. Model choice.** mistral-nemo is the cheapest usable model and was right for testing the flow. The evaluator is the one call where judgement matters most; running only the evaluator on a stronger model (still a few cents per run) is likely worth more than any prompt wording. The evaluation set above is how to decide that with numbers.

Suggested order: code guards, then the evaluation set, then prompt edits and the evaluator model, scored on that set.

## Same 3 rounds on Sonnet

Run `sonnet_3rounds` (anthropic/claude-sonnet-5.5 for all three roles, same prompts, same seed): 15 calls, 0 fallbacks, 0.146 USD, about 0.05 USD per round (the evaluator is 70% of it). Example in `sim-backend/examples/sonnet_3rounds/`.

| Problem from the mistral-nemo run | Sonnet |
| --- | --- |
| 1. Investments never paid for | Partly fixed: it used invest\_knowledge for F1's EUR 15M R&D and booked marketing spend as named one-off costs, but only in some scenarios. The sampled scenarios still gave small unpaid appeal and cost gains, so cash only grew by profit |
| 2. Market growth double counted | Fixed: no expenditure jumps; market expansion went to a small outside-option change |
| 3. Price-setting by narrative | Mostly fixed; narratives talk about cost and appeal |
| 4. Units mixed up | Fixed: moves in EUR M sized to cash ("EUR 15M R&D, keep EUR 125M reserve") and they read utilisation ("60% utilised, so no expansion") |
| 5. Status quo with gifts | Mostly fixed: status quo scenarios empty or tiny (x1.003) |
| 6. Success-biased titles | Fixed: "Spending outpaces payoff", "Execution shortfall at one firm" |
| 8. Firms converge | Still converge: all three end up on R&D plus marketing |

**Conclusion.** A stronger model fixes most judgement problems, but not problem 1, because it is structural: whether a move's cost is charged depends on which scenario is sampled. The cost of a move has to be booked from the move itself, in every scenario. That is the code fix to make next (cost booked once per move, then scenarios only describe outcomes).
