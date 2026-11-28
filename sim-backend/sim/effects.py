"""Scenario effects: vocabulary, validation, and application (sample or expected value).

Effect duration rule (Tuomas, 2026-11-28): an effect is either ONE-PERIOD money
(the wildcard) or PERMANENT on an x_i input or an exogenous variable. Investments
persist through the stocks (capacity, knowledge), which carry their own lags and decay.
"""
import copy
import math

X_TARGETS = ["marginal_cost", "appeal", "capacity", "market_access", "fixed_cost"]
STOCK_TARGETS = ["invest_capacity", "invest_knowledge", "customer_base"]
MONEY_TARGETS = ["wildcard"]
EXO_TARGETS = ["expenditure", "growth_pct_yr", "input_cost_index", "tariff_pct",
               "interest_rate_pct_yr", "outside_option_weight", "fx_usd_per_eur"]

TARGET_DOC = {
    "marginal_cost": "x1, permanent. op mul (0.95 = 5% cheaper) or add (per unit, base 1.0)",
    "appeal": "x2 demand shifter, permanent. op mul",
    "capacity": "x3, permanent shock to capacity, op mul (e.g. 0.8 = plant outage that is not repaired)",
    "market_access": "x4 in [0,1], permanent. op mul or add",
    "fixed_cost": "x5, EUR m per month, permanent. op add or mul",
    "wildcard": "x6, ONE-OFF money next round, EUR m (+ gain, - loss), op add. ONLY for money no other target can express (a fine, a settlement, a one-off contract fee, a subsidy). note must name the concrete cause from the narrative. Small: usually under 3",
    "invest_capacity": "spend EUR m on capacity (op add). Paid next round, capacity arrives {capacity_lag} month(s) later, decays 10%/yr",
    "invest_knowledge": "spend EUR m on R&D (op add). Paid next round, lowers mc and raises appeal after {knowledge_lag} months, noisy",
    "customer_base": "one-off shock to the installed customer base stock, op mul (e.g. 0.95 = lose 5% of customers)",
    "expenditure": "EXOGENOUS market size, EUR m per month, permanent. op mul",
    "growth_pct_yr": "EXOGENOUS market growth, op add (percentage points)",
    "input_cost_index": "EXOGENOUS input cost index (all firms), op mul",
    "tariff_pct": "EXOGENOUS tariff on one firm (firm_id required), op add (percentage points)",
    "interest_rate_pct_yr": "EXOGENOUS interest rate, op add (pp)",
    "outside_option_weight": "EXOGENOUS attractiveness of non-purchase / other suppliers, op mul",
    "fx_usd_per_eur": "EXOGENOUS exchange rate, op mul",
}
ALL_TARGETS = X_TARGETS + STOCK_TARGETS + MONEY_TARGETS + EXO_TARGETS

# `add` on an input is bounded like `mul`: the change may not exceed what mul_min..mul_max would do to the
# input's base value (marginal cost and appeal are 1.0 at the base; access is at most 1.0). Fixed cost is in
# EUR m, so its add is capped at FIXED_COST_ADD_MONTHS of equipment revenue (base fixed cost is ~0.4 of it).
ADD_SCALE = {"marginal_cost": 1.0, "appeal": 1.0, "market_access": 1.0}
FIXED_COST_ADD_MONTHS = 0.5
# Level variables must be changed with mul (clipped to mul_min..mul_max); an add could push them to zero or below.
MUL_ONLY = ("capacity", "expenditure", "input_cost_index", "outside_option_weight", "fx_usd_per_eur")
# Rates in percentage points: one effect may move them by at most this much.
PP_ABS_MAX = {"tariff_pct": 50.0, "growth_pct_yr": 10.0, "interest_rate_pct_yr": 10.0}


def validate_effect(e, firm_ids, market_ids, limits, revenue_scale):
    """Return (clean_effect, None) or (None, reason)."""
    try:
        t = str(e.get("target", "")).strip()
        if t not in ALL_TARGETS:
            return None, f"unknown target {t!r}"
        op = str(e.get("op", "add" if t in MONEY_TARGETS + STOCK_TARGETS[:2] else "mul")).strip()
        if op not in ("add", "mul"):
            return None, f"bad op {op!r}"
        v = e.get("value")
        if isinstance(v, bool):
            return None, "value must be a number"
        v = float(v)
        if not math.isfinite(v):
            return None, "value must be a finite number"
        fid = e.get("firm_id")
        mid = e.get("market_id") or "all"
        if mid != "all" and mid not in market_ids:
            mid = "all"
        needs_firm = t in X_TARGETS + STOCK_TARGETS + MONEY_TARGETS + ["tariff_pct"]
        if needs_firm and fid not in firm_ids:
            return None, f"target {t} needs a valid firm_id, got {fid!r}"
        if not needs_firm:
            fid = None
        clipped = False
        lo, hi = limits["mul_min"], limits["mul_max"]
        if op == "mul":
            if not lo <= v <= hi:
                v, clipped = min(max(v, lo), hi), True
        elif t in MUL_ONLY:
            return None, f"{t} must use op mul (a factor between {lo} and {hi})"
        elif t in ADD_SCALE or t == "fixed_cost":
            scale = ADD_SCALE.get(t, FIXED_COST_ADD_MONTHS * revenue_scale / (hi - 1))
            a_lo, a_hi = (lo - 1) * scale, (hi - 1) * scale
            if not a_lo <= v <= a_hi:
                v, clipped = min(max(v, a_lo), a_hi), True
        elif t in PP_ABS_MAX and abs(v) > PP_ABS_MAX[t]:
            v, clipped = max(min(v, PP_ABS_MAX[t]), -PP_ABS_MAX[t]), True
        if t in MONEY_TARGETS + ["invest_capacity", "invest_knowledge"]:
            op = "add"
            key = "wildcard_abs_max_months_revenue" if t == "wildcard" else "investment_max_months_revenue"
            cap = limits[key] * revenue_scale
            if abs(v) > cap:
                v, clipped = max(min(v, cap), -cap), True
            if t != "wildcard" and v < 0:
                return None, "investment must be >= 0"
            if t == "wildcard":
                note = str(e.get("note", "")).strip()
                bad_words = ("wildcard", "windfall", "luck", "pays off", "unexpected gain")
                if len(note.split()) < limits.get("wildcard_note_min_words", 3):
                    return None, "wildcard needs a note naming its concrete cause"
                if any(b in note.lower() for b in bad_words):
                    return None, "wildcard note must name a concrete cause, not luck or a windfall"
        return {"target": t, "op": op, "value": v, "firm_id": fid, "market_id": mid,
                "note": str(e.get("note", ""))[:200], "clipped": clipped}, None
    except (TypeError, ValueError) as ex:
        return None, f"invalid effect: {ex}"


def scale_effect(e, p):
    """Expected-value weighting of one continuous effect by probability p."""
    e = copy.deepcopy(e)
    if e["op"] == "mul":
        e["value"] = 1.0 + p * (e["value"] - 1.0)
    else:
        e["value"] = p * e["value"]
    e["weight"] = p
    return e


def combine(scenarios, probs, mode, rng):
    """Return (list_of_effects_to_apply, chosen_scenario_id or None)."""
    ids = [s["scenario_id"] for s in scenarios]
    if mode == "sample":
        k = rng.choice(len(ids), p=[probs[i] for i in ids])
        return [copy.deepcopy(e) for e in scenarios[k]["effects"]], ids[k]
    if mode == "ev":
        out = []
        for s in scenarios:
            out += [scale_effect(e, probs[s["scenario_id"]]) for e in s["effects"]]
        return out, None
    raise ValueError(f"apply_mode {mode!r}")
