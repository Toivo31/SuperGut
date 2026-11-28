"""D&D-style rulebook for the DM: difficulty classes, a d20 check and degrees of success.

The rater LLM picks the level (the DC); code holds the modifiers (from the firm's stocks, in the economic
score's logits, converted at points_per_logit). The check is the D&D one: d20 + modifier against the DC.
Degrees: meet the DC = success; miss by 1-2 = success at a cost; miss by 3-4 = partial; miss by 5+ = failure.
All numbers live in sim/data/dm_params.json with labels and sources.

These odds are the DM's internal view. They shape how many scenarios of each outcome the narrator writes and
size the stakes; they are NOT sent to the decision model, which estimates the likelihoods itself.
"""
from .params import P


def p_at_least(target, mod):
    """P(d20 + mod >= target), continuous in mod, clipped to [0, 1]."""
    return min(1.0, max(0.0, (21.0 - target + mod) / 20.0))


def d20_bands(level, mod_points):
    if level == "no_roll":
        return {"success": 1.0, "success_with_cost": 0.0, "partial": 0.0, "failure": 0.0}
    dc = P("dc_table")[level]
    a, b = P("success_at_cost_margin"), P("failure_margin")
    s = p_at_least(dc, mod_points)
    sc = p_at_least(dc - a, mod_points)
    sp = p_at_least(dc - (b - 1), mod_points)
    return {"success": s, "success_with_cost": sc - s, "partial": sp - sc, "failure": 1.0 - sp}


def modifier_points(logits):
    """Economic score (logits: ln coverage + stock modifier relative to the reference firm) -> d20 points."""
    return P("base_modifier") + P("points_per_logit") * logits


def scenario_mix(level, mod_points, k):
    """How many of k scenarios should show this move succeeding (success or success_with_cost): the d20 chance
    times k, at least min_success and leaving room for min_shortfall."""
    if level == "no_roll":
        return {"success_like": k, "shortfall": 0}
    p = d20_bands(level, mod_points)
    n = round((p["success"] + p["success_with_cost"]) * k)
    n = max(P("min_success_scenarios"), min(n, k - P("min_shortfall_scenarios")))
    return {"success_like": int(n), "shortfall": int(k - n), "p_success_like": p["success"] + p["success_with_cost"]}
