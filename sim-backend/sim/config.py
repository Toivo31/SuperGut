"""Default parameters. Every modelling choice lives here, with its source.

Units: money in EUR million per month; quantity in normalised units where the
base marginal cost is 1.0 per unit; one round = one month.
Sources: "data" = /mnt/project-files/vireon-data (Dec 2025 - Nov 2026),
"lit" = research reports in /mnt/project-files/research, "assumption" = our choice.
"""
import copy
import json
import os

DEFAULT_CONFIG = {
    "schema_version": "0.1",
    "seed": 42,
    "n_firms": 3,                      # assumption, adjustable
    "rounds": 3,
    "round_length": "month",

    # --- base firm (identical firms at start), data: Vireon equipment lines ---
    "base_firm": {
        "equipment_revenue_per_month": 28.82,   # data: pumps+separators, 345.8 M/yr
        "equipment_gross_margin": 0.316,        # data: 109.0 / 345.8
        "service_gross_profit_per_month": 7.15, # data: lifecycle service gross margin 85.9 M/yr
        "operating_margin_target": 0.10,        # assumption: sets fixed cost (opex not in data)
        "total_revenue_per_month": 43.89,       # data: 526.7 M/yr incl. service
        "rd_intensity": 0.03,                   # assumption: R&D spend / total revenue, inside fixed cost
        "cash_months_of_revenue": 3.0,          # assumption: starting cash = 3 months revenue
        "market_access": 0.9,                   # assumption: reaches 90% of the market, room to grow
        "target_utilisation": 0.60,             # calibrated: gives ~0.9 tariff pass-through, matching Vireon's
                                                # 12% surcharge on ~13 pp extra duty (2025 pumps); 0.8 gave 0.3
    },

    # --- demand and price game ---
    "demand": {
        "form": "CES with outside option",      # earlier spec; Bertrand-Nash, differentiated
        "share_per_firm": 0.05,                 # assumption: each firm ~5% of the market
        "sigma": None,                          # None = calibrate to the data margin (earlier spec: ~3)
        "sigma_bounds": [1.2, 12.0],
    },
    "capacity_curve": {
        "kappa": 1.0,      # lit (Besanko et al. 2010 style soft cap): mc = c (1 + kappa u^rho)
        "rho": 10.0,       # lit: steepness; near-flat below ~80% utilisation
    },
    "solver": {"damping": 0.6, "tol": 1e-9, "max_iter": 300, "price_upper_mult": 20.0,
               "projection_tol": 1e-6},   # looser tolerance for the long-run previews (speed)

    # --- markets and exogenous variables ---
    "markets": [
        {
            "market_id": "M1",
            "name": "Single equipment market",
            "growth_pct_yr": 3.0,          # data: Europe dosing-pump market 2.8-3.1%/yr
            "input_cost_index": 1.0,       # multiplies every firm's marginal cost
            "fx_usd_per_eur": 1.16,        # data: ECB, Nov 2026; neutral unless fx_exposure != 0
            "interest_rate_pct_yr": 3.0,   # assumption; pays interest on cash via wildcard
            "tariff_pct": {},              # firm_id -> ad valorem cost add-on, default 0
            "fx_exposure": {},             # firm_id -> elasticity of cost to FX, default 0
            "outside_option_weight": None, # None = calibrated so each firm has share_per_firm
            "expenditure_per_month": None, # None = calibrated from revenue / share
        }
    ],

    # --- stocks (research: Firm stock variables for price sim.md) ---
    "stocks": {
        "capacity_depreciation_yr": 0.10,     # lit: ~10%/yr
        "capacity_build_lag_rounds": 1,       # lit: arrives one round after spend (K+S model)
        "capex_months_of_base_cost": 6.0,     # assumption: price of 1 unit/month of capacity = 6 x base mc
        "knowledge_depreciation_yr": 0.15,    # lit: 15%/yr convention (estimates 20-35%)
        "knowledge_lag_rounds": 12,           # lit: 1-2.5 yrs, lower end (decided 2026-11-28)
        "knowledge_noise_sd": 0.30,           # assumption: lognormal success noise on R&D spend
        "knowledge_elasticity_mc": 0.08,      # calibrated: total 0.16 gives a ~20%/yr private return on R&D
        "knowledge_elasticity_appeal": 0.08,  # (lit 20-30%, Hall-Mairesse-Mohnen 2010; elasticity range 0.01-0.25)
        "customer_churn_yr": 0.17,            # lit + data: 15-19%/yr; Vireon renewals 94->84%
        "customer_access_elasticity": 0.30,   # assumption: access = a0 (B/B0)^0.3, capped at 1
        "maintenance_investment": True,       # assumption: base capex/R&D replace depreciation (inside F)
        "cash_gate": "scale_down",            # investment above cash is scaled down to available cash
    },

    # --- strategy layer ---
    "strategy": {
        "discount_rate_yr": 0.08,             # Tuomas: parameter, arbitrary start 8%
        "n_scenarios_min": 3,
        "n_scenarios_max": 6,
        "apply_mode": "sample",               # "sample" one scenario, or "ev" (continuous effects only)
        "decision_model_enabled": True,       # False = skip the decision model, use the fallback every round
        "decision_model": "uniform",          # "uniform" | "random" | "http" | "python:module:ClassName"
        "decision_model_url": None,           # for "http": POST the request JSON here
        "decision_model_timeout_s": 60,       # for "http"
        "decision_model_fallback": "uniform", # used when disabled, and for any round where the model fails
        "move_max_words": 60,
        "limits": {"mul_min": 0.5, "mul_max": 2.0,
                   "wildcard_abs_max_months_revenue": 12.0,   # set parameter: one-off money cap, 12 months of revenue (~EUR 345M); Tuomas 2026-11-29
                   "investment_max_months_revenue": 2.0,      # set parameter: one investment cap, ~EUR 58M
                   "wildcard_note_min_words": 3,               # a wildcard must name its cause
                   "flag_wildcard_share_above": 0.5},          # scenarios above this get a flag in the log
        "preview_horizon_months": 120,         # long-run NPV preview per scenario (code only, no LLM); long
                                               # enough for R&D, whose payoff turns positive after ~5-10 yrs
    },

    # --- dungeon master (docs/dm-spec.md). On by default since 2026-11-28; set dm.enabled false for the legacy flow. ---
    # Every value below is a SET PARAMETER (spec section 10 default unless marked "decided").
    "dm": {
        "enabled": True,                      # DM on by default (decided 2026-11-28); False = legacy evaluator-LLM effects
        "no_roll_threshold_eur_m": 0.5,
        "band_cuts": [-1.0, 0.0, 1.0],
        "ladder_step_logit": 1.0,
        "coverage_cap": 4.0,
        "proficiency_bonus": 0.4,
        "reference_m": 0.4,                   # reference firm for the uplift table: average stocks, in-domain
        "default_in_domain": True,            # decided: Slice 1 has no rater, so every move counts as in-domain
        "default_level": "standard",          # decided: Slice 1 has no rater; every roll move is rated standard
        "rater_source": "llm",                # DC rater: "llm" (the dm_rater LLM call) | "decision_model" (its
                                              # rate_moves(); the LLM rater is the fallback if it fails)
        "modifier_weights": {"knowledge": 0.5, "customer_base": 0.5,   # spec: 0.3-0.7, midpoint
                             "growth": 1.0, "financing": 1.0},         # decided: one logit per unit of excess
        "modifier_clip": 1.0,
        "growth_threshold_yr": 0.20,          # spec: 15-25%/yr, midpoint
        "partial_share": 0.5,
        "fail_forward_share": 0.10,
        "uplift_cap": 3.0,
        "uplift_overrun_class": "novel",      # the research's u table uses the heavy-tailed class
        "overrun": {"plant": {"dist": "lognormal", "sigma": 0.2},
                    "novel": {"dist": "pareto", "alpha": 2.3}},
        "cash_buffer_months": 1.0,
        "list_price": {
            "marginal_cost_eur_m_per_pct": 4.1,    # spec: 3.5-4.7 per -1%, midpoint
            "fixed_cost_eur_m_per_pct": 2.45,      # spec: 2.1-2.8 per -1%, midpoint
            "customer_base_eur_m_per_pct": 3.2,    # spec: ~3.2 per +1%
            "market_access_k_eur_m": 60.0,         # decided: k in k*ln((1-n0)/(1-n1)); 0.90->0.91 costs ~6.3M,
        },                                         # about the spec's EUR 6M a year for one new region
        "lags_rounds": {"capacity": 1, "appeal": 12, "marginal_cost": 12, "fixed_cost": 12,   # capacity, appeal: engine lags used
                        "market_access": 3, "customer_base": 1},   # spec ranges, lower ends; capacity/appeal = engine
        "max_reasks": 1,
        "external_targets": ["marginal_cost", "appeal", "capacity", "market_access", "fixed_cost", "wildcard"],
        "external_max_pct": 10,
        "external_rule": "collision",         # invented outside hits: "collision" (only firms whose moves chase the
                                              # same input this month, on that input), "pool_only" (none), "free"
        "collision_max_pct": 5,               # cap per line under "collision"
        "outcome_source": "scenarios",        # "scenarios": the DC shapes the scenario mix (tier 1); "d20": code rolls
                                              # each move first, the judge writes what follows; "jev": the decision
                                              # model's roll_outcomes(request), d20 if it has none
        "side_downside": True,                # roll-first: a firm's own move can also have a small bad side effect
        "side_cost_max_pct": 5,               # cap on that bad side effect (same as collision_max_pct)
        "serendipity_max_pct": 2,             # roll-first: cap on a lucky side gain from a firm's own move               # decided: an outside event moves one input by at most 10%
        "recent_external_rounds": 2,
        "decision_model_when_uniform": "prior",
        # tier 1 dynamics (research 'Nonlinear dynamics for the DM'); numbers live in sim/data/dm_params.json
        "odds_model": "d20",                  # default d20 (decided 2026-11-28); "logistic" = old curve; "d20" = D&D check (sim/rulebook.py, numbers in sim/data/dm_params.json)
        "dynamics": {"rater": True,       # rater LLM: level + bounded price multiplier, precedent book
                     "events": True},     # outside events drawn in code from a written pool   # decided: with the DM on, the uniform stub is replaced by code priors
    },

    # --- LLM ---
    "llm": {
        "provider": "openrouter",
        "base_url": "https://openrouter.ai/api/v1/chat/completions",
        "model": "anthropic/claude-haiku-5.5",  # fast and cheap ($0.10/$0.50 per M tokens, ~$0.002/round); was mistral-nemo
        "firm_model": None,                   # optional: model for the firm agents (role "firm:"), overrides role_models
        "judge_model": None,                  # optional: model for the judge (generator, evaluator, DM roles, briefing)
        "role_models": {"dm_": "openai/gpt-4o-mini"},  # role prefix -> model, longest prefix wins. DM roles on 4o-mini: nemo failed criterion 3 (84% vs 95%)
        "api_key": None,                      # from env OPENROUTER_API_KEY or the git-ignored file .openrouter_key
        "temperature": 0.7,
        "max_tokens": 900,
        "timeout_s": 60,
        "retries": 1,
        "prompt_cache": True,                # Claude system-prefix cache + stable OpenRouter routing
        "budget_usd_per_run": 0.50,           # hard stop per run
        "mock": False,                        # True = canned outputs, no network, no cost
    },
    # --- human controls (docs/control-protocol.md). Off by default: the engine never reads the control folder.
    "control": {
        "enabled": False,        # True = pause points, control inbox and human interventions are active
        "pause_at": [],          # preset pauses, "round:point", e.g. "6:moves"; points: round_start moves review round_end
        "pause_every": [],       # pause at this point every round, e.g. ["moves"] for a hands-on game
        "pause_mode": "wait",    # decided: "wait" (process sleeps until resumed) or "exit" (checkpoint, exit code 3; round_end only)
        "interventions": [],     # planned records (moves and shocks), same schema as the inbox
        "poll_s": 0.5,           # how often a paused run checks for resume
    },
    "output_dir": "runs",
    "report": True,          # write <run>/export/report.html after each export (sim/report.py)
    "export": True,          # write the demo output folder <run>/export/ (docs/output-protocol.md)
}


def deep_update(base, upd):
    for k, v in upd.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            deep_update(base[k], v)
        else:
            base[k] = v
    return base


def load_config(path=None, overrides=None):
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if path:
        with open(path) as f:
            deep_update(cfg, json.load(f))
    if overrides:
        deep_update(cfg, overrides)
    apply_model_choice(cfg["llm"])
    if os.environ.get("OPENROUTER_API_KEY"):
        cfg["llm"]["api_key"] = os.environ["OPENROUTER_API_KEY"]
    elif not cfg["llm"]["api_key"]:
        key_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".openrouter_key")
        if os.path.exists(key_file):
            cfg["llm"]["api_key"] = open(key_file).read().strip()
    return cfg


JUDGE_ROLES = ("generator", "evaluator", "dm_", "company_briefing")


def apply_model_choice(llm_cfg, firm_model=None, judge_model=None):
    """Turn the two simple settings (firm agents, judge) into role_models entries. Arguments override the config."""
    firm = firm_model or llm_cfg.get("firm_model")
    judge = judge_model or llm_cfg.get("judge_model")
    rm = dict(llm_cfg.get("role_models") or {})
    if firm:
        rm["firm:"] = llm_cfg["firm_model"] = firm
    if judge:
        llm_cfg["judge_model"] = judge
        rm.update({role: judge for role in JUDGE_ROLES})
    llm_cfg["role_models"] = rm
    return llm_cfg
