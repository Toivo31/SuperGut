"""Precedent book and bounded price multiplier (research report 'Nonlinear dynamics for the DM', ideas 1-2).

The rater LLM picks a price multiplier from a fixed menu and says whether it follows a retrieved precedent.
Code combines that with the precedents in log space, soft-clips it to a band that narrows once a move type has
precedents, and caps difficulty and price together. Every ruling is stored; 10% are re-priced blind before
they count. The 24 human-levelled anchor moves are frozen 'constitutional' precedents.
"""
import csv
import math
import os
import re

from .params import P

_WORD = re.compile(r"[a-z][a-z&\-]{2,}")
_STOP = set("the and for with its our their this that from into over more new main all per firm firms move moves "
            "month months year years will plan plans who which what about".split())
FEATURES = ("scale", "region", "novelty", "firm_stock", "timing")


def tokens(text):
    return sorted({w for w in _WORD.findall((text or "").lower()) if w not in _STOP})


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def signs_of(aim):
    return sorted({f"{ln['input']}:{ln['direction']}" for ln in aim})


class PrecedentBook:
    def __init__(self, sim, anchors_csv=None):
        self.sim = sim
        st = sim.state.setdefault("precedents", [])
        if not st:
            st.extend(self._constitution(anchors_csv))

    @property
    def records(self):
        return self.sim.state["precedents"]

    def _constitution(self, path):
        from .dm import guess_input   # late import: dm imports this module
        path = path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "reference_moves.csv")
        out = []
        if not os.path.exists(path):
            return out
        for r in csv.DictReader(open(path)):
            lvl = (r.get("team_level_tuomas") or "").strip() or r["provisional_level"].strip()
            if lvl == "no_roll":
                continue
            inp = guess_input(r["move"])
            sg = [f"{inp}:{'down' if inp in ('marginal_cost', 'fixed_cost') else 'up'}"] if inp else []
            out.append({"pid": r["id"], "round": 0, "move": r["move"], "tokens": tokens(r["move"]), "signs": sg,
                        "level": lvl, "m_llm": 1.0, "m_final": 1.0, "decision": "constitutional",
                        "reason": "human-levelled anchor move", "outcome": None, "status": "constitutional",
                        "source": r.get("source", "")})
        return out

    def retrieve(self, move, aim, t):
        """Top-k usable precedents with the same direction of change on at least one input."""
        tk, sg = tokens(move), set(signs_of(aim))
        cands = []
        for r in self.records:
            if r["status"] not in ("active", "constitutional"):
                continue
            if sg and r["signs"] and not (sg & set(r["signs"])):
                continue
            s = jaccard(tk, r["tokens"])
            if s < P("precedent_similarity_min"):
                continue
            age = 0.5 ** (max(0, t - r["round"]) / P("precedent_half_life_months")) if r["status"] == "active" else 1.0
            cands.append({**r, "similarity": s, "age_weight": age})
        cands.sort(key=lambda r: -r["similarity"] * r["age_weight"])
        return cands[:int(P("precedent_top_k"))]

    def add(self, rec):
        rec = dict(rec)
        rec["pid"] = f"P{len([r for r in self.records if r['pid'].startswith('P')]) + 1:03d}"
        self.records.append(rec)
        return rec["pid"]

    def set_outcome(self, pid, tag):
        for r in self.records:
            if r["pid"] == pid:
                r["outcome"] = tag


def m_precedent(precs):
    w = [p["similarity"] * p["age_weight"] for p in precs]
    if not precs or sum(w) == 0:
        return None
    return math.exp(sum(wi * math.log(p["m_final"]) for wi, p in zip(w, precs)) / sum(w))


def combine(m_llm, decision, precs, level_shift_logits):
    """Final multiplier from the rater's menu pick, the precedents and the band. Returns (m_final, audit)."""
    m_p = m_precedent(precs)
    n_close = len(precs)
    audit = {"m_llm": m_llm, "m_precedent": m_p, "n_precedents": n_close, "decision_in": decision}
    if m_p is not None and decision == "follow" and abs(math.log(m_llm) - math.log(m_p)) > P("follow_tolerance_log"):
        decision = "distinguish"
        audit["reclassified"] = "follow outside tolerance -> distinguish"
    if m_p is None:
        decision = "novel"
    w = P({"novel": "weights_novel", "follow": "weights_follow", "distinguish": "weights_distinguish"}[decision])
    ell = w["llm"] * math.log(m_llm) + (w["precedent"] * math.log(m_p) if m_p is not None else 0.0)
    h = P("band_precedented_log") if n_close >= P("close_precedents_for_narrow_band") else P("band_novel_log")
    lm = h * math.tanh(ell / h)
    cap = P("joint_cap_logits")
    joint_bound = False
    if abs(lm) + abs(level_shift_logits) > cap:
        lm = math.copysign(max(0.0, cap - abs(level_shift_logits)), lm)
        joint_bound = True
    audit.update(decision=decision, weights=w, log_proposal=ell, band_half_width_log=h,
                 clipped=abs(ell) > 0.9 * h, joint_cap_bound=joint_bound, m_final=math.exp(lm))
    return math.exp(lm), audit
