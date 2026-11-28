"""Economic sanity checks (no LLM): single shocks to one firm or the market, measured against the base
equilibrium. Used by tests/test_economics.py and printable with `python sanity_checks.py`."""
import copy


def base_state(sim):
    xs = {f: {m: sim.compute_x(f, m) for m in sim.market_ids} for f in sim.firm_ids}
    return xs, sim.solve_all(xs)


def shock_table(sim, market="M1"):
    """Return {shock_name: {price_change, share, volume_change}} for firm F1 (index 0) and a rival (index 1)."""
    xs, base = base_state(sim)
    b = base[market]
    e = sim.state["exogenous"][market]
    out = {}

    def rec(name, mk):
        m = mk[market]
        out[name] = {
            "F1_price_change": m["prices"][0] / b["prices"][0] - 1,
            "rival_price_change": m["prices"][1] / b["prices"][1] - 1,
            "F1_share": m["shares"][0], "rival_share": m["shares"][1],
            "F1_volume_change": m["quantities"][0] / b["quantities"][0] - 1,
        }

    rec("base", base)
    saved = copy.deepcopy(e)
    e["tariff_pct"]["F1"] = 10.0
    rec("tariff +10% on F1", sim.solve_all(xs))
    e["tariff_pct"] = {f: 10.0 for f in sim.firm_ids}
    rec("tariff +10% on all firms", sim.solve_all(xs))
    sim.state["exogenous"][market] = e = copy.deepcopy(saved)
    for name, key, mult in [("F1 marginal cost -5%", "marginal_cost", 0.95), ("F1 appeal +10%", "appeal", 1.10),
                            ("F1 capacity -20%", "capacity", 0.80), ("F1 market access -20%", "market_access", 0.80)]:
        x2 = copy.deepcopy(xs)
        x2["F1"][market][key] *= mult
        rec(name, sim.solve_all(x2))
    e["expenditure"] *= 1.2
    rec("market demand +20%", sim.solve_all(xs))
    sim.state["exogenous"][market] = saved
    return out


def pass_through(table):
    """Tariff pass-through to F1's price: % price change per % tariff (0.10)."""
    return {"own_firm_only": table["tariff +10% on F1"]["F1_price_change"] / 0.10,
            "all_firms": table["tariff +10% on all firms"]["F1_price_change"] / 0.10}


def run_scripted(sim, months, shocks=None):
    """Run the simulation code-only (no LLM) for `months`, applying scripted effects:
    shocks = {t: [effect, ...]} applied at the end of month t, so they take hold from month t+1.
    Effects use the evaluator's format: {firm_id, market_id, target, op, value, note}.
    Returns a per-month trace for every firm (price, share, volume, x, stocks, profit)."""
    shocks = shocks or {}
    trace = []
    p_start = None
    for t in range(1, months + 1):
        xs = {f: {m: sim.compute_x(f, m) for m in sim.market_ids} for f in sim.firm_ids}
        wild = {f: sim.wildcard_now(f, t) for f in sim.firm_ids}
        mk = sim.solve_all(xs, p_start)
        p_start = {m: mk[m]["prices"] for m in sim.market_ids}
        profit = {}
        for i, f in enumerate(sim.firm_ids):
            tot = sum(mk[m]["gross_profit"][i] - xs[f][m]["fixed_cost"] for m in sim.market_ids) + wild[f]["total"]
            profit[f] = {"total": tot}
        sim._update_stocks(t, mk, profit)
        row = {"month": t, "expenditure": sim.state["exogenous"]["M1"]["expenditure"], "firms": {}}
        for i, f in enumerate(sim.firm_ids):
            s = sim.state["firms"][f]["stocks"]
            row["firms"][f] = {"price": mk["M1"]["prices"][i], "share": mk["M1"]["shares"][i],
                               "volume": mk["M1"]["quantities"][i], "profit": profit[f]["total"],
                               "service_income": wild[f]["service_income"],
                               "mc": xs[f]["M1"]["marginal_cost"], "appeal": xs[f]["M1"]["appeal"],
                               "access": xs[f]["M1"]["market_access"], "capacity": xs[f]["M1"]["capacity"],
                               "knowledge": s["knowledge"], "customer_base": s["customer_base"]["M1"],
                               "cash_end": s["cash"]}
        trace.append(row)
        if t in shocks:
            sim.apply_effects(t, shocks[t])
        sim._grow_exogenous()
    return trace


def compare(base, shocked, firm="F1", key="price"):
    """Relative change shocked/base - 1 per month for one firm and one field."""
    return [s["firms"][firm][key] / b["firms"][firm][key] - 1 for b, s in zip(base, shocked)]
