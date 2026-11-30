# Configuration and parameter reference

**In brief.** Every setting the backend reads, with its default and its source. It is meant for the UI builder and the decision-model builder, so neither has to read `config.py`. There are three places settings live:

1. **`sim-backend/sim/config.py`** (`DEFAULT_CONFIG`): the defaults below. Override any key with a JSON file (`python run.py --config my.json`), or with `"config": {...}` in `POST /runs` (see [control-protocol.md](control-protocol.md)). Overrides are deep-merged, so a file needs only the keys it changes.
2. **`sim-backend/configs/`**: ready-made override files. `dm_dynamics.json` is the live dungeon-master setup, used by the main UI (`market_server.py`): the DM defaults plus `dm.outcome_source: "d20"` (roll first) and exactly 4 scenarios (`strategy.n_scenarios_min` and `max` = 4).

**Models.** `llm.model` defaults to `anthropic/claude-haiku-5.5` (fast, about $0.003 a round). `llm.firm_model` sets the firm agents and `llm.judge_model` sets the judge (scenario writer, evaluator, every DM role and the briefing). Both override `llm.role_models`. CLI: `--firm-model`, `--judge-model`.
3. **`sim-backend/sim/data/`**: the DM's data files, which are read when the DM is on.
   - `dm_params.json` is the parameter registry for the DM dynamics. Every value has a `label` (S sourced, S-dir sourced direction only, U unverified lead, D design value) and a `source`, and `tests/test_dynamics.py` fails on an unlabelled entry. Each run copies the entries it read to `export/parameters_used.json`.
   - `reference_moves.csv` holds the 24 human-levelled anchor moves that seed the precedent book.

Every run writes its full resolved configuration to `export/config.json`, with the API key redacted. The tables below were checked against the code on 2026-11-29. Comments in quotes are from the code.

## 1. `DEFAULT_CONFIG` (sim/config.py)

### `top level`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `schema_version` | `"0.1"` | Version of the decision request schema (it becomes 0.2 with the DM on) |
| `seed` | `42` | Random seed for scenario sampling, R&D noise and DM draws |
| `n_firms` | `3` | assumption, adjustable |
| `rounds` | `3` | Months to simulate (CLI `--rounds`) |
| `round_length` | `"month"` | Fixed: one round is one month |

### `base_firm`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `base_firm.equipment_revenue_per_month` | `28.82` | data: pumps+separators, 345.8 M/yr |
| `base_firm.equipment_gross_margin` | `0.316` | data: 109.0 / 345.8 |
| `base_firm.service_gross_profit_per_month` | `7.15` | data: lifecycle service gross margin 85.9 M/yr |
| `base_firm.operating_margin_target` | `0.1` | assumption: sets fixed cost (opex not in data) |
| `base_firm.total_revenue_per_month` | `43.89` | data: 526.7 M/yr incl. service |
| `base_firm.rd_intensity` | `0.03` | assumption: R&D spend / total revenue, inside fixed cost |
| `base_firm.cash_months_of_revenue` | `3.0` | assumption: starting cash = 3 months revenue |
| `base_firm.market_access` | `0.9` | assumption: reaches 90% of the market, room to grow |
| `base_firm.target_utilisation` | `0.6` | calibrated: gives ~0.9 tariff pass-through, matching Vireon's 12% surcharge on ~13 pp extra duty (2025 pumps); 0.8 gave 0.3 |

### `demand`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `demand.form` | `"CES with outside option"` | earlier spec; Bertrand-Nash, differentiated |
| `demand.share_per_firm` | `0.05` | assumption: each firm ~5% of the market |
| `demand.sigma` | `null` | None = calibrate to the data margin (earlier spec: ~3) |
| `demand.sigma_bounds` | `[1.2, 12.0]` | Search range when sigma is calibrated to the margin |

### `capacity_curve`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `capacity_curve.kappa` | `1.0` | lit (Besanko et al. 2010 style soft cap): mc = c (1 + kappa u^rho) |
| `capacity_curve.rho` | `10.0` | lit: steepness; near-flat below ~80% utilisation |

### `solver`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `solver.damping` | `0.6` | Best-response damping of the Nash price solver (0 to 1) |
| `solver.tol` | `1e-09` | Price convergence tolerance |
| `solver.max_iter` | `300` | Iteration cap of the price solver |
| `solver.price_upper_mult` | `20.0` | Upper price bound as a multiple of marginal cost |
| `solver.projection_tol` | `1e-06` | looser tolerance for the long-run previews (speed) |

### `markets[]`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `markets[].market_id` | `"M1"` | Market id used in effects, shocks and the export |
| `markets[].name` | `"Single equipment market"` | Display name (`manifest.market_names`) |
| `markets[].growth_pct_yr` | `3.0` | data: Europe dosing-pump market 2.8-3.1%/yr |
| `markets[].input_cost_index` | `1.0` | multiplies every firm's marginal cost |
| `markets[].fx_usd_per_eur` | `1.16` | data: ECB, Nov 2026; neutral unless fx_exposure != 0 |
| `markets[].interest_rate_pct_yr` | `3.0` | assumption; pays interest on cash via wildcard |
| `markets[].tariff_pct` | `{}` | firm_id -> ad valorem cost add-on, default 0 |
| `markets[].fx_exposure` | `{}` | firm_id -> elasticity of cost to FX, default 0 |
| `markets[].outside_option_weight` | `null` | None = calibrated so each firm has share_per_firm |
| `markets[].expenditure_per_month` | `null` | None = calibrated from revenue / share |

### `stocks`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `stocks.capacity_depreciation_yr` | `0.1` | lit: ~10%/yr |
| `stocks.capacity_build_lag_rounds` | `1` | lit: arrives one round after spend (K+S model) |
| `stocks.capex_months_of_base_cost` | `6.0` | assumption: price of 1 unit/month of capacity = 6 x base mc |
| `stocks.knowledge_depreciation_yr` | `0.15` | lit: 15%/yr convention (estimates 20-35%) |
| `stocks.knowledge_lag_rounds` | `12` | lit: 1-2.5 yrs, lower end (decided 2026-11-28) |
| `stocks.knowledge_noise_sd` | `0.3` | assumption: lognormal success noise on R&D spend |
| `stocks.knowledge_elasticity_mc` | `0.08` | calibrated: total 0.16 gives a ~20%/yr private return on R&D |
| `stocks.knowledge_elasticity_appeal` | `0.08` | (lit 20-30%, Hall-Mairesse-Mohnen 2010; elasticity range 0.01-0.25) |
| `stocks.customer_churn_yr` | `0.17` | lit + data: 15-19%/yr; Vireon renewals 94->84% |
| `stocks.customer_access_elasticity` | `0.3` | assumption: access = a0 (B/B0)^0.3, capped at 1 |
| `stocks.maintenance_investment` | `true` | assumption: base capex/R&D replace depreciation (inside F) |
| `stocks.cash_gate` | `"scale_down"` | investment above cash is scaled down to available cash |

### `strategy`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `strategy.discount_rate_yr` | `0.08` | Tuomas: parameter, arbitrary start 8% |
| `strategy.n_scenarios_min` | `3` | Fewest scenarios per round (`dm_dynamics.json` sets 4) |
| `strategy.n_scenarios_max` | `6` | Most scenarios per round (`dm_dynamics.json` sets 4) |
| `strategy.apply_mode` | `"sample"` | "sample" one scenario, or "ev" (continuous effects only) |
| `strategy.decision_model_enabled` | `true` | False = skip the decision model, use the fallback every round |
| `strategy.decision_model` | `"uniform"` | "uniform" \| "random" \| "http" \| "python:module:ClassName" |
| `strategy.decision_model_url` | `null` | for "http": POST the request JSON here |
| `strategy.decision_model_timeout_s` | `60` | for "http" |
| `strategy.decision_model_fallback` | `"uniform"` | used when disabled, and for any round where the model fails |
| `strategy.move_max_words` | `60` | Word limit for a firm's move text |
| `strategy.limits.mul_min` | `0.5` | Smallest multiplicative effect on one input in one round |
| `strategy.limits.mul_max` | `2.0` | Largest multiplicative effect on one input in one round |
| `strategy.limits.wildcard_abs_max_months_revenue` | `12.0` | set parameter: one-off money cap, 12 months of revenue (~EUR 345M) |
| `strategy.limits.investment_max_months_revenue` | `2.0` | set parameter: one investment cap, ~EUR 58M |
| `strategy.limits.wildcard_note_min_words` | `3` | a wildcard must name its cause |
| `strategy.limits.flag_wildcard_share_above` | `0.5` | scenarios above this get a flag in the log |
| `strategy.preview_horizon_months` | `120` | long-run NPV preview per scenario (code only, no LLM); long enough for R&D, whose payoff turns positive after ~5-10 yrs |

### `dm`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `dm.enabled` | `true` (since 2026-11-28) | DM flow (outcome tags, die check, code odds, priced effects). `false` = legacy evaluator flow, which logs a warning. CLI `--no-dm` |
| `dm.no_roll_threshold_eur_m` | `0.5` | Moves with a budget under this (EUR M), and hold moves, need no roll |
| `dm.band_cuts` | `[-1.0, 0.0, 1.0]` | Logistic odds model only (`odds_model: logistic`): cut points of the four outcome bands |
| `dm.ladder_step_logit` | `1.0` | Logistic odds model only: logits per difficulty level |
| `dm.coverage_cap` | `4.0` | Budget ÷ list budget is capped here before it enters the odds |
| `dm.proficiency_bonus` | `0.4` | Modifier for an in-domain move (logistic model; the d20 model uses `base_modifier` in `dm_params.json`) |
| `dm.reference_m` | `0.4` | reference firm for the uplift table: average stocks, in-domain |
| `dm.default_in_domain` | `true` | Used when the rater is off: every move counts as in-domain. With `dm.dynamics.rater` on, the rater decides |
| `dm.default_level` | `"standard"` | Used when the rater is off: every roll move is rated standard. With the rater on, the rater sets the DC level |
| `dm.modifier_weights.knowledge` | `0.5` | spec: 0.3-0.7, midpoint |
| `dm.modifier_weights.customer_base` | `0.5` | spec: 0.3-0.7, midpoint |
| `dm.modifier_weights.growth` | `1.0` | decided: one logit per unit of excess |
| `dm.modifier_weights.financing` | `1.0` | decided: one logit per unit of excess |
| `dm.modifier_clip` | `1.0` | The stock term of the modifier is clipped to ± this |
| `dm.growth_threshold_yr` | `0.2` | spec: 15-25%/yr, midpoint |
| `dm.partial_share` | `0.5` | Share of the allotment a `partial` outcome delivers |
| `dm.fail_forward_share` | `0.1` | Share of the budget a `failure` still delivers (capped at the allotment) |
| `dm.uplift_cap` | `3.0` | Cap on the band uplift u (the risk markup on list price) |
| `dm.uplift_overrun_class` | `"novel"` | the research's u table uses the heavy-tailed class |
| `dm.overrun.plant.dist` | `"lognormal"` | Cost-overrun distribution for plant-type moves |
| `dm.overrun.plant.sigma` | `0.2` | Its lognormal sigma |
| `dm.overrun.novel.dist` | `"pareto"` | Cost-overrun distribution for novel moves (heavy-tailed) |
| `dm.overrun.novel.alpha` | `2.3` | Its Pareto tail index |
| `dm.cash_buffer_months` | `1.0` | Headroom = cash minus this many months of operating cost |
| `dm.list_price.marginal_cost_eur_m_per_pct` | `4.1` | spec: 3.5-4.7 per -1%, midpoint |
| `dm.list_price.fixed_cost_eur_m_per_pct` | `2.45` | spec: 2.1-2.8 per -1%, midpoint |
| `dm.list_price.customer_base_eur_m_per_pct` | `3.2` | spec: ~3.2 per +1% |
| `dm.list_price.market_access_k_eur_m` | `60.0` | decided: k in k*ln((1-n0)/(1-n1)); 0.90->0.91 costs ~6.3M, |
| `dm.lags_rounds.capacity` | `1` | capacity, appeal: engine lags used |
| `dm.lags_rounds.appeal` | `12` | capacity, appeal: engine lags used |
| `dm.lags_rounds.marginal_cost` | `12` | capacity, appeal: engine lags used |
| `dm.lags_rounds.fixed_cost` | `12` | capacity, appeal: engine lags used |
| `dm.lags_rounds.market_access` | `3` | spec ranges, lower ends; capacity/appeal = engine |
| `dm.lags_rounds.customer_base` | `1` | spec ranges, lower ends; capacity/appeal = engine |
| `dm.max_reasks` | `1` | How often the narrator is asked again when the coverage rules fail, before the template fill |
| `dm.external_targets` | `["marginal_cost", "appeal", "capacity", "market_access", ...` | Inputs an outside (unfunded) scenario line may move |
| `dm.external_max_pct` | `30` | Cap on an outside line under `external_rule: free` (tripled 2026-11-29, was 10) |
| `dm.external_rule` | `"collision"` | Invented outside hits: `collision` keeps them only for firms whose moves chase the same input this month, on that input; `pool_only` drops them all; `free` is the old rule (any firm, up to `external_max_pct`) |
| `dm.collision_max_pct` | `15` | Cap per line under `collision` (tripled 2026-11-29, was 5) |
| `dm.outcome_source` | `"scenarios"` | `scenarios`: the DC shapes the scenario mix (tier 1). `d20` (set in `dm_dynamics.json`): code rolls each move first and the narrator writes what follows. The third value asks the decision model's `roll_outcomes(request)` and falls back to d20 |
| `dm.side_downside` | `true` | Roll first: a firm's own move can also have a small bad side effect |
| `dm.side_cost_max_pct` | `15` | Cap on that bad side effect, in % (tripled 2026-11-29, was 5) |
| `dm.serendipity_max_pct` | `6` | Cap on a lucky side gain from a firm's own move, in % (tripled 2026-11-29, was 2) |
| `dm.recent_external_rounds` | `2` | Outside event types used in this many recent rounds are discouraged, for variety |
| `dm.decision_model_when_uniform` | `"prior"` | With the DM on, a `uniform` decision model or fallback is replaced by this. `prior` uses code priors; with the rater on the request carries no priors, so it picks uniformly |
| `dm.odds_model` | `"d20"` | `d20` (the default since 2026-11-28: D&D check, DC ladder, d20 + modifier, degrees of success; `sim/rulebook.py`, numbers in `dm_params.json`) or `logistic` (the Slice 1 bands) |
| `dm.dynamics.rater` | `true` | rater LLM: level + bounded price multiplier, precedent book |
| `dm.dynamics.events` | `true` | outside events drawn in code from a written pool (`sim/events.py`, numbers in `dm_params.json`) |

### `llm`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `llm.provider` | `"openrouter"` | Only `openrouter` is supported |
| `llm.base_url` | `"https://openrouter.ai/api/v1/chat/completions"` | Chat-completions endpoint |
| `llm.model` | `"anthropic/claude-haiku-5.5"` | fast and cheap ($0.10/$0.50 per M tokens, about $0.002 a round); was mistral-nemo |
| `llm.firm_model` | `null` | Optional model for the firm agents (role `firm:`); overrides `role_models`. CLI `--firm-model` |
| `llm.judge_model` | `null` | Optional model for the judge roles (generator, evaluator, every DM role, briefing); overrides `role_models`. CLI `--judge-model`. The main UI's picker defaults to Claude Haiku 5.5 |
| `llm.role_models.dm_` | `"openai/gpt-4o-mini"` | role prefix -> model, longest prefix wins. DM roles run on 4o-mini unless `llm.judge_model` is set |
| `llm.api_key` | `null` | from env OPENROUTER_API_KEY or the git-ignored file .openrouter_key |
| `llm.temperature` | `0.7` | Sampling temperature for all roles |
| `llm.max_tokens` | `900` | Reply length cap per call |
| `llm.timeout_s` | `60` | Per-call timeout in seconds |
| `llm.retries` | `1` | Retries per failed call, with backoff |
| `llm.prompt_cache` | `true` | Claude system-prefix cache breakpoint and stable OpenRouter routing; other models keep implicit provider caching |
| `llm.budget_usd_per_run` | `0.5` | hard stop per run, in USD |
| `llm.mock` | `false` | True = canned outputs, no network, no cost |

### `control`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `control.enabled` | `false` | True = pause points, control inbox and human interventions are active |
| `control.pause_at` | `[]` | preset pauses, "round:point", e.g. "6:moves"; points: round_start moves review round_end |
| `control.pause_every` | `[]` | pause at this point every round, e.g. ["moves"] for a hands-on game |
| `control.pause_mode` | `"wait"` | decided: "wait" (process sleeps until resumed) or "exit" (checkpoint, exit code 3; round_end only) |
| `control.interventions` | `[]` | planned records (moves and shocks), same schema as the inbox |
| `control.poll_s` | `0.5` | how often a paused run checks for resume |

### `top level`

| Key | Default | Meaning and source |
| --- | --- | --- |
| `output_dir` | `"runs"` | Where runs are written (`runs/<run_id>/`) |
| `report` | `true` | write <run>/export/report.html after each export (sim/report.py) |
| `export` | `true` | write the demo output folder <run>/export/ (docs/output-protocol.md) |

**Environment.** `OPENROUTER_API_KEY` overrides `llm.api_key`. If neither is set, the key is read from the git-ignored file `sim-backend/.openrouter_key`. `VIREON_DATA_DIR` is the data folder for `calibrate.py`.

## 2. DM parameter registry (sim/data/dm_params.json)

Read only with the DM on (`dm.enabled`), mostly by the d20 rulebook, the rater and the event pool. To retune an event or the rulebook, edit `value` and keep `label` and `source` honest. To add an outside event, see [demo-live-hookup.md](demo-live-hookup.md), section 7.

| Parameter | Value | Label | Source |
| --- | --- | --- | --- |
| `rater_menu` | `[0.33, 0.5, 0.7, 1.0, 1.4, 2.0, 3.0]` | D | menu spans the band below; ratio space against anchoring (arXiv 2505.15392; Lou & Sun 2412.06593) |
| `band_novel_log` | `1.0986` | D | ln 3: P10-P90 of a lognormal with sigma ~0.86, between roads (0.16) and nuclear (0.70+) cost dispersion (Flyvbjerg 2006; Budzier & Flyvbjerg 2018) |
| `band_precedented_log` | `0.5306` | D | ln 1.7: sigma ~0.41 once a move type has precedents |
| `close_precedents_for_narrow_band` | `3` | D | design |
| `weights_novel` | `{"llm": 0.7, "precedent": 0.0}` | D | remaining weight shrinks toward the yardstick |
| `weights_follow` | `{"llm": 0.3, "precedent": 0.6}` | D | design |
| `weights_distinguish` | `{"llm": 0.6, "precedent": 0.2}` | D | design |
| `follow_tolerance_log` | `0.22` | D | +-25% around the precedent price |
| `precedent_half_life_months` | `24` | D | precedent as a depreciating capital stock (Landes & Posner 1976, direction only) |
| `precedent_similarity_min` | `0.3` | D | token Jaccard on the neutral paraphrase |
| `precedent_top_k` | `4` | D | show several precedents, not one anchor (Lou & Sun) |
| `blind_reprice_share` | `0.1` | D | retain-after-check guard against compounding bad rulings |
| `joint_cap_logits` | `1.5` | D | difficulty and price multiplier must not both say 'hard' |
| `x_log_cap` | `[-0.6931, 0.6931]` | D | per input per round, matches the validator's 0.5-2.0 multiplier clip |
| `tariff_regime_levels_pp` | `[0, 10, 25]` | D | states baseline / +10pp / +25pp on top of the configured tariff |
| `tariff_regime_monthly_transitions` | `[[0.975, 0.02, 0.005], [0.03, 0.96, 0.01], [0.01, 0.03, 0...` | D | 2-6 major US tariff announcements a year (USITC 2018 summary, inference); rows sum to 1 |
| `uncertainty_on_monthly` | `0.028` | S | about one uncertainty shock every 36 months (Bloom 2009) |
| `uncertainty_persistence_monthly` | `0.71` | S | half-life about 2 months (Bloom 2009) |
| `uncertainty_hazard_multiplier` | `2.0` | S-dir | high state: volatility doubles (Bloom 2009); applied to tariff-change odds |
| `ad_petition_p0_monthly` | `0.003` | D | report range 0.2-0.5%/month per product line |
| `ad_petition_odds_per_sd` | `1.33` | S | 1-SD currency appreciation raises filings 33% (Knetter & Prusa, via USITC WP 2018-10-A); here applied to the firm's 12-month share growth |
| `ad_petition_share_growth_sd` | `0.2` | D | SD of relative 12-month share growth used to scale the covariate |
| `ad_duty_pp_range` | `[10, 30]` | D | report range 10-100% ad valorem; lower part used |
| `ad_duty_probability` | `0.5` | D | share of petitions ending in a duty |
| `ad_duty_lag_months` | `9` | D | report range 6-12 months |
| `disruption_p0_monthly` | `0.0075` | D | report range 0.5-1%/month; no frequency source |
| `disruption_high_util` | `0.9` | D | odds doubled above this utilisation |
| `disruption_high_util_odds` | `2.0` | D | design |
| `disruption_capacity_pct_range` | `[10, 40]` | D | sized to the -7.2% announcement value loss (Hendricks & Singhal) |
| `disruption_mc_pct_range` | `[5, 15]` | D | design |
| `disruption_months_range` | `[1, 6]` | D | design |
| `retaliation_probability` | `0.1` | U | about 10% of temporary trade barriers are retaliatory (Furceri et al., CEPR DP17853); used as P(retaliation / US hike) |
| `retaliation_lag_months` | `3` | S | median lag 81-100 days (CEPR DP17853) |
| `retaliation_escalation_multiplier` | `2.0` | D | after retaliation, odds of a further US hike doubled |
| `retaliation_escalation_months` | `6` | D | design |
| `dc_table` | `{"routine": 10, "standard": 15, "hard": 20, "very_hard": ...` | S | D&D 5e typical difficulty classes: easy 10, medium 15, hard 20, very hard 25, nearly impossible 30 (Dungeon Master's Guide; D&D Free Rules 2024, 'Playing the game') |
| `base_modifier` | `4` | S | a competent professional: ability +2 and proficiency +2, a level-1 proficient character (D&D 5e Player's Handbook). Gives 50% at DC 15, matching the research's 'list price buys an even chance at standard' (Tullock contest) |
| `points_per_logit` | `5` | D | 1 logit of the economic score = 5 d20 points: both move a mid-range chance by about 25 points (logistic slope 0.25 vs 5% per point) |
| `success_at_cost_margin` | `2` | U | fail by 1-2: success at a cost (Dungeon Master's Guide 2014 p. 242, wording not verified) |
| `failure_margin` | `5` | S-dir | fail by 5 or more: a worse failure (DMG 2014 p. 242 'degrees of failure'); 3-4 short = partial |
| `min_success_scenarios` | `1` | D | Tuomas: a difficult project still gets a success scenario |
| `min_shortfall_scenarios` | `1` | D | die check: every roll move can fall short |

## 3. Command-line tools

All run from `sim-backend/`.

| Command | Flags | What it does |
| --- | --- | --- |
| `run.py` | `--config`, `--rounds`, `--mock`, `--apply-mode sample\|ev`, `--decision`, `--no-decision-model`, `--run-id`, `--resume <run dir>`, `--dm`, `--no-dm`, `--firm-model <id>`, `--judge-model <id>`, `--control`, `--interventions <file>`, `--pause-at r:point`, `--pause-every point`, `--pause-mode wait\|exit` | Run a simulation. Pause points are `round_start`, `moves`, `review` and `round_end` |
| `serve.py` | `--host` (default 127.0.0.1), `--port` (8765), `--runs-dir` (default `sim-backend/runs`) | The local HTTP API for a UI ([control-protocol.md](control-protocol.md) section 5, [demo-live-hookup.md](demo-live-hookup.md)) |
| `ctl.py <run_dir>` | `status`, `list`, `view`, `pause [--at]`, `resume`, `move <firm> <text> [--budget EUR M] [--rationale] [--round] [--at moves\|review]`, `shock <target> <set\|add\|mul> <value> [--firm] [--market] [--duration rounds] [--headline] [--note] [--round] [--at]` | Human controls from the shell. `--duration` applies to exogenous targets only. Stop and cancel are API or control-file actions ([control-protocol.md](control-protocol.md) section 13) |
| `calibrate.py` | `--data-dir` (or `VIREON_DATA_DIR`), `--out`, `--bootstrap N`, `--fit-rho`, `--fx-exposure`, `--price-lag` (months, default 1), `--no-sensitivity` | Optional strategy-off calibration ([calibration.md](calibration.md)) |
| `sanity_checks.py` | none | Single-shock table and tariff pass-through |
| `tools/verify_calm.py` | `--mock` or `--url` or `--run`, `--rounds`, `--dm`, `--out`, `--token-limit` (default 1536, the current CALM release's limit) | Checks the CALM scorer hookup ([project-calm.md](project-calm.md)) |
| `tools/eval_dm.py` | `--repeats`, `--mock`, `--limit N` (first N situations), `--resume`, `--model`, `--workers`, `--out`, `--report`, `--live-run` | DM test harness ([dm-results.md](dm-results.md)) |
| `tools/dm_label_tools.py` | `kappa <csv> [--rater]`, `stories <run> [--n] [--seed] [--out]`, `plaus <csv> [--judge]` | Human-label tools for the anchor moves and story plausibility |
| `tools/render_llm_log.py <run>` | none | Readable log of every LLM call |
| `tools/report_run.py <run>` | `--out <file>` | Rebuild `export/report.html` |
| `tools/export_run.py <run> [...]` | none | Rebuild `export/` for existing runs |
