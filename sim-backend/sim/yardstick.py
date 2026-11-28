"""DM rulebook (docs/dm-spec.md, sections 6, 7, 10): list prices, the difficulty ladder, code odds,
uplift factors, allotments, overruns and priors. Code only: no LLM sets an odd, a euro amount or a price.

Every number here is either derived from the engine's own stock laws (so the rulebook and the engine
cannot disagree) or a set parameter from config["dm"], labelled as such in docs/dm-results.md.
"""
import math
import re

import numpy as np

LEVELS = ["no_roll", "routine", "standard", "hard", "very_hard", "near_impossible"]
LEVEL_D = {"routine": -1.0, "standard": 0.0, "hard": 1.0, "very_hard": 2.0, "near_impossible": 3.0}  # x ladder step
TAGS = ["success", "success_with_cost", "partial", "failure"]
SUCCESS_TAGS = ("success", "success_with_cost")
SHORTFALL_TAGS = ("partial", "failure")
INPUTS = ["capacity", "appeal", "marginal_cost", "fixed_cost", "market_access", "customer_base"]
SIZE_SCALE = [1, 2, 5, 10, 20]                       # spec step 5: funded sizes in % of the input


# ------------------------------------------------------------------ budget parsing
_AMT = re.compile(r"(?:eur|€|usd|\$)?\s*(\d+(?:[.,]\d+)?)\s*(bn|billion|b\b|m\b|mn|million|meur|k\b|thousand)?",
                  re.I)


def parse_budget(v, move_text=""):
    """Budget in EUR million. Numbers are read as EUR M unless a unit says otherwise ('50k' -> 0.05).
    Falls back to the first money amount in the move text. Returns (value, source)."""
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
        return max(float(v), 0.0), "field"
    for src, text in (("field", v), ("move_text", move_text)):
        if not isinstance(text, str) or not text.strip():
            continue
        for m in _AMT.finditer(text):
            num, unit = m.group(1), (m.group(2) or "").lower()
            pre = text[max(0, m.start() - 6):m.start() + 1].lower()
            money_hint = unit or any(s in pre for s in ("eur", "€", "$", "usd")) or src == "field"
            if not money_hint:
                continue
            x = float(num.replace(",", "."))
            if unit in ("k", "thousand"):
                x /= 1000.0
            elif unit in ("bn", "billion", "b"):
                x *= 1000.0
            return max(x, 0.0), src
    return 0.0, "none"


_HOLD = re.compile(r"\b(hold|maintain|keep|continue|stay the course|no (new )?(move|change|action)|wait)\b", re.I)


def is_no_roll(move_text, budget, cfg_dm):
    """Spec step 1: holding course, or a budget under the no-roll threshold, needs no roll."""
    if budget < cfg_dm["no_roll_threshold_eur_m"]:
        return True
    return bool(_HOLD.match(move_text.strip())) and budget <= 0


_STRIP = re.compile(r"(?<![A-Za-z])(?:eur|€|usd|\$)?\s*\d+(?:[.,]\d+)?\s*(?:bn|billion|m\b|mn|million|k\b|%|percent)?", re.I)
_EASE = re.compile(r"\b(easily|easy|simple|simply|guaranteed|proven|low[- ]risk|risk[- ]free|certainly|"
                   r"obviously|clearly|surely|quick win|no[- ]brainer|bold|aggressive|massive|huge|ambitious)\b", re.I)


def strip_move(text):
    """Spec step 1: remove numbers, money amounts and claims of ease before the narrator or rater sees it."""
    t = _STRIP.sub(" ", text)
    t = _EASE.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip(" ,.;")


# ------------------------------------------------------------------ list prices (section 7)
class Yardstick:
    """List prices per input, derived from the engine's stock laws at the firm's current state."""

    def __init__(self, sim):
        self.sim, self.cal, self.st, self.dm = sim, sim.cal, sim.cfg["stocks"], sim.cfg["dm"]

    def price(self, f, inp, pct, m=None):
        """List cost (EUR M) of changing input `inp` of firm f by `pct` percent (positive = improvement)."""
        F = self.sim.state["firms"][f]["stocks"]
        m = m or self.sim.market_ids[0]
        a = pct / 100.0
        nm = len(self.sim.market_ids)
        if inp == "capacity":
            return a * F["capacity"][m] * self.cal["capex_per_unit"] * nm
        if inp == "appeal":       # via R&D: appeal = (R/R0)^e, so +a needs R*(1+a)^(1/e) (also cuts mc)
            e = self.st["knowledge_elasticity_appeal"]
            return F["knowledge"] * ((1 + a) ** (1 / e) - 1)
        if inp == "marginal_cost":
            return pct * self.dm["list_price"]["marginal_cost_eur_m_per_pct"]
        if inp == "fixed_cost":
            return pct * self.dm["list_price"]["fixed_cost_eur_m_per_pct"]
        if inp == "customer_base":
            return pct * self.dm["list_price"]["customer_base_eur_m_per_pct"]
        if inp == "market_access":   # Arkolakis-form cost: k ln((1-n0)/(1-n1)); +pct = percentage points
            n0 = min(self.sim.compute_x(f, m)["market_access"], 0.998)   # access can exceed 1 after effects; price the last step
            n1 = min(n0 + a, 0.999)
            return self.dm["list_price"]["market_access_k_eur_m"] * math.log((1 - n0) / (1 - n1)) * nm
        raise ValueError(f"no list price for {inp!r}")

    def pct_for(self, f, inp, eur):
        """Inverse of price: the % change (access: points) that eur buys at list price. For reports and the UI."""
        if eur <= 0:
            return 0.0
        lo, hi = 0.0, 100.0
        if self.price(f, inp, hi) <= eur:
            return hi
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if self.price(f, inp, mid) < eur else (lo, mid)
        return round((lo + hi) / 2, 3)

    def lag(self, inp):
        return int(self.dm["lags_rounds"][inp])


# ------------------------------------------------------------------ odds (section 6, research "score and bands")
def _F(x, mu):
    return 1.0 / (1.0 + math.exp(-(x - mu)))


def band_odds(coverage, m, level, cfg_dm):
    """P(success, success_with_cost, partial, failure) for score z = ln(min(c,cap)) + m - d + eps, eps ~ Logistic."""
    if level == "no_roll":
        return {"success": 1.0, "success_with_cost": 0.0, "partial": 0.0, "failure": 0.0}
    c = min(max(coverage, 1e-6), cfg_dm["coverage_cap"])
    if cfg_dm.get("odds_model") == "d20":   # D&D check: d20 + modifier vs DC (sim/rulebook.py)
        from .rulebook import d20_bands, modifier_points
        return d20_bands(level, modifier_points(math.log(c) + m - cfg_dm["reference_m"]))
    mu = math.log(c) + m - LEVEL_D[level] * cfg_dm["ladder_step_logit"]
    lo, mid, hi = cfg_dm["band_cuts"]
    pf = _F(lo, mu)
    pp = _F(mid, mu) - pf
    pc = _F(hi, mu) - _F(mid, mu)
    ps = 1.0 - _F(hi, mu)
    return {"success": ps, "success_with_cost": pc, "partial": pp, "failure": pf}


def expected_overrun(cfg_dm, klass):
    """E[max(0, M - 1)] for the overrun multiplier of a reference class (per euro of budget)."""
    o = cfg_dm["overrun"][klass]
    if o["dist"] == "pareto":            # x_min 1, alpha a: mean a/(a-1)
        return o["alpha"] / (o["alpha"] - 1) - 1.0
    s = o["sigma"]                       # lognormal with median 1: E[max(0, M-1)]
    from scipy.stats import norm
    return math.exp(s * s / 2) * norm.cdf(s) - norm.cdf(0.0)


def uplift(level, cfg_dm):
    """u_d = (1 + o_bar - f_ff P_fail) / (P_succ + P_cost + phi P_partial), at c = 1, reference m, capped.
    Makes the list price the average realised cost: a firm spending B gets B/p of effect on average."""
    if level == "no_roll":
        return 1.0
    p = band_odds(1.0, cfg_dm["reference_m"], level, cfg_dm)
    o_bar = p["success_with_cost"] * expected_overrun(cfg_dm, cfg_dm["uplift_overrun_class"])
    num = 1.0 + o_bar - cfg_dm["fail_forward_share"] * p["failure"]
    den = p["success"] + p["success_with_cost"] + cfg_dm["partial_share"] * p["partial"]
    return min(num / den, cfg_dm["uplift_cap"]) if den > 0 else cfg_dm["uplift_cap"]


def draw_overrun(rng, cfg_dm, klass):
    o = cfg_dm["overrun"][klass]
    if o["dist"] == "pareto":
        return float(1.0 + rng.pareto(o["alpha"]))   # numpy pareto is Lomax; +1 gives x_min = 1
    return float(math.exp(rng.normal(0.0, o["sigma"])))


def delivered_eur(tag, allotment, budget, cfg_dm):
    """List value delivered by an outcome: the full allotment V in either success, phi*V in a partial, and the
    fail-forward share of the BUDGET in a failure (spec worked example: EUR 2M of a EUR 20M budget), capped at V.
    This is the reading under which the uplift formula conserves money exactly at coverage 1."""
    if tag in ("success", "success_with_cost"):
        return allotment
    if tag == "partial":
        return cfg_dm["partial_share"] * allotment
    return min(cfg_dm["fail_forward_share"] * budget, allotment)


def scenario_priors(scenarios, move_odds, iters=200):
    """Code prior per scenario. Each roll move's band odds are matched as marginals over the scenario set
    by iterative proportional fitting from equal weights (the maximum-entropy set of priors with those
    marginals). With one mover this shares a band's mass equally among the scenarios carrying that tag,
    as in the spec's worked example. A band with no scenario passes its mass to its neighbour
    (success <-> success_with_cost, partial <-> failure)."""
    ids = [s["scenario_id"] for s in scenarios]
    targets = {}
    for f, odds in move_odds.items():
        tags = {s["scenario_id"]: s["tags"].get(f) for s in scenarios}
        present = {t: sum(1 for v in tags.values() if v == t) for t in TAGS}
        mass = dict(odds)
        for a, b in (("success", "success_with_cost"), ("success_with_cost", "success"),
                     ("partial", "failure"), ("failure", "partial")):
            if present[a] == 0 and mass[a] > 0:
                if present[b] > 0:
                    mass[b] += mass[a]
                mass[a] = 0.0
        tot = sum(mass[t] for t in TAGS if present[t] > 0) or 1.0
        targets[f] = (tags, {t: mass[t] / tot for t in TAGS if present[t] > 0})
    w = {sid: 1.0 / len(ids) for sid in ids}
    for _ in range(iters):
        for f, (tags, tgt) in targets.items():
            cur = {t: sum(w[sid] for sid in ids if tags[sid] == t) for t in tgt}
            for sid in ids:
                t = tags[sid]
                w[sid] = w[sid] * tgt[t] / cur[t] if t in tgt and cur[t] > 0 else 0.0
    z = sum(w.values())
    if z <= 0:
        return {sid: 1.0 / len(ids) for sid in ids}
    return {sid: v / z for sid, v in w.items()}


def prior_marginals(scenarios, priors, f):
    """Implied P(tag) for firm f under the priors (used by the criterion 9 report)."""
    out = {t: 0.0 for t in TAGS}
    for s in scenarios:
        t = s["tags"].get(f)
        if t in out:
            out[t] += priors[s["scenario_id"]]
    return out


def stock_modifier(sim, f, aim_inputs, cfg_dm, budget):
    """m = PB + clip(theta_K ln(R/Rbar) + theta_B ln(B/Bbar), -1, 1) - theta_P max(0, g - g*) - theta_F ln(max(1, Budget/H)).
    Slice 1 has no rater, so which stocks matter is read from the aim: R&D-type aims use knowledge,
    customer and access aims use the customer base; every move counts as in-domain."""
    firms = sim.state["firms"]
    others = [g for g in sim.firm_ids if g != f] or [f]
    R = firms[f]["stocks"]["knowledge"]
    Rbar = np.mean([firms[g]["stocks"]["knowledge"] for g in others])
    m0 = sim.market_ids[0]
    B = firms[f]["stocks"]["customer_base"][m0]
    Bbar = np.mean([firms[g]["stocks"]["customer_base"][m0] for g in others])
    th = cfg_dm["modifier_weights"]
    s = 0.0
    if set(aim_inputs) & {"appeal", "marginal_cost"}:
        s += th["knowledge"] * math.log(R / Rbar)
    if set(aim_inputs) & {"customer_base", "market_access"}:
        s += th["customer_base"] * math.log(B / Bbar)
    s = max(min(s, cfg_dm["modifier_clip"]), -cfg_dm["modifier_clip"])
    g = sim.recent_growth(f)
    growth_pen = th["growth"] * max(0.0, g - cfg_dm["growth_threshold_yr"])
    H = headroom(sim, f, cfg_dm)
    # decided: log form, theta_F <= 1, so a bigger budget never lowers the odds (spec criterion 6); the research's
    # linear form max(0, B/H - 1) would make odds fall with budget beyond headroom
    fin_pen = th["financing"] * math.log(max(1.0, budget / max(H, 1.0)))
    pb = cfg_dm["proficiency_bonus"] if cfg_dm.get("default_in_domain", True) else 0.0
    return {"m": pb + s - growth_pen - fin_pen, "proficiency": pb, "stocks": s, "growth_penalty": growth_pen,
            "financing_penalty": fin_pen, "growth_yr": g, "headroom": H}


def headroom(sim, f, cfg_dm):
    """Cash minus a buffer of `cash_buffer_months` of operating cost (spec section 10)."""
    cash = sim.state["firms"][f]["stocks"]["cash"]
    b = sim.cfg["base_firm"]
    opex = b["total_revenue_per_month"] * (1 - b["operating_margin_target"])
    return cash - cfg_dm["cash_buffer_months"] * opex
