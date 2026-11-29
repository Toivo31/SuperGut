"""Dungeon master, Slice 1: spec criteria 1, 2, 3, 6, 8 and 11 (docs/dm-spec.md section 9) plus parsing.
Thresholds are the spec's; where the spec says "~", the tolerance used is stated in the test."""
import copy
import json
import math

import numpy as np
import pytest

from sim import Simulation, load_config
from sim import dm as dmm
from sim.yardstick import (LEVEL_D, TAGS, Yardstick, band_odds, delivered_eur, parse_budget, prior_marginals,
                           scenario_priors, strip_move, uplift)


def mk(tmp_path, **ov):
    base = {"llm": {"mock": True}, "output_dir": str(tmp_path), "dm": {"enabled": True}}
    for k, v in ov.items():
        base.setdefault(k, {})
        if isinstance(v, dict):
            base[k].update(v)
        else:
            base[k] = v
    return Simulation(load_config(None, base), run_id="t")


def steady(sim):
    xs = {f: {m: sim.compute_x(f, m) for m in sim.market_ids} for f in sim.firm_ids}
    mk_ = sim.solve_all(xs)
    zero = {f: {"total": 0.0} for f in sim.firm_ids}
    return mk_, zero


# ------------------------------------------------------------------ criterion 1: engine round trip
@pytest.mark.parametrize("inp,pct", [("capacity", 10), ("capacity", 1), ("appeal", 1), ("appeal", 5),
                                     ("marginal_cost", 2), ("fixed_cost", 1), ("customer_base", 5),
                                     ("market_access", 1)])
def test_c1_round_trip_list_price_gives_priced_effect(tmp_path, inp, pct):
    """List price into the engine gives the priced effect back, exactly (rel. error < 1e-9)."""
    sim = mk(tmp_path)
    f, m = "F1", "M1"
    ys = Yardstick(sim)
    eur = ys.price(f, inp, pct)
    eur_quote = eur
    F = sim.state["firms"][f]
    before = {"x": sim.compute_x(f, m), "B": F["stocks"]["customer_base"][m]}
    sim._book_funded(F, f, inp, eur, t=0)
    mk_, zero = steady(sim)
    target_round = {"capacity": 1 + sim.cfg["stocks"]["capacity_build_lag_rounds"],
                    "appeal": 1 + sim.cfg["stocks"]["knowledge_lag_rounds"]}.get(inp, sim.cfg["dm"]["lags_rounds"][inp])
    for t in range(0, target_round):
        if inp == "customer_base" and t == target_round - 1:
            pre = F["stocks"]["customer_base"][m]
        sim._update_stocks(t, mk_, zero)
    x = sim.compute_x(f, m)
    if inp == "capacity":
        got = x["capacity"] / before["x"]["capacity"] - 1
    elif inp == "appeal":
        got = x["appeal"] / before["x"]["appeal"] - 1
        assert x["marginal_cost"] < before["x"]["marginal_cost"]          # R&D also cuts mc
    elif inp in ("marginal_cost", "fixed_cost"):
        got = 1 - x[inp] / before["x"][inp]
    elif inp == "customer_base":
        # the scheduled +pct is applied on top of the base at arrival (after churn and new sales that round)
        post = F["stocks"]["customer_base"][m]
        steady_b = (1 - (1 - (1 - 0.17) ** (1 / 12))) * pre + mk_[m]["quantities"][0]
        got = post / steady_b - 1
    elif inp == "market_access":
        # isolate the bought change from the base's own drift (customer base moves by ~1e-9 with solver tolerance)
        mods = copy.deepcopy(F["modifiers"][m])
        add = mods["market_access"]["add"]
        mods["market_access"]["add"] = 0.0
        n0 = sim.compute_x(f, m, F["stocks"], mods)["market_access"]
        n0_book = before["x"]["market_access"]
        # price was quoted at n0_book; at arrival the engine re-solves 1-(1-n0)e^-v. Check both sides exactly:
        v = eur_quote / (sim.cfg["dm"]["list_price"]["market_access_k_eur_m"] * len(sim.market_ids))
        assert add == pytest.approx((1 - (1 - n0) * math.exp(-v)) - n0, rel=1e-12)
        got = (1 - (1 - n0_book) * math.exp(-v)) - n0_book
    assert got == pytest.approx(pct / 100, rel=1e-9), (inp, got)


def test_c1_list_prices_match_spec_table(tmp_path):
    """Section 7 values at the current calibration (spec gives them to 2 significant figures)."""
    ys = Yardstick(mk(tmp_path))
    assert ys.price("F1", "capacity", 1) == pytest.approx(1.97, abs=0.01)
    assert ys.price("F1", "appeal", 1) == pytest.approx(13.0, abs=0.1)
    assert 3.5 <= ys.price("F1", "marginal_cost", 1) <= 4.7
    assert 2.1 <= ys.price("F1", "fixed_cost", 1) <= 2.8
    assert ys.price("F1", "customer_base", 1) == pytest.approx(3.2)


# ------------------------------------------------------------------ odds and uplift (sections 6 and 10)
def test_ladder_and_bands_match_spec(tmp_path):
    C = load_config()["dm"]
    deliv = {lv: sum(band_odds(1.0, 0.4, lv, C)[t] for t in ("success", "success_with_cost")) for lv in LEVEL_D}
    for lv, want in {"routine": 0.80, "standard": 0.60, "hard": 0.35, "very_hard": 0.17, "near_impossible": 0.07}.items():
        assert deliv[lv] == pytest.approx(want, abs=0.01)
    table = {0.25: (0.12, 0.15, 0.23, 0.50), 0.5: (0.22, 0.21, 0.24, 0.33), 1.0: (0.35, 0.24, 0.20, 0.20),
             2.0: (0.52, 0.23, 0.14, 0.11)}
    for c, want in table.items():
        got = band_odds(c, 0.4, "standard", C)
        for t, w in zip(TAGS, want):
            assert got[t] == pytest.approx(w, abs=0.006), (c, t)
    for lv, want in {"routine": 1.34, "standard": 1.67, "hard": 2.32, "very_hard": 3.0, "near_impossible": 3.0}.items():
        assert uplift(lv, C) == pytest.approx(want, abs=0.01)


def test_money_is_conserved_at_list_price_for_reference_firm():
    """Spec principle 4: at coverage 1 the reference firm gets, on average, what its budget buys (in-domain,
    levels where the uplift cap does not bind)."""
    C = load_config()["dm"]
    from sim.yardstick import expected_overrun
    for lv in ("routine", "standard", "hard"):
        p = band_odds(1.0, C["reference_m"], lv, C)
        u = uplift(lv, C)
        value = sum(p[t] * delivered_eur(t, u * 1.0, 1.0, C) for t in TAGS)
        cost = 1 + p["success_with_cost"] * expected_overrun(C, C["uplift_overrun_class"])
        assert value / cost == pytest.approx(1.0, abs=1e-9)


# ------------------------------------------------------------------ criterion 6: symmetry and monotone odds
def test_c6_bigger_budget_never_lowers_odds(tmp_path):
    sim = mk(tmp_path)
    C = sim.cfg["dm"]
    from sim.yardstick import stock_modifier
    for lv in LEVEL_D:
        prev = -1
        for B in np.linspace(0.5, 400, 300):       # well past headroom (about EUR 92M) and the coverage cap
            L = 50.0
            m = stock_modifier(sim, "F1", ["appeal"], C, min(B, C["coverage_cap"] * L))["m"]   # as price_moves does
            c = B / L
            p = band_odds(c, m, lv, C)
            deliver = p["success"] + p["success_with_cost"]
            assert deliver >= prev - 1e-12, (lv, B)
            assert p["failure"] <= 1
            prev = deliver


def test_c6_name_swap_swaps_outcomes(tmp_path):
    """Swapping firm names (moves, state, scenario tags and lines) swaps every code output."""
    def run_once(order):
        sim = mk(tmp_path)
        # asymmetric state so a swap is visible
        sim.state["firms"]["F1"]["stocks"]["knowledge"] *= 1.2
        sim.state["firms"]["F2"]["stocks"]["cash"] *= 0.5
        if order == "swap":
            a, b = sim.state["firms"]["F1"], sim.state["firms"]["F2"]
            sim.state["firms"]["F1"], sim.state["firms"]["F2"] = b, a
        moves = {"F1": {"move": "F1 funds R&D for a new separator", "budget_raw": 20, "rationale": ""},
                 "F2": {"move": "F2 adds capacity at its plant", "budget_raw": 30, "rationale": ""},
                 "F3": {"move": "Hold course.", "budget_raw": 0, "rationale": ""}}
        if order == "swap":
            moves = {"F1": moves["F2"], "F2": moves["F1"], "F3": moves["F3"]}
        nm = sim.gm.normalise(moves)
        sc = [{"scenario_id": "s1", "tags": {"F1": "success", "F2": "success"}, "driver": "none", "lines_llm": [
                  {"firm_id": "F1", "input": "appeal", "direction": "up", "size_pct": 5, "kind": "funded", "cause_quote": ""},
                  {"firm_id": "F2", "input": "capacity", "direction": "up", "size_pct": 10, "kind": "funded", "cause_quote": ""}]},
              {"scenario_id": "s2", "tags": {"F1": "failure", "F2": "partial"}, "driver": "moves", "lines_llm": []}]
        if order == "swap":
            for s in sc:
                s["tags"] = {"F1": s["tags"]["F2"], "F2": s["tags"]["F1"]}
                for ln in s["lines_llm"]:
                    ln["firm_id"] = {"F1": "F2", "F2": "F1"}[ln["firm_id"]]
        info = sim.gm.price_moves(nm, sc)
        return info
    a, b = run_once("plain"), run_once("swap")
    for k in ("coverage", "allotment", "aim_list_value", "m"):
        assert a["F1"][k] == pytest.approx(b["F2"][k], rel=1e-12)
        assert a["F2"][k] == pytest.approx(b["F1"][k], rel=1e-12)
    for t in TAGS:
        assert a["F1"]["odds"][t] == pytest.approx(b["F2"]["odds"][t], rel=1e-12)


# ------------------------------------------------------------------ criteria 2 and 3 on mock rounds
def test_c2_c3_ledger_and_die_check_on_mock_rounds(tmp_path):
    sim = mk(tmp_path, rounds=6)
    sim.run()
    for r in sim.history:
        assert all(x["ok"] for x in r["dm"]["ledger"]), r["dm"]["ledger"]
        assert r["dm"]["log"]["die_check_passed"]
        for s in r["scenarios"]:
            if s["driver"] == "none":
                assert all(e["target"] in ("dm_funded", "dm_cash") for e in s["effects"])
            for e in s["effects"]:
                assert e["target"] not in ("expenditure", "growth_pct_yr", "outside_option_weight", "tariff_pct")
        assert r["decision_response"]["model_id"] == "code-prior"
    req = json.load(open(tmp_path / "t" / "decision_round_002_request.json"))
    assert req["schema_version"] == "0.2" and "dm" in req and all("code_prior" in s for s in req["scenarios"])


def test_c3_die_check_catches_and_template_repairs():
    roll, funded = ["F1", "F2"], ["F1", "F2"]
    bad = [{"scenario_id": "s1", "cause": "F1 wins a big order worth EUR 5M", "driver": "moves", "event_type": "none",
            "tags": {"F1": "success", "F2": "success"}, "mechanism": "", "narrative": "Prices fall.",
            "title": "Huge success"}]
    v = dmm.die_check(bad, roll, funded, set(), 3, 6)
    text = " | ".join(v)
    for must in ("need 3-6", "success/failure word", "prices", "money amount", "F1: needs a partial",
                 "F2: needs a partial", "no firm chose", "quiet", "no tail scenario"):
        assert must in text, must
    fixed, filled = dmm.template_fill(bad, roll, funded, set(), 6)
    assert dmm.die_check(fixed, roll, funded, set(), 3, 6) == []
    assert filled


def test_c3_recent_event_types_are_avoided():
    sc = [{"scenario_id": "s1", "cause": "c", "driver": "outside_event", "event_type": "logistics", "tags": {},
           "mechanism": "", "narrative": "", "title": "Port strike", "tail": "negative"},
          {"scenario_id": "s2", "cause": "q", "driver": "none", "event_type": "none", "tags": {}, "mechanism": "",
           "narrative": "", "title": "Quiet"},
          {"scenario_id": "s3", "cause": "q", "driver": "moves", "event_type": "none", "tags": {}, "mechanism": "",
           "narrative": "", "title": "Other"}]
    assert any("repeats a recent" in x for x in dmm.die_check(sc, [], [], {"logistics"}, 3, 6))
    assert dmm.die_check(sc, [], [], {"supplier"}, 3, 6) == []


# ------------------------------------------------------------------ priors
def test_priors_share_band_mass_single_mover():
    """Spec worked example: one mover, two failure scenarios split the failure mass."""
    odds = {"F2": {"success": 0.18, "success_with_cost": 0.20, "partial": 0.25, "failure": 0.37}}
    sc = [{"scenario_id": f"s{i}", "tags": {"F2": t}} for i, t in
          enumerate(["success", "success_with_cost", "partial", "failure", "failure"], 1)]
    p = scenario_priors(sc, odds)
    assert p["s1"] == pytest.approx(0.18) and p["s3"] == pytest.approx(0.25)
    assert p["s4"] == pytest.approx(0.185) and p["s5"] == pytest.approx(0.185)


def test_priors_match_marginals_when_the_set_allows_it():
    odds = {"F1": {"success": 0.4, "success_with_cost": 0.2, "partial": 0.2, "failure": 0.2},
            "F2": {"success": 0.1, "success_with_cost": 0.3, "partial": 0.3, "failure": 0.3}}
    sc, i = [], 0
    for a in TAGS:
        for b in TAGS:
            i += 1
            sc.append({"scenario_id": f"s{i}", "tags": {"F1": a, "F2": b}})
    p = scenario_priors(sc, odds)
    for f in odds:
        got = prior_marginals(sc, p, f)
        for t in TAGS:
            assert got[t] == pytest.approx(odds[f][t], abs=1e-6)


# ------------------------------------------------------------------ criterion 8: base rates
def test_c8_standard_fully_funded_delivers_about_60pct(tmp_path):
    """Monte Carlo of the code dice: standard level, coverage 1, in-domain reference firm -> ~60% (+/-10)."""
    C = load_config()["dm"]
    rng = np.random.default_rng(1)
    for lv, base in {"routine": 0.80, "standard": 0.60, "hard": 0.35, "very_hard": 0.17, "near_impossible": 0.07}.items():
        p = band_odds(1.0, C["reference_m"], lv, C)
        draws = rng.choice(4, size=20000, p=[p[t] for t in TAGS])
        deliv = np.isin(draws, [0, 1]).mean()
        assert abs(deliv - base) <= 0.10, (lv, deliv)


# ------------------------------------------------------------------ criterion 11: demo replay
def _replay(tmp_path, move, budget, aim_lines):
    sim = mk(tmp_path)
    moves = {"F1": {"move": move, "budget_raw": budget, "rationale": ""},
             "F2": {"move": "Hold course.", "budget_raw": 0, "rationale": ""},
             "F3": {"move": "Hold course.", "budget_raw": 0, "rationale": ""}}
    nm = sim.gm.normalise(moves)
    tags = ["success", "success_with_cost", "partial", "failure"] if not nm["F1"]["no_roll"] else ["success"]
    sc = []
    for i, t in enumerate(tags, 1):
        sc.append({"scenario_id": f"s{i}", "tags": {"F1": t}, "driver": "moves" if i > 1 else "none", "cause": "",
                   "lines_llm": [dict(ln, firm_id="F1", kind="funded", cause_quote="") for ln in aim_lines]
                   if t in ("success", "success_with_cost") else [], "rejected": []})
    info = sim.gm.price_moves(nm, sc)
    for s in sc:
        s["effects"], s["lines"] = sim.gm.build_effects(0, s, nm, info)
    return sim, nm, info, sc


@pytest.mark.parametrize("aim_pct", [2, 5])
def test_c11_eur20m_rnd_gives_about_1p5pct_appeal(tmp_path, aim_pct):
    """'EUR 20M R&D': no free effects; expected appeal gain after 12 months ~+1.5% (tolerance used: 1.0-1.8%).
    Aims of +2/+5% are the plausible readings (EUR 20M buys ~1.5% at list; +1% caps delivery at 1%). Larger aims
    (+10/+20%) deliberately yield less (coverage 0.15/0.04): that curve is reported in docs/dm-results.md."""
    sim, nm, info, sc = _replay(tmp_path, "Invest EUR 20M in R&D for a next-generation separator", 20,
                                [{"input": "appeal", "direction": "up", "size_pct": aim_pct}])
    mi = info["F1"]
    assert nm["F1"]["budget_eur_m"] == 20 and not nm["F1"]["no_roll"]
    exp_eur = sum(mi["odds"][t] * delivered_eur(t, mi["allotment"], 20, sim.cfg["dm"]) for t in TAGS)
    R = sim.state["firms"]["F1"]["stocks"]["knowledge"]
    gain = ((R + exp_eur) / R) ** sim.cfg["stocks"]["knowledge_elasticity_appeal"] - 1
    assert 0.010 <= gain <= 0.018, (aim_pct, gain, mi["coverage"])
    for s in sc:   # no free effects: nothing funded beyond u x budget, and budget always charged
        funded = sum(e["value"] for e in s["effects"] if e["target"] == "dm_funded")
        assert funded <= mi["u"] * 20 + 1e-9
        assert sum(e["value"] for e in s["effects"] if e["target"] == "dm_cash") <= -20 + 1e-9


def test_c11_capacity_10pct_for_50k_buys_about_0p03pct(tmp_path):
    sim, nm, info, sc = _replay(tmp_path, "Increase capacity by 10% for EUR 50k", "EUR 50k",
                                [{"input": "capacity", "direction": "up", "size_pct": 10}])
    assert nm["F1"]["budget_eur_m"] == pytest.approx(0.05) and nm["F1"]["no_roll"]
    eur = sum(e["value"] for e in sc[0]["effects"] if e["target"] == "dm_funded")
    pct = eur / Yardstick(sim).price("F1", "capacity", 1)
    assert 0.02 <= pct <= 0.04, pct                       # spec: ~0.03%


# ------------------------------------------------------------------ step 1: parsing and stripping
@pytest.mark.parametrize("raw,text,want", [(20, "", 20.0), ("EUR 50k", "", 0.05), ("50k", "", 0.05),
                                           ("€0.2bn", "", 200.0), (None, "Invest EUR 10M in R&D", 10.0),
                                           ("", "spend 15 million on marketing", 15.0), (None, "hold course", 0.0),
                                           ("12.5", "", 12.5), ("1,5", "", 1.5)])
def test_budget_parsing(raw, text, want):
    assert parse_budget(raw, text)[0] == pytest.approx(want)


def test_strip_move_removes_numbers_and_claims_of_ease():
    s = strip_move("Easily invest EUR 20M in a proven, low-risk R&D programme to raise appeal by 10%")
    assert "20" not in s and "10" not in s and "proven" not in s.lower() and "easily" not in s.lower()
    assert "R&D" in s


def test_cash_cap_and_no_roll(tmp_path):
    sim = mk(tmp_path)
    cash = sim.state["firms"]["F1"]["stocks"]["cash"]
    nm = sim.gm.normalise({"F1": {"move": "Build a plant", "budget_raw": cash * 3},
                           "F2": {"move": "Hold course.", "budget_raw": 0},
                           "F3": {"move": "Small re-quote", "budget_raw": 0.3}})
    assert nm["F1"]["cash_capped"] and nm["F1"]["budget_eur_m"] == pytest.approx(cash)
    assert nm["F2"]["no_roll"] and nm["F3"]["no_roll"] and not nm["F1"]["no_roll"]


def test_legacy_flow_unchanged_when_dm_off(tmp_path):
    cfg = load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": 2})
    sim = Simulation(cfg, run_id="legacy")
    sim.run()
    assert sim.gm is None and "dm" not in sim.history[-1]
    req = json.load(open(tmp_path / "legacy" / "decision_round_002_request.json"))
    assert req["schema_version"] == "0.1"


def test_weighted_kappa_tooling():
    import importlib.util, os
    p = os.path.join(os.path.dirname(__file__), "..", "tools", "dm_label_tools.py")
    spec = importlib.util.spec_from_file_location("dm_label_tools", p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    a = [0, 1, 2, 3, 4, 5, 2, 3]
    assert abs(m.weighted_kappa(a, a) - 1.0) < 1e-9
    assert m.weighted_kappa(a, [5 - x for x in a]) < 0
    near = [min(5, x + 1) if i % 3 == 0 else x for i, x in enumerate(a)]
    assert 0.6 < m.weighted_kappa(a, near) < 1.0


def test_mapper_fallback_is_valid_input():
    from sim.dm import make_mapper_validator
    v = make_mapper_validator([{"scenario_id": "s1"}, {"scenario_id": "s2"}], ["F1"])
    out = v({"scenarios": []})
    assert set(out) == {"s1", "s2"} and all(o["lines"] == [] for o in out.values())


def test_checkpoint_keeps_key_in_memory_not_on_disk(tmp_path):
    import pickle
    from sim import Simulation, load_config
    sim = Simulation(load_config(None, {"llm": {"mock": True}, "export": False, "output_dir": str(tmp_path)}), run_id="ck")
    sim.llm.cfg["api_key"] = "sk-test-123"
    sim.step(); sim._checkpoint()
    assert sim.llm.cfg["api_key"] == "sk-test-123" and sim.cfg["llm"]["api_key"] == "sk-test-123"
    assert b"sk-test-123" not in (tmp_path / "ck" / "checkpoint.pkl").read_bytes()
    assert len(pickle.loads((tmp_path / "ck" / "checkpoint.pkl").read_bytes()).history) == 1
