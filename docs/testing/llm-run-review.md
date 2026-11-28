# LLM calls, prompts and tests: first live run review

Snapshot of the Claude Doc https://claude.ai/artifact/TYREm4uCsZoKa6udvJkn2R (2026-11-28). The doc is the editable version.

## Brief

The code does what the design says: 29 automated tests pass, and 8 shocks whose outcomes were predicted in writing before they ran all moved in the predicted direction, at the predicted time, with the predicted persistence (details in [shock-tests.md](shock-tests.md)). The weak link is the LLM layer: in a live 3-round run the effect evaluator never routed an investment through the stocks. It granted free permanent multipliers instead ("R&D bears fruit", appeal x1.1), so the stock mechanics were bypassed.

## Output files (there is no UI)

Each run writes `runs/<run_id>/`; the live run is copied to `sim-backend/examples/live_3rounds/`.

| File | One per | What is in it |
| --- | --- | --- |
| config.json | run | Every parameter used; the API key is replaced by `<redacted>` |
| round_NNN.json | round | Prices, shares, profits, stocks, moves, scenarios with effects and rejected effects, probabilities, chosen scenario, applied effects, next round's inputs, short LLM call summary |
| decision_round_NNN_request.json | round | Exactly what the decision model receives |
| llm_calls_round_NNN.json | round | Every LLM call in full: system prompt, user message, raw reply, parsed output, tokens, cost |
| summary.json | run | Calibration, NPV per firm, LLM cost and fallbacks, flat time series |
| llm_call_log.md | run | Readable rendering, made with `python tools/render_llm_log.py runs/<run_id>` |

## Walkthrough of the live run (`live_3rounds`, mistral-nemo, uniform decision stub)

| Call | Goes in | Comes out | Tokens in / out |
| --- | --- | --- | --- |
| Firm strategist x3 | Role, "prices are automatic", objective; public data + own private data | `{move, rationale}` | ~650 / 45 |
| Scenario generator | Neutral game master rules; full state + all moves | 5 scenarios with narratives | ~2,500 / 360 |
| Effect evaluator | Allowed targets and mapping rules; state + moves + scenarios | Effects per scenario | ~3,500 / 750 |
| Decision model (stub) | Decision request with impact previews | Probabilities (0.2 each) | none |

- Round 1: F1 cost cut, F2 "Invest 20M in R&D", F3 capacity "(EUR 50k investment)". Effects: F2 appeal x1.1, F3 capacity x1.1, all costs x0.95, expenditure x1.03, nothing. Sampled expenditure x1.03.
- Round 2: F1 "EUR 20m to R&D", F2 "10M marketing", F3 "R&D (EUR 50k)". Sampled expenditure x1.03 again.
- Round 3: all three chose marketing/customer acquisition; every scenario became market_access multipliers. Sampled "mostly status quo", which still carried market_access x1.02 for all.
- Outcome: price 1.4628 to 1.4686, profit 4.72 to 5.35 per firm per month, all from the two expenditure jumps; identical NPVs; 15 calls, 0 fallbacks, 0.0008 USD.

## Problems found in the LLM outputs

| # | Problem | Why it matters |
| --- | --- | --- |
| 1 | Investments never paid for: no invest_capacity / invest_knowledge in 3 rounds, though 5 of 9 moves were investments | Stocks and cash bypassed; +10% appeal via R&D would cost ~EUR 225M and 12 months |
| 2 | Market growth double counted (expenditure x1.03 in a month on top of 3%/yr; once growth +5) | Two jumps = about two years of growth in 3 months |
| 3 | Price-setting by narrative ("price war" as a 5% cost cut) | Prices belong to the Nash layer |
| 4 | Units mixed up ("EUR 50k" where money is EUR million) | Investments off by 1,000x once routed |
| 5 | Status quo scenario carried permanent gifts | Small gifts accumulate |
| 6 | Success-biased titles ("Bears Fruit", "Pays Off") | Optimistic scenario sets |
| 7 | Filler effects (mul 1.0) | Noise |
| 8 | Moves converge, firms stay symmetric | Dull demos |

## Should the prompts be tuned, and how

Yes, by prompt engineering plus code guards measured on an evaluation set, not by fine-tuning weights (no labelled data, would lock in one model).

1. Code guards first: investment detector (convert a spending firm's free multipliers into invest_* with the stated amount); reject expenditure/growth effects that restate configured growth; status quo carries no firm multipliers; drop no-op effects; normalise "50k"/"20M" amounts and flag out-of-range ones.
2. Prompt changes: firm prompt gets unit anchors and a price list with lags; generator bans price talk, needs one failure scenario, neutral titles; evaluator gets 2 to 3 worked examples and is told growth is already applied.
3. Measure: ~20 fixed situations, score each prompt version on invest_* routing rate, rejection rate, double growth, status-quo cleanliness, wildcard share, cost. About 0.03 USD for 5 versions.
4. Model: try a stronger model for the evaluator only; decide with the evaluation set.

## Same 3 rounds on Sonnet

Run `sonnet_3rounds` (anthropic/claude-sonnet-5.5 for all roles, same prompts, same seed): 15 calls, 0 fallbacks, 0.146 USD, about 0.05 USD per round (the evaluator is 70% of it). Example in `sim-backend/examples/sonnet_3rounds/`.

| Problem from the mistral-nemo run | Sonnet |
| --- | --- |
| 1. Investments never paid for | Partly fixed: used invest_knowledge for a EUR 15M R&D move and booked marketing spend as named one-off costs, but only in some scenarios; the sampled scenarios still gave small unpaid gains |
| 2. Market growth double counted | Fixed |
| 3. Price-setting by narrative | Mostly fixed |
| 4. Units mixed up | Fixed: moves in EUR M sized to cash, and firms read their utilisation |
| 5. Status quo with gifts | Mostly fixed (empty or x1.003) |
| 6. Success-biased titles | Fixed |
| 8. Firms converge | Still converge (all on R&D plus marketing) |

A stronger model fixes most judgement problems but not problem 1, which is structural: whether a move's cost is charged depends on which scenario is sampled. The cost has to be booked from the move itself.
