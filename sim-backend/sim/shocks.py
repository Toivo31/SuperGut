"""Human shocks (docs/control-protocol.md): exogenous events a person injects through the control protocol.

A shock record changes a market variable (tariff, input cost index, FX, interest rate, growth, market size),
a firm input as a labelled outside event (permanent modifier), or one-off money (wildcard, capped).
It never changes cash, customers or knowledge directly, and it draws no random numbers.
"""
import math

EXO_SHOCK_TARGETS = ["tariff_pct", "input_cost_index", "fx_usd_per_eur", "interest_rate_pct_yr",
                     "growth_pct_yr", "expenditure"]
FIRM_SHOCK_TARGETS = ["marginal_cost", "appeal", "capacity", "market_access", "fixed_cost", "wildcard"]


# Allowed range per target and op (stress test 2026-11-28, I3): a shock that would make a level impossible
# (growth at or below -100%/yr, zero or negative market size, cost index or FX) is rejected with a clear error.
SET_RANGE = {"tariff_pct": (0.0, 500.0), "interest_rate_pct_yr": (-5.0, 100.0), "growth_pct_yr": (-99.0, 100.0),
             "expenditure": (1e-9, float("inf")), "input_cost_index": (1e-9, float("inf")),
             "fx_usd_per_eur": (1e-9, float("inf")), "market_access": (0.0, 1.0)}
ADD_MAX = {"tariff_pct": 500.0, "interest_rate_pct_yr": 50.0, "growth_pct_yr": 50.0}
GROWTH_FLOOR = -99.0   # (1 + g/100)^(1/12) needs g > -100


def _check_range(tg, op, v, errs):
    if op == "mul" and v <= 0:
        errs.append(f"op mul needs a factor above 0 (got {v:g})")
    elif op == "set":
        lo, hi = SET_RANGE.get(tg, (0.0, float("inf")) if tg in FIRM_SHOCK_TARGETS else (-float("inf"), float("inf")))
        if not lo <= v <= hi:
            errs.append(f"{tg} set to {v:g} is out of range [{lo:g}, {hi:g}]")
    elif op == "add" and tg in ADD_MAX and abs(v) > ADD_MAX[tg]:
        errs.append(f"{tg} add of {v:g} is out of range (at most +/-{ADD_MAX[tg]:g} per shock)")


def validate_shock(r, fid, errs, market_ids, limits=None, revenue=None):
    """Check and normalise a shock record in place; append problems to errs. Returns the firm id to use."""
    tg = r.get("target")
    if tg not in EXO_SHOCK_TARGETS + FIRM_SHOCK_TARGETS:
        errs.append(f"target must be one of {EXO_SHOCK_TARGETS + FIRM_SHOCK_TARGETS}")
    op = r.get("op", "set")
    if op not in ("set", "add", "mul"):
        errs.append("op must be set, add or mul")
    r["op"] = op
    try:
        r["value"] = float(r.get("value"))
        if not math.isfinite(r["value"]):
            errs.append("value must be a finite number (not NaN or inf)")
    except (TypeError, ValueError):
        errs.append("value must be a number")
    m = r.get("market_id", "all")
    if m != "all" and m not in market_ids:
        errs.append(f"unknown market_id {m!r}; markets are {market_ids} or 'all'")
    r["market_id"] = m
    if tg in FIRM_SHOCK_TARGETS and fid in (None,):
        errs.append(f"a {tg} shock needs a firm_id (or '*')")
    if tg == "tariff_pct" and fid is None:
        fid = "*"
    if tg in EXO_SHOCK_TARGETS and tg != "tariff_pct":
        fid = None   # a market-wide variable: one record, not one per firm
    d = r.get("duration_rounds")
    if d is not None:
        try:
            d = int(d)
            if d < 1:
                errs.append("duration_rounds must be >= 1 or null")
        except (TypeError, ValueError):
            errs.append("duration_rounds must be an integer or null")
        if tg in FIRM_SHOCK_TARGETS:
            errs.append("firm-input shocks are permanent, like outside events; duration_rounds is only for exogenous targets")
    r["duration_rounds"] = d
    if tg == "wildcard" and not errs:
        note = str(r.get("note") or r.get("headline") or "")
        lim = limits or {}
        if len(note.split()) < lim.get("wildcard_note_min_words", 3):
            errs.append("a wildcard shock needs a note or headline naming its cause (3+ words)")
        cap = lim.get("wildcard_abs_max_months_revenue", 12.0) * (revenue or 0)
        if revenue and abs(r["value"]) > cap + 1e-9:
            errs.append(f"wildcard above the cap of EUR {cap:.1f}M ({lim.get('wildcard_abs_max_months_revenue', 12.0):g} months of revenue)")
        if op != "add":
            errs.append("a wildcard shock is one-off money: use op 'add'")
    if not errs:
        _check_range(tg, op, r["value"], errs)
    return fid


def apply_shock(sim, t, at, r):
    """A human shock. Exogenous targets change the market state; firm inputs become permanent modifiers
    (like a scenario's outside event, without the DM's cap); a wildcard is one-off money. Returns
    (before, after). No random numbers are drawn."""
    tg, op, v, f = r["target"], r["op"], float(r["value"]), r.get("firm_id")
    mkts = sim.market_ids if r.get("market_id", "all") == "all" else [r["market_id"]]
    new = (lambda cur: v) if op == "set" else (lambda cur: cur + v) if op == "add" else (lambda cur: cur * v)
    before, after = {}, {}
    note = f"human shock: {r.get('headline') or r.get('note') or r.get('id')}"[:200]
    if tg in EXO_SHOCK_TARGETS:
        for m in mkts:
            e = sim.state["exogenous"][m]
            if tg == "tariff_pct":
                cur = e["tariff_pct"][f]
                e["tariff_pct"][f] = max(new(cur), 0.0)
                b_, a_ = cur, e["tariff_pct"][f]
            else:
                cur = e[tg]
                e[tg] = new(cur)
                if tg == "growth_pct_yr":   # repeated adds must not push growth to -100%/yr or below
                    e[tg] = max(e[tg], GROWTH_FLOOR)
                b_, a_ = cur, e[tg]
            before[m], after[m] = b_, a_
            sim.state["exogenous_log"].append({"round": t, "market": m, "variable": tg, "firm_id": f,
                                                "op": op, "value": v, "note": note})
            if r.get("duration_rounds"):
                sim.ctl.temps.append({"until_round": t + r["duration_rounds"] + (0 if at == "round_start" else 1),
                                       "market": m, "target": tg, "firm_id": f, "delta": a_ - b_,
                                       "id": r.get("id")})
    elif tg == "wildcard":
        due = t if at == "round_start" else t + 1
        sim.state["firms"][f]["pending_wildcard"].append({"round": due, "amount": v, "label": note})
        before, after = {"due_round": due}, {"amount": v}
    else:
        for m in mkts:
            cur = sim.compute_x(f, m)[tg]
            if op == "set":
                sim.state["firms"][f]["modifiers"][m][tg]["add"] += v - cur
            else:
                sim.apply_effects(t, [{"target": tg, "op": op, "value": v, "firm_id": f, "market_id": m,
                                        "note": note}])
            before[m], after[m] = cur, sim.compute_x(f, m)[tg]
    if r.get("headline"):
        sim.ctl.news.append({"round": t if at in ("round_start", "moves", "review") else t + 1,
                              "headline": str(r["headline"])[:200]})
    return before, after

def undo_temps(sim, t):
    for x in [x for x in sim.ctl.temps if x["until_round"] <= t]:
        e = sim.state["exogenous"][x["market"]]
        if x["target"] == "tariff_pct":
            e["tariff_pct"][x["firm_id"]] = max(e["tariff_pct"][x["firm_id"]] - x["delta"], 0.0)
        else:
            e[x["target"]] -= x["delta"]
        sim.state["exogenous_log"].append({"round": t, "market": x["market"], "variable": x["target"],
                                            "firm_id": x["firm_id"], "op": "add", "value": -x["delta"],
                                            "note": f"temporary human shock {x.get('id')} ended"})
        sim.ctl.temps.remove(x)
        sim.ctl.log.append({"id": f"{x.get('id')}:end", "kind": "shock_end", "target": x["target"],
                             "firm_id": x["firm_id"], "market_id": x["market"], "status": "applied",
                             "applied_round": t, "applied_at": "round_start", "source": "human",
                             "origin": "auto", "after": {x["market"]: -x["delta"]}})
