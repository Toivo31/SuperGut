import json
import math

import jsonschema
import pytest

from sim import Simulation, load_config
from sim.decision import validate_response
from sim.effects import validate_effect
from sim.market import solve_market


def mk(tmp_path, **ov):
    base = {"llm": {"mock": True}, "output_dir": str(tmp_path)}
    base.update(ov)
    return Simulation(load_config(None, base), run_id="t")


def test_nash_matches_ces_markup_without_capacity():
    # kappa=0: symmetric Nash price must equal c * eps/(eps-1), eps = sigma - (sigma-1) s
    sigma, n = 3.0, 3
    r = solve_market({"c": [1, 1, 1], "w": [1, 1, 1], "K": [1e9] * 3, "E": 100.0, "A0": 10.0}, sigma, 0.0, 10.0)
    s = r["shares"][0]
    eps = sigma - (sigma - 1) * s
    assert r["solver"]["converged"]
    assert math.isclose(r["prices"][0], eps / (eps - 1), rel_tol=1e-6)


def test_calibration_hits_data(tmp_path):
    sim = mk(tmp_path)
    assert abs(sim.cal["base_gross_margin"] - 0.316) < 1e-4
    assert sim.cal["nash_check"]["rel_error_price"] < 1e-6
    rec = sim.step()
    assert math.isclose(rec["markets"]["M1"]["shares"][0], 0.05, rel_tol=1e-6)
    assert math.isclose(rec["markets"]["M1"]["revenue"][0], 28.82, rel_tol=1e-6)


def test_lower_cost_firm_gains_share():
    r = solve_market({"c": [0.9, 1, 1], "w": [1, 1, 1], "K": [1e9] * 3, "E": 100.0, "A0": 10.0}, 4.0, 0.0, 10.0)
    assert r["shares"][0] > r["shares"][1] and r["prices"][0] < r["prices"][1]


def test_full_loop_and_schemas(tmp_path):
    sim = mk(tmp_path, rounds=3)
    s = sim.run()
    assert s["rounds"] == 3 and s["llm_fallbacks"] == 0
    req = json.load(open(tmp_path / "t" / "decision_round_002_request.json"))
    jsonschema.validate(req, json.load(open("schemas/decision_request.schema.json")))
    rec = json.load(open(tmp_path / "t" / "round_002.json"))
    jsonschema.validate(rec["decision_response"], json.load(open("schemas/decision_response.schema.json")))


def test_ev_mode_runs(tmp_path):
    sim = mk(tmp_path, strategy={"apply_mode": "ev", "decision_model": "random"})
    rec = sim.step()
    assert rec["chosen_scenario"] is None and rec["applied"]["effects"]


def test_capacity_investment_arrives_after_lag(tmp_path):
    sim = mk(tmp_path)
    sim.step()
    K_before = sim.state["firms"]["F1"]["stocks"]["capacity"]["M1"]
    sim.apply_effects(1, [{"target": "invest_capacity", "op": "add", "value": 6.0, "firm_id": "F1", "market_id": "M1"}])
    assert sim.state["firms"]["F1"]["stocks"]["capacity_pipeline"][-1]["arrives_round"] == 3


def test_effect_validation():
    lim = {"mul_min": 0.5, "mul_max": 2.0, "wildcard_abs_max_months_revenue": 2.0}
    ok, _ = validate_effect({"target": "appeal", "op": "mul", "value": 5, "firm_id": "F1"}, ["F1"], ["M1"], lim, 30)
    assert ok["value"] == 2.0 and ok["clipped"]
    bad, why = validate_effect({"target": "price", "op": "mul", "value": 1}, ["F1"], ["M1"], lim, 30)
    assert bad is None and "unknown" in why


def test_decision_response_validation():
    req = {"scenarios": [{"scenario_id": "s1"}, {"scenario_id": "s2"}]}
    p, warn = validate_response({"probabilities": {"s1": 2, "s2": 2}}, req)
    assert p == {"s1": 0.5, "s2": 0.5} and warn
    with pytest.raises(ValueError):
        validate_response({"probabilities": {"s1": 1}}, req)


def test_wildcard_needs_named_cause():
    lim = {"mul_min": 0.5, "mul_max": 2.0, "wildcard_abs_max_months_revenue": 0.25,
           "investment_max_months_revenue": 2.0, "wildcard_note_min_words": 3}
    bad, why = validate_effect({"target": "wildcard", "op": "add", "value": 10, "firm_id": "F1", "note": "windfall"},
                               ["F1"], ["M1"], lim, 30)
    assert bad is None
    bad, why = validate_effect({"target": "wildcard", "op": "add", "value": 10, "firm_id": "F1",
                                "note": "strategy pays off nicely"}, ["F1"], ["M1"], lim, 30)
    assert bad is None
    ok, _ = validate_effect({"target": "wildcard", "op": "add", "value": 10, "firm_id": "F1",
                             "note": "EU fine for late deliveries"}, ["F1"], ["M1"], lim, 30)
    assert ok["value"] == 7.5 and ok["clipped"]


def test_long_run_preview(tmp_path):
    sim = mk(tmp_path)
    sim.step()
    base = sim.project(sim.state["firms"], sim.state["exogenous"], 1, sim.cfg["strategy"]["preview_horizon_months"])
    p0 = sim.impact_preview(1, [], base)
    assert all(abs(v["delta_npv_horizon"]) < 1e-9 for v in p0.values())
    eff = [{"target": "marginal_cost", "op": "mul", "value": 0.98, "firm_id": "F1", "market_id": "all"}]
    p1 = sim.impact_preview(1, eff, base)
    assert p1["F1"]["delta_npv_horizon"] > 0 > p1["F2"]["delta_npv_horizon"]


def test_api_key_never_written_to_outputs(tmp_path):
    from sim import Simulation, load_config
    secret = "sk-or-test-secret-do-not-write"
    sim = Simulation(load_config(None, {"llm": {"mock": True, "api_key": secret}, "output_dir": str(tmp_path)}),
                     run_id="k")
    sim.run(1)
    for p in tmp_path.rglob("*.json"):
        assert secret not in p.read_text(), p.name
    assert list(tmp_path.rglob("llm_calls_round_001.json"))


def test_decision_model_toggle_and_fallback(tmp_path):
    from sim import Simulation, load_config
    # off: fallback (uniform) is used even though "random" is configured
    sim = Simulation(load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path / "a"),
                                        "strategy": {"decision_model": "random", "decision_model_enabled": False}}),
                     run_id="off")
    rec = sim.step()
    assert rec["decision_response"]["model_id"] == "uniform-stub"
    # python plug-in
    sim = Simulation(load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path / "b"),
                                        "strategy": {"decision_model": "python:examples.decision_model.my_model:MyDecisionModel"}}),
                     run_id="py")
    rec = sim.step()
    assert rec["decision_response"]["model_id"] == "my-model-v0"
    # a broken model falls back instead of stopping the run
    class Broken:
        model_id = "broken"
        def evaluate(self, request):
            return {"probabilities": {"nope": 1.0}}
    sim = Simulation(load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path / "c")}), run_id="br",
                     decision_model=Broken())
    rec = sim.step()
    assert rec["decision_response"].get("fallback_used") and "failed" in rec["probability_warning"]


@pytest.mark.shipped_defaults
def test_default_config_runs_the_dm():
    """Decided 2026-11-28: the DM is on by default, with d20 odds, the rater and the sourced event pool."""
    from sim import load_config
    dm = load_config()["dm"]
    assert dm["enabled"] and dm["odds_model"] == "d20" and dm["dynamics"] == {"rater": True, "events": True}


def test_model_choice_maps_firm_and_judge_roles():
    from sim.config import apply_model_choice
    from sim.llm import LLMClient as LLM
    cfg = apply_model_choice({"model": "base", "role_models": {"dm_": "old"}}, "fast-firm", "fast-judge")
    llm = LLM(cfg)
    assert llm.model_for("firm:F2") == "fast-firm"
    for role in ("generator", "evaluator", "dm_narrator", "dm_rater", "company_briefing"):
        assert llm.model_for(role) == "fast-judge"
