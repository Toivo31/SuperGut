"""Outside events from a written pool (research report 'Nonlinear dynamics for the DM', idea 5).

Code draws every event; the LLM never invents one at run time and only narrates what fired. Each draw is
logged with its probability, the uniform drawn and the covariate contributions, so "why did this fire?" has a
numeric answer. Numbers come from sim/data/dm_params.json (sim.params.P), each with a label and a source.

Pool (tier 1): tariff regime (Markov), uncertainty regime, anti-dumping petition, supply disruption,
retaliation. Effects use the engine's own targets (tariff_pct, capacity, marginal_cost) and take hold next
round like every other effect. Temporary effects are reversed exactly by a scheduled inverse.
"""
import math

import numpy as np

from .params import P

POOL = [
    {"event_id": "tariff_regime", "cause": "US trade policy moves the tariff on EU equipment",
     "affects": "tariff_pct (all firms)", "params": ["tariff_regime_levels_pp", "tariff_regime_monthly_transitions"]},
    {"event_id": "uncertainty", "cause": "a policy-uncertainty shock: tariff changes become twice as likely",
     "affects": "odds of tariff changes", "params": ["uncertainty_on_monthly", "uncertainty_persistence_monthly",
                                                    "uncertainty_hazard_multiplier"]},
    {"event_id": "ad_petition", "cause": "a US rival files an anti-dumping petition after the firm's share grows",
     "affects": "tariff_pct (that firm, after a lag, if a duty is imposed)",
     "params": ["ad_petition_p0_monthly", "ad_petition_odds_per_sd", "ad_petition_share_growth_sd",
                "ad_duty_pp_range", "ad_duty_probability", "ad_duty_lag_months"]},
    {"event_id": "supply_disruption", "cause": "a supplier or plant glitch, likelier when the plant runs hot",
     "affects": "capacity down and marginal cost up, temporarily",
     "params": ["disruption_p0_monthly", "disruption_high_util", "disruption_high_util_odds",
                "disruption_capacity_pct_range", "disruption_mc_pct_range", "disruption_months_range"]},
    {"event_id": "retaliation", "cause": "the EU retaliates against a US tariff hike, and escalation becomes likelier",
     "affects": "odds of a further US hike", "params": ["retaliation_probability", "retaliation_lag_months",
                                                       "retaliation_escalation_multiplier",
                                                       "retaliation_escalation_months"]},
]
POOL_IDS = [e["event_id"] for e in POOL]


def _logit(p):
    return math.log(p / (1 - p))


def _sig(z):
    return 1 / (1 + math.exp(-z))


class EventPool:
    def __init__(self, sim):
        self.sim = sim
        self.rng = np.random.default_rng(sim.cfg["seed"] + 104729)   # own stream: other draws unchanged
        sim.state.setdefault("events", {"tariff_state": 0, "uncertainty_high": False, "escalation_until": 0,
                                        "pending": [], "fired": []})

    @property
    def st(self):
        return self.sim.state["events"]

    def _u(self):
        return float(self.rng.random())

    def _share_growth(self, f):
        h = self.sim.history
        if len(h) < 2:
            return 0.0
        i = self.sim.firm_ids.index(f)
        m = self.sim.market_ids[0]
        old = h[max(0, len(h) - 12)]["markets"][m]["shares"][i]
        new = self.sim.state["last_results"]["markets"][m]["shares"][i]
        return new / old - 1 if old > 0 else 0.0

    def _util(self, f):
        i = self.sim.firm_ids.index(f)
        return max(self.sim.state["last_results"]["markets"][m]["utilisation"][i] for m in self.sim.market_ids)

    def _fx(self, f, target, op, value, note):
        return {"target": target, "op": op, "value": value, "firm_id": f, "market_id": "all",
                "note": note[:200], "clipped": False, "source": "event_pool", "effect_class": "event"}

    def draw(self, t):
        """Return {"fired": [...], "effects": [...], "log": [...], "hazards": [...]} for round t."""
        st, fired, effects, log = self.st, [], [], []
        firms = self.sim.firm_ids

        # scheduled consequences of earlier events (duty imposed, disruption ends, retaliation lands)
        due = [p for p in st["pending"] if p["round"] <= t]
        st["pending"] = [p for p in st["pending"] if p["round"] > t]
        for p in due:
            effects += p["effects"]
            if p["kind"] == "retaliation":
                st["escalation_until"] = t + int(P("retaliation_escalation_months"))
            fired.append({"round": t, "event_id": p["kind"], "firm_id": p.get("firm_id"), "text": p["text"],
                          "scheduled_from": p["from_round"]})

        # uncertainty regime (Bloom 2009)
        p_unc = P("uncertainty_persistence_monthly") if st["uncertainty_high"] else P("uncertainty_on_monthly")
        u = self._u()
        was = st["uncertainty_high"]
        st["uncertainty_high"] = u < p_unc
        log.append({"round": t, "mechanism": "uncertainty", "firm_id": None, "p": p_unc, "draw": u,
                    "outcome": st["uncertainty_high"], "detail": {"was_high": was}})
        if st["uncertainty_high"] and not was:
            fired.append({"round": t, "event_id": "uncertainty", "firm_id": None,
                          "text": "Policy uncertainty spikes: tariff changes are twice as likely while it lasts."})

        # tariff regime (Markov over levels; uncertainty and escalation raise the odds of change)
        lv, T = P("tariff_regime_levels_pp"), P("tariff_regime_monthly_transitions")
        s0 = st["tariff_state"]
        row = list(T[s0])
        mult_unc = P("uncertainty_hazard_multiplier") if st["uncertainty_high"] else 1.0
        mult_esc = P("retaliation_escalation_multiplier") if t <= st["escalation_until"] else 1.0
        for j in range(len(row)):
            if j != s0:
                row[j] *= mult_unc * (mult_esc if j > s0 else 1.0)
        off = sum(row[j] for j in range(len(row)) if j != s0)
        row[s0] = max(0.0, 1.0 - off)
        u = self._u()
        s1 = int(np.searchsorted(np.cumsum(row), u, side="right"))
        s1 = min(s1, len(row) - 1)
        log.append({"round": t, "mechanism": "tariff_regime", "firm_id": None, "p": 1 - row[s0], "draw": u,
                    "outcome": s1 != s0, "detail": {"from_pp": lv[s0], "to_pp": lv[s1], "row": row,
                                                    "uncertainty_x": mult_unc, "escalation_x": mult_esc}})
        if s1 != s0:
            d = lv[s1] - lv[s0]
            st["tariff_state"] = s1
            for f in firms:
                effects.append(self._fx(f, "tariff_pct", "add", d, f"event tariff_regime: {d:+g} pp"))
            word = "raises" if d > 0 else "cuts"
            fired.append({"round": t, "event_id": "tariff_regime", "firm_id": None,
                          "text": f"The US {word} its tariff on EU equipment by {abs(d):g} points (now +{lv[s1]:g} over base)."})
            if d > 0:   # retaliation chain
                u = self._u()
                pr = P("retaliation_probability")
                log.append({"round": t, "mechanism": "retaliation", "firm_id": None, "p": pr, "draw": u,
                            "outcome": u < pr, "detail": {}})
                if u < pr:
                    lag = int(P("retaliation_lag_months"))
                    st["pending"].append({"round": t + lag, "kind": "retaliation", "from_round": t, "effects": [],
                                          "text": "The EU retaliates against the US tariff hike; a further US hike is now likelier."})

        # per-firm hazards
        for f in firms:
            g = self._share_growth(f)
            z = _logit(P("ad_petition_p0_monthly")) + math.log(P("ad_petition_odds_per_sd")) * g / P("ad_petition_share_growth_sd")
            p, u = _sig(z), self._u()
            log.append({"round": t, "mechanism": "ad_petition", "firm_id": f, "p": p, "draw": u, "outcome": u < p,
                        "detail": {"share_growth_12m": g, "covariate_logit": z - _logit(P("ad_petition_p0_monthly"))}})
            if u < p:
                duty = u2 = None
                u2 = self._u()
                if u2 < P("ad_duty_probability"):
                    lo, hi = P("ad_duty_pp_range")
                    duty = round(lo + (hi - lo) * self._u(), 1)
                    lag = int(P("ad_duty_lag_months"))
                    st["pending"].append({"round": t + lag, "kind": "ad_duty", "firm_id": f, "from_round": t,
                                          "effects": [self._fx(f, "tariff_pct", "add", duty, f"event ad_duty: +{duty} pp")],
                                          "text": f"The US imposes an anti-dumping duty of {duty} points on {f}."})
                fired.append({"round": t, "event_id": "ad_petition", "firm_id": f,
                              "text": f"A US rival files an anti-dumping petition against {f}."
                                      + (f" A duty will follow in {int(P('ad_duty_lag_months'))} months." if duty else
                                         " It is expected to fail."),
                              "detail": {"duty_pp": duty, "duty_draw": u2}})

            ut = self._util(f)
            p0 = P("disruption_p0_monthly")
            z = _logit(p0) + (math.log(P("disruption_high_util_odds")) if ut > P("disruption_high_util") else 0.0)
            p, u = _sig(z), self._u()
            log.append({"round": t, "mechanism": "supply_disruption", "firm_id": f, "p": p, "draw": u,
                        "outcome": u < p, "detail": {"utilisation": ut}})
            if u < p:
                a = self._range("disruption_capacity_pct_range") / 100
                b = self._range("disruption_mc_pct_range") / 100
                lo, hi = P("disruption_months_range")
                dur = int(lo + int(self._u() * (hi - lo + 1)))
                effects += [self._fx(f, "capacity", "mul", 1 - a, f"event supply_disruption: capacity -{a:.0%}"),
                            self._fx(f, "marginal_cost", "mul", 1 + b, f"event supply_disruption: cost +{b:.0%}")]
                st["pending"].append({"round": t + dur, "kind": "disruption_ends", "firm_id": f, "from_round": t,
                                      "effects": [self._fx(f, "capacity", "mul", 1 / (1 - a), "disruption ends"),
                                                  self._fx(f, "marginal_cost", "mul", 1 / (1 + b), "disruption ends")],
                                      "text": f"{f}'s supply disruption is resolved."})
                fired.append({"round": t, "event_id": "supply_disruption", "firm_id": f,
                              "text": f"A supply disruption hits {f}: capacity -{a:.0%} and unit cost +{b:.0%} for {dur} months.",
                              "detail": {"capacity_pct": a * 100, "mc_pct": b * 100, "months": dur}})

        st["fired"] += fired
        hazards = sorted(({"event_id": r["mechanism"], "firm_id": r["firm_id"], "p": r["p"]} for r in log
                          if r["mechanism"] in ("ad_petition", "supply_disruption")), key=lambda r: -r["p"])
        return {"fired": fired, "effects": effects, "log": log, "hazards": hazards[:3],
                "state": {k: st[k] for k in ("tariff_state", "uncertainty_high", "escalation_until")}}

    def _range(self, name):
        lo, hi = P(name)
        return lo + (hi - lo) * self._u()
