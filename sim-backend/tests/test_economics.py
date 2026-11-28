"""Level 1 (code correctness) and level 2 (economic sanity) checks. No LLM calls."""
import json
import math

import numpy as np
import pytest

from sim import Simulation, load_config
from sim.checks import base_state, pass_through, shock_table
from sim.market import shares_quantities, var_cost


def make(tmp_path, **ov):
    cfg = {"llm": {"mock": True}, "output_dir": str(tmp_path)}
    cfg.update(ov)
    return Simulation(load_config(None, cfg), run_id="e")


@pytest.fixture(scope="module")
def table(tmp_path_factory):
    sim = make(tmp_path_factory.mktemp("e"))
    sim.step()
    return shock_table(sim)


# ---------- level 1: correctness ----------
def test_no_profitable_unilateral_deviation(tmp_path):
    """Nash: at the solved prices, no firm gains by moving its own price up or down."""
    sim = make(tmp_path)
    sim.step()
    xs, mk = base_state(sim)
    inp = sim.market_inputs("M1", xs)
    sigma, kap, rho = sim.cal["sigma"], sim.cfg["capacity_curve"]["kappa"], sim.cfg["capacity_curve"]["rho"]
    p = np.array(mk["M1"]["prices"])

    def profit(i, pp):
        _, q = shares_quantities(pp, np.array(inp["w"]), inp["E"], inp["A0"], sigma)
        return pp[i] * q[i] - var_cost(q[i], inp["c"][i], inp["K"][i], kap, rho)

    for i in range(len(p)):
        best = profit(i, p)
        for d in (-0.05, -0.01, -0.001, 0.001, 0.01, 0.05):
            pp = p.copy()
            pp[i] *= 1 + d
            assert profit(i, pp) <= best + 1e-9


def test_steady_state_without_moves(tmp_path):
    """With no moves and no market growth, stocks and profits stay flat for 5 years.
    Runs the price layer + stock updates directly (no LLM round, so no scenario effects)."""
    sim = make(tmp_path, markets=[{**load_config()["markets"][0], "growth_pct_yr": 0.0}])
    firms0 = json.loads(json.dumps(sim.state["firms"]["F1"]["stocks"]))
    profits = []
    for t in range(60):
        sim._grow_exogenous()
        xs = {f: {m: sim.compute_x(f, m) for m in sim.market_ids} for f in sim.firm_ids}
        mk = sim.solve_all(xs)
        prof = {f: {"total": sum(mk[m]["gross_profit"][i] - xs[f][m]["fixed_cost"] for m in sim.market_ids)}
                for i, f in enumerate(sim.firm_ids)}
        profits.append(prof["F1"]["total"])
        sim._update_stocks(t, mk, prof)
    s = sim.state["firms"]["F1"]["stocks"]
    assert math.isclose(s["capacity"]["M1"], firms0["capacity"]["M1"], rel_tol=1e-6)
    assert math.isclose(s["knowledge"], firms0["knowledge"], rel_tol=1e-6)
    assert math.isclose(s["customer_base"]["M1"], firms0["customer_base"]["M1"], rel_tol=1e-3)
    assert max(profits) - min(profits) < 1e-3 * abs(profits[0])


def test_cash_equals_start_plus_profits(tmp_path):
    sim = make(tmp_path)
    cash0 = sim.state["firms"]["F1"]["stocks"]["cash"]
    s = sim.run(3)
    profits = sum(r["profit"] for r in s["timeseries"] if r["firm_id"] == "F1")
    assert math.isclose(sim.state["firms"]["F1"]["stocks"]["cash"], cash0 + profits, rel_tol=1e-9)


def test_same_seed_same_run(tmp_path):
    a = make(tmp_path / "a").run(2)["timeseries"]
    b = make(tmp_path / "b").run(2)["timeseries"]
    assert a == b


# ---------- level 2: economic sanity ----------
def test_tariff_pass_through_matches_vireon(table):
    """Vireon passed ~12% surcharge onto ~13 pp extra duty (2025 pumps): pass-through ~0.9."""
    pt = pass_through(table)
    assert 0.8 <= pt["own_firm_only"] <= 1.05
    assert 0.8 <= pt["all_firms"] <= 1.05


def test_tariff_on_one_firm_shifts_share_to_rivals(table):
    t = table["tariff +10% on F1"]
    assert t["F1_share"] < table["base"]["F1_share"] < t["rival_share"]


def test_cost_cut_lowers_price_raises_share(table):
    t = table["F1 marginal cost -5%"]
    assert t["F1_price_change"] < 0 and t["F1_share"] > table["base"]["F1_share"]


def test_appeal_and_access(table):
    assert table["F1 appeal +10%"]["F1_share"] > table["base"]["F1_share"]
    assert table["F1 appeal +10%"]["F1_price_change"] > 0          # better product carries a higher price
    assert table["F1 market access -20%"]["F1_share"] < table["base"]["F1_share"]


def test_capacity_cut_raises_price_lowers_volume(table):
    t = table["F1 capacity -20%"]
    assert t["F1_price_change"] > 0 and t["F1_volume_change"] < 0


def test_demand_growth_raises_volume(table):
    assert table["market demand +20%"]["F1_volume_change"] > 0.10
