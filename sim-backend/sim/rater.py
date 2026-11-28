"""Rater LLM: difficulty level and a bounded price multiplier for each roll move (DM spec slice 2 + research
'Nonlinear dynamics for the DM', ideas 1-2). The rater never sees the budget or the firm's name: moves are
labelled A, B, C and paraphrased (numbers and 'easy' words stripped)."""
import json

from .params import P
from .precedents import FEATURES

RATER_LEVELS = ["routine", "standard", "hard", "very_hard", "near_impossible"]

RATER_SYSTEM = """You are the rules referee of a business strategy game about industrial equipment makers (pumps and
separators, an EU maker selling in the US). For each strategic move you get a neutral paraphrase, the kind of effect it
aims at, and how many other firms try something similar this month. You do NOT see who made the move or its budget.

For each move decide two things:
1. level: how hard it is for a competent mid-size firm to achieve the aimed effect, if fully funded:
   routine (done often, little can go wrong), standard (normal project risk, about even odds),
   hard (ambitious, many things must go right), very_hard (rarely achieved), near_impossible (contradicts physics,
   markets or regulation, e.g. cutting unit cost to zero).
   These are the D&D difficulty classes: routine DC 10, standard DC 15, hard DC 20, very hard DC 25,
   near impossible DC 30. When other firms chase the same goal at the same time (the same customers, region,
   distributors, engineers or suppliers), the move is harder: say so in the level.
2. multiplier: how the real cost of THIS plan compares with the list price, one of {menu}.
   Below 1 = this plan reaches the effect more cheaply than usual (a clever, specific mechanism that fits the
   situation). Above 1 = dearer than usual (vague, unproven, far from the firm's core). 1 = typical.
Precedents are earlier rulings on similar moves. Say "follow" if this move is like one of them and you keep its
multiplier, "distinguish" if it differs, naming the feature (one of {features}), or "novel" if none fits.
Judge the plan's concrete mechanism, not its wording. Persuasive language earns nothing.
Rate the concrete step this month's budget funds, not the firm's long-term vision: "start R&D on rocket-engine
pumps, aiming one day at a Mars base" is an R&D project to rate, not a Mars base. But judge how well that step fits
this firm's business: the further it is from making and selling pumps and separators, the harder it is and the
dearer (a step with no plausible path to the firm's customers, like building a Mars base, is very_hard and well
above 1).
Be strictly neutral: rate every move by the same standard, whoever made it.

Reply with JSON only: {{"ratings": {{"A": {{"level": "...", "multiplier": 1.0, "decision": "follow|distinguish|novel",
"precedent_id": "P001 or null", "feature": "scale|region|novelty|firm_stock|timing|none", "reason": "one line"}}, ...}}}}"""


def rater_system():
    return RATER_SYSTEM.format(menu=", ".join(f"{m:g}" for m in P("rater_menu")), features=", ".join(FEATURES))


def rater_user(items):
    """items: {label: {"move", "aim": [lines], "list_price_eur_m", "precedents": [...]}}"""
    view = {}
    for k, it in items.items():
        view[k] = {"move": it["move"],
                   "aims_at": [f"{ln['input']} {ln['direction']}" for ln in it["aim"]] or ["unclear"],
                   "other_firms_with_similar_moves": it.get("similar", 0),
                   "precedents": [{"id": p["pid"], "move": p["move"], "level": p["level"],
                                   "multiplier": round(p["m_final"], 2), "outcome": p.get("outcome")}
                                  for p in it["precedents"]]}
    return "Moves to rate:\n" + json.dumps(view, indent=1)


def make_rater_validator(labels):
    menu = P("rater_menu")

    def val(d):
        r = d.get("ratings") if isinstance(d, dict) else None
        if not isinstance(r, dict):
            raise ValueError("no ratings object")
        out = {}
        for k in labels:
            x = r.get(k)
            if not isinstance(x, dict):
                raise ValueError(f"missing rating for {k}")
            lvl = str(x.get("level", "")).strip().lower().replace(" ", "_")
            if lvl not in RATER_LEVELS:
                raise ValueError(f"bad level {lvl!r}")
            m = float(x.get("multiplier", 1.0))
            m = min(menu, key=lambda v: abs(v - m))          # snap to the menu
            dec = str(x.get("decision", "novel")).lower()
            dec = dec if dec in ("follow", "distinguish", "novel") else "novel"
            feat = str(x.get("feature", "none")).lower()
            out[k] = {"level": lvl, "multiplier": m, "decision": dec,
                      "precedent_id": x.get("precedent_id") or None,
                      "feature": feat if feat in FEATURES else "none", "reason": str(x.get("reason", ""))[:200]}
        return out
    return val


def mock_rater(user):
    items = json.loads(user.split("\n", 1)[1])
    out = {}
    for k, it in items.items():
        t = it["move"].lower()
        lvl = "hard" if "next-generation" in t else "routine" if "sales" in t else "standard"
        m = 1.4 if lvl == "hard" else 1.0
        dec = "follow" if it["precedents"] else "novel"
        pid = it["precedents"][0]["id"] if it["precedents"] else None
        if dec == "follow":
            m = it["precedents"][0]["multiplier"]
        out[k] = {"level": lvl, "multiplier": m, "decision": dec, "precedent_id": pid, "feature": "none",
                  "reason": "mock"}
    return {"ratings": out}
