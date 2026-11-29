"""Cross-module tests (audit, 2026-11-28). Each test exercises several parts together (LLM output -> validator ->
engine -> stocks -> decision model -> export) and checks a promise made in the specs:

- docs/technical-spec.md: effect rules, cash ledger, timing, "the run never stops"
- docs/decision-model-handoff.md: fallback on any broken reply, x_override
- docs/economic-model-design.md: previews show what the scenario really does, money is booked once

No LLM calls: the mock client is used, and where a test needs a specific LLM reply, the mock is wrapped.
"""
import json
import math

import jsonschema
import numpy as np
import pytest

from sim import Simulation, load_config
from sim.agents import eval_system
from sim.checks import run_scripted

SCHEMAS = __import__("pathlib").Path(__file__).resolve().parents[1] / "schemas"


def make(tmp_path, decision_model=None, **ov):
    cfg = {"llm": {"mock": True}, "output_dir": str(tmp_path)}
    for k, v in ov.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v
    return Simulation(load_config(None, cfg), run_id="it", decision_model=decision_model)


def with_evaluator(sim, effects_by_scenario):
    """Replace the mock evaluator's reply; firm and generator replies stay as they are."""
    inner = sim.llm.mock_fn

    def fn(role, user):
        if role == "evaluator":
            return {"scenarios": [{"scenario_id": sid, "effects": eff} for sid, eff in effects_by_scenario.items()]}
        return inner(role, user)
    sim.llm.mock_fn = fn
    return sim


class Fixed:
    """Decision model that always returns the same response (or calls a function to build it)."""
    model_id = "fixed-test"

    def __init__(self, fn):
        self.fn = fn

    def evaluate(self, request):
        ids = [s["scenario_id"] for s in request["scenarios"]]
        return self.fn(request, ids)


def pick(sid):
    return Fixed(lambda req, ids: {"schema_version": req["schema_version"], "round": req["round"],
                                   "probabilities": {i: (1.0 if i == sid else 0.0) for i in ids}})


def finite_round(rec):
    for m, mk in rec["markets"].items():
        for k in ("prices", "quantities", "shares", "revenue", "gross_profit"):
            assert all(math.isfinite(v) for v in mk[k]), (m, k, mk[k])
        assert all(p > 0 for p in mk["prices"])
        assert all(0 <= s <= 1 for s in mk["shares"])
    for f, p in rec["profit"].items():
        assert math.isfinite(p["total"]), (f, p)


# ------------------------------------------------------------------ the run never stops
BAD_RESPONSES = {
    "nan probability": lambda req, ids: {"probabilities": {i: float("nan") for i in ids}},
    "inf probability": lambda req, ids: {"probabilities": {ids[0]: float("inf"), **{i: 0.1 for i in ids[1:]}}},
    "string probability": lambda req, ids: {"probabilities": {i: "lots" for i in ids}},
    "list instead of object": lambda req, ids: [0.5, 0.5],
    "bad x_override value": lambda req, ids: {"probabilities": {i: 1 / len(ids) for i in ids},
                                              "x_override": {"F1": {"M1": {"appeal": "high"}}}},
    "x_override not an object": lambda req, ids: {"probabilities": {i: 1 / len(ids) for i in ids},
                                                  "x_override": ["F1", 2.0]},
    "x_override nan": lambda req, ids: {"probabilities": {i: 1 / len(ids) for i in ids},
                                        "x_override": {"F1": {"M1": {"marginal_cost": float("nan")}}}},
    "reply for another round": lambda req, ids: {"round": req["round"] + 1,
                                                 "probabilities": {i: 1 / len(ids) for i in ids}},
    "reply not an object": lambda req, ids: [0.5, 0.5],
}


@pytest.mark.parametrize("name", list(BAD_RESPONSES))
def test_broken_decision_model_reply_never_stops_the_run(tmp_path, name):
    """Handoff doc: any invalid reply -> that round uses the fallback and logs a warning; the run continues."""
    sim = make(tmp_path, decision_model=Fixed(BAD_RESPONSES[name]))
    recs = [sim.step() for _ in range(2)]
    for rec in recs:
        assert rec["decision_response"].get("fallback_used") is True, name
        assert rec["probability_warning"], name
        assert abs(sum(rec["probabilities"].values()) - 1) < 1e-9
        finite_round(rec)


def test_valid_x_override_sets_the_input(tmp_path):
    """Handoff doc: x_override sets an input to the given value after the scenario is applied."""
    sim = make(tmp_path, decision_model=Fixed(lambda req, ids: {
        "schema_version": req["schema_version"], "round": req["round"],
        "probabilities": {ids[0]: 1.0, **{i: 0.0 for i in ids[1:]}},
        "x_override": {"F1": {"M1": {"appeal": 1.07}}}}))
    rec = sim.step()
    assert rec["decision_response"].get("fallback_used") is not True
    assert math.isclose(rec["x_next"]["F1"]["M1"]["appeal"], 1.07, rel_tol=1e-9)
    assert math.isclose(sim.step()["x"]["F1"]["M1"]["appeal"], 1.07, rel_tol=1e-9)


def test_response_schema_matches_what_the_code_accepts():
    """The schema must not advertise x_override inputs the code ignores (x6, the wildcard, is not settable)."""
    schema = json.loads((SCHEMAS / "decision_response.schema.json").read_text())
    props = schema["properties"]["x_override"]["additionalProperties"]["additionalProperties"]["properties"]
    from sim.effects import X_TARGETS
    assert set(props) == set(X_TARGETS)


# ------------------------------------------------------------------ adversarial evaluator output
ADVERSARIAL = [
    {"firm_id": None, "market_id": "all", "target": "input_cost_index", "op": "add", "value": -2.0, "note": "x"},
    {"firm_id": None, "market_id": "all", "target": "outside_option_weight", "op": "add", "value": -100.0, "note": "x"},
    {"firm_id": None, "market_id": "all", "target": "expenditure", "op": "add", "value": -1e6, "note": "x"},
    {"firm_id": "F1", "market_id": "M1", "target": "appeal", "op": "add", "value": 50.0, "note": "free appeal"},
    {"firm_id": "F2", "market_id": "M1", "target": "capacity", "op": "add", "value": 1e6, "note": "x"},
    {"firm_id": "F3", "market_id": "M1", "target": "marginal_cost", "op": "mul", "value": float("nan"), "note": "x"},
    {"firm_id": "F3", "market_id": "M1", "target": "fixed_cost", "op": "add", "value": float("inf"), "note": "x"},
    {"firm_id": None, "market_id": "all", "target": "fx_usd_per_eur", "op": "add", "value": -5.0, "note": "x"},
    {"firm_id": None, "market_id": "all", "target": "interest_rate_pct_yr", "op": "add", "value": 1e4, "note": "x"},
]


def test_adversarial_effects_are_rejected_or_bounded(tmp_path):
    """Tech spec, effect rules: bad values are rejected or clipped. An LLM reply must never crash the run or
    give an input change beyond the multiplier limits (0.5-2.0), whether it is written as mul or add."""
    sim = make(tmp_path, decision_model=pick("s1"),
               markets=[{**load_config()["markets"][0], "fx_exposure": {"F1": 1.0}}])
    with_evaluator(sim, {"s1": ADVERSARIAL, "s2": [], "s3": []})
    rec = sim.step()
    finite_round(rec)
    lim = sim.cfg["strategy"]["limits"]
    base = rec["x"]
    for f in sim.firm_ids:
        for k in ("appeal", "capacity", "marginal_cost", "fixed_cost"):
            ratio = rec["x_next"][f]["M1"][k] / base[f]["M1"][k]
            assert lim["mul_min"] - 1e-9 <= ratio <= lim["mul_max"] + 1e-9, (f, k, ratio)
    e0, e1 = rec["exogenous"]["M1"], rec["exogenous_next"]["M1"]
    for k in ("input_cost_index", "outside_option_weight", "fx_usd_per_eur"):
        assert e1[k] > 0, k
    assert e1["expenditure"] > 0
    for _ in range(2):
        finite_round(sim.step())


def test_tariff_on_all_firms_expands_like_other_firm_targets(tmp_path):
    """Tech spec: 'A firm_id of "all" expands to every firm' - this must hold for tariff_pct too."""
    sim = make(tmp_path, decision_model=pick("s1"))
    with_evaluator(sim, {"s1": [{"firm_id": "all", "market_id": "M1", "target": "tariff_pct", "op": "add",
                                 "value": 10, "note": "new import duty"}], "s2": [], "s3": []})
    rec = sim.step()
    assert not rec["scenarios"][0]["rejected"], rec["scenarios"][0]["rejected"]
    assert rec["exogenous_next"]["M1"]["tariff_pct"] == {f: 10.0 for f in sim.firm_ids}


def test_evaluator_prompt_states_the_engine_lags(tmp_path):
    """The evaluator is told when investments pay off; that must match the engine's configured lags."""
    sim = make(tmp_path)
    st = sim.cfg["stocks"]
    text = eval_system(sim.firm_ids, sim.market_ids, 28.82, st)
    line = next(l for l in text.splitlines() if l.startswith("- invest_knowledge"))
    assert f"{st['knowledge_lag_rounds']} months" in line, line
    assert "18 months" not in text


# ------------------------------------------------------------------ money and timing across modules
def test_investment_is_paid_once_next_round_and_arrives_after_its_lag(tmp_path):
    """Cash ledger (tech spec): an investment chosen in round t is paid as a one-off in t+1, capacity arrives
    for round t+1+lag, and the cash identity holds every round."""
    sim = make(tmp_path, decision_model=pick("s1"))
    with_evaluator(sim, {"s1": [{"firm_id": "F2", "market_id": "M1", "target": "invest_capacity", "op": "add",
                                 "value": 12.0, "note": "new line"}], "s2": [], "s3": []})
    r1 = sim.step()
    with_evaluator(sim, {"s1": [], "s2": [], "s3": []})
    r2, r3 = sim.step(), sim.step()
    one_offs = [w["amount"] for w in r2["profit"]["F2"]["wildcard_parts"]["one_offs"]]
    assert one_offs == [-12.0]
    assert not r3["profit"]["F2"]["wildcard_parts"]["one_offs"]
    lag = sim.cfg["stocks"]["capacity_build_lag_rounds"]
    units = 12.0 / sim.cal["capex_per_unit"]
    k_before = r1["x"]["F2"]["M1"]["capacity"]
    k_rival = r1["x"]["F1"]["M1"]["capacity"]
    rec_arrival = [r1, r2, r3][1 + lag]       # paid in round 2, arrives for round 2 + lag
    gain = rec_arrival["x"]["F2"]["M1"]["capacity"] - rec_arrival["x"]["F1"]["M1"]["capacity"]
    assert math.isclose(gain, units, rel_tol=1e-9), (gain, units)
    assert math.isclose(k_before, k_rival)
    cash0 = sim.cfg["base_firm"]["cash_months_of_revenue"] * sim.cfg["base_firm"]["total_revenue_per_month"]
    for f in sim.firm_ids:
        total = sum(r["profit"][f]["total"] for r in (r1, r2, r3))
        assert math.isclose(r3["stocks_after_update"][f]["cash"], cash0 + total, rel_tol=1e-12)


def test_preview_predicts_the_scripted_outcome(tmp_path):
    """Economics doc: delta_npv_horizon is the change in discounted profit over the horizon versus no scenario.
    Running the same effect code-only must give the same number (preview and engine agree)."""
    H = 24
    ov = {"stocks": {"knowledge_noise_sd": 0.0}, "strategy": {"preview_horizon_months": H}}
    sim = make(tmp_path / "p", **ov)
    sim.step()
    effect = {"firm_id": "F1", "market_id": "M1", "target": "marginal_cost", "op": "mul", "value": 0.97, "note": "x"}
    t = sim.state["round"]
    base_npv = sim.project(sim.state["firms"], sim.state["exogenous"], t, H)
    prev = sim.impact_preview(t, [effect], base_npv)

    def realised(effects):
        s = make(tmp_path / f"r{len(effects)}", **ov)
        s.step()
        if effects:
            s.apply_effects(s.state["round"], effects)
        s._grow_exogenous()
        disc = (1 + s.cfg["strategy"]["discount_rate_yr"]) ** (1 / 12) - 1
        tr = run_scripted_from(s, H)
        return {f: sum(row[f] / (1 + disc) ** k for k, row in enumerate(tr, 1)) for f in s.firm_ids}

    a, b = realised([effect]), realised([])
    for f in sim.firm_ids:
        assert math.isclose(prev[f]["delta_npv_horizon"], a[f] - b[f], rel_tol=1e-3, abs_tol=1e-3), f


def run_scripted_from(sim, months):
    """Continue a simulation code-only from its current round for `months`; profit per firm per month."""
    out, p_start = [], {m: sim.state_prices(m) for m in sim.market_ids}
    t0 = sim.state["round"]
    for k in range(1, months + 1):
        t = t0 + k
        xs = {f: {m: sim.compute_x(f, m) for m in sim.market_ids} for f in sim.firm_ids}
        wild = {f: sim.wildcard_now(f, t)["total"] for f in sim.firm_ids}
        mk = sim.solve_all(xs, p_start)
        p_start = {m: mk[m]["prices"] for m in sim.market_ids}
        prof = {f: {"total": sum(mk[m]["gross_profit"][i] - xs[f][m]["fixed_cost"] for m in sim.market_ids) + wild[f]}
                for i, f in enumerate(sim.firm_ids)}
        sim._update_stocks(t, mk, prof)
        sim._grow_exogenous()
        out.append({f: prof[f]["total"] for f in sim.firm_ids})
    return out


def test_ev_with_certainty_equals_sampling_that_scenario(tmp_path):
    """Effects module: EV weighting with p = 1 must give exactly the sampled scenario's state."""
    effs = {"s1": [], "s2": [{"firm_id": "F1", "market_id": "M1", "target": "appeal", "op": "mul", "value": 1.04,
                              "note": "x"},
                             {"firm_id": "F2", "market_id": "M1", "target": "wildcard", "op": "add", "value": -2.0,
                              "note": "fine for late delivery"},
                             {"firm_id": "F3", "market_id": "M1", "target": "invest_capacity", "op": "add",
                              "value": 6.0, "note": "x"}], "s3": []}
    out = []
    for mode in ("sample", "ev"):
        sim = with_evaluator(make(tmp_path / mode, decision_model=pick("s2"), strategy={"apply_mode": mode}), effs)
        sim.step()
        recs = [sim.step() for _ in range(3)]
        out.append([(r["markets"]["M1"]["prices"], [r["profit"][f]["total"] for f in sim.firm_ids]) for r in recs])
    for (pa, ta), (pb, tb) in zip(*out):
        assert np.allclose(pa, pb, rtol=1e-9) and np.allclose(ta, tb, rtol=1e-9)


def test_previews_do_not_change_the_sampled_path(tmp_path):
    """Previews are dry runs: turning them off must not change any draw or outcome (seeded runs repeat)."""
    paths = []
    for H in (0, 12):
        sim = make(tmp_path / str(H), decision_model=None, strategy={"preview_horizon_months": H,
                                                                     "decision_model": "random"})
        paths.append([(r["chosen_scenario"], r["markets"]["M1"]["prices"]) for r in (sim.step() for _ in range(4))])
    assert paths[0] == paths[1]


def test_swapping_firms_swaps_outcomes(tmp_path):
    """Symmetry (DM spec criterion 6, legacy flow too): the same effect on F2 instead of F1 gives the mirrored
    prices and profits."""
    res = []
    for f in ("F1", "F2"):
        sim = with_evaluator(make(tmp_path / f, decision_model=pick("s1")),
                             {"s1": [{"firm_id": f, "market_id": "M1", "target": "marginal_cost", "op": "mul",
                                      "value": 0.95, "note": "x"}], "s2": [], "s3": []})
        sim.step()
        r = sim.step()
        res.append((r["markets"]["M1"]["prices"], [r["profit"][g]["total"] for g in sim.firm_ids]))
    (p1, t1), (p2, t2) = res
    assert math.isclose(p1[0], p2[1], rel_tol=1e-8) and math.isclose(p1[1], p2[0], rel_tol=1e-8)
    assert math.isclose(t1[0], t2[1], rel_tol=1e-8) and math.isclose(t1[2], t2[2], rel_tol=1e-8)


# ------------------------------------------------------------------ N firms and several markets
@pytest.mark.parametrize("n", [1, 2, 5])
def test_any_number_of_firms_runs_and_calibrates(tmp_path, n):
    """Spec: N = 3 by default, adjustable. Calibration must hold for any N, and the mock loop must run."""
    sim = make(tmp_path, n_firms=n)
    recs = [sim.step() for _ in range(2)]
    m = recs[0]["markets"]["M1"]
    assert np.allclose(m["shares"], 0.05, rtol=1e-6)
    assert np.allclose(m["revenue"], 28.82, rtol=1e-6)
    req = json.loads((tmp_path / "it" / "decision_round_002_request.json").read_text())
    jsonschema.validate(req, json.loads((SCHEMAS / "decision_request.schema.json").read_text()))
    for r in recs:
        finite_round(r)


def test_two_markets_split_revenue_and_keep_the_ledger(tmp_path):
    """The code supports several markets: revenue splits across them and the cash identity still holds."""
    m1 = load_config()["markets"][0]
    sim = make(tmp_path, markets=[{**m1, "market_id": "M1"}, {**m1, "market_id": "M2", "name": "Second"}])
    recs = [sim.step() for _ in range(3)]
    r = recs[0]
    tot = sum(r["markets"][m]["revenue"][0] for m in ("M1", "M2"))
    assert math.isclose(tot, 28.82, rel_tol=1e-6)
    cash0 = sim.cfg["base_firm"]["cash_months_of_revenue"] * sim.cfg["base_firm"]["total_revenue_per_month"]
    for f in sim.firm_ids:
        assert math.isclose(recs[-1]["stocks_after_update"][f]["cash"],
                            cash0 + sum(x["profit"][f]["total"] for x in recs), rel_tol=1e-12)
    req = json.loads((tmp_path / "it" / "decision_round_003_request.json").read_text())
    jsonschema.validate(req, json.loads((SCHEMAS / "decision_request.schema.json").read_text()))


# ------------------------------------------------------------------ export agrees with the engine
def test_export_timeseries_reconciles_with_round_records(tmp_path):
    """Output protocol: profit identity per row, cumulative NPV equals the engine's NPV, stock_cash equals the
    engine's cash, and every applied investment shows as a one-off next round."""
    sim = make(tmp_path, strategy={"decision_model": "random"})
    sim.run(4)
    ts = json.loads((tmp_path / "it" / "export" / "timeseries.json").read_text())
    last = {r["firm_id"]: r for r in ts if r["round"] == 4}
    for f in sim.firm_ids:
        assert math.isclose(last[f]["npv_cumulative"], sim.state["firms"][f]["npv"], rel_tol=1e-9)
        assert math.isclose(last[f]["stock_cash"], sim.state["firms"][f]["stocks"]["cash"], rel_tol=1e-9)
    for r in ts:
        assert math.isclose(r["profit_total"], r["profit_gross"] - r["profit_fixed_cost"] + r["profit_other_income"] + r["profit_wildcard"],
                            rel_tol=1e-9, abs_tol=1e-9)
    by = {(r["round"], r["firm_id"]): r for r in ts}
    for r in ts:
        nxt = by.get((r["round"] + 1, r["firm_id"]))
        spent = r["invest_capacity_applied"] + r["invest_knowledge_applied"]
        if nxt and spent:
            assert nxt["wildcard_one_offs"] <= -spent + 1e-9


# ---------------------------------------------------------------- phase 3 (robustness of the run loop)
def test_round_log_holds_exactly_this_rounds_calls_in_a_fixed_order(tmp_path):
    """Each round's llm_calls file lists the N firm calls (in id order), then generator and evaluator."""
    sim = make(tmp_path, n_firms=4)
    for t in (1, 2):
        rec = sim.step()
        roles = [c["role"] for c in rec["llm_calls"]]
        assert roles == [f"firm:{f}" for f in sim.firm_ids] + ["generator", "evaluator"]
        saved = json.loads((tmp_path / "it" / f"llm_calls_round_{t:03d}.json").read_text())
        assert [c["role"] for c in saved] == roles


def test_disabled_decision_model_wins_over_one_passed_in(tmp_path):
    sim = make(tmp_path, decision_model=pick("s2"), strategy={"decision_model_enabled": False})
    assert sim.dm is sim.dm_fallback


def test_failed_run_is_marked_failed_in_the_export(tmp_path):
    """A run that stops on an error (here a fake budget stop in round 2) must not stay 'running' for a demo."""
    sim = make(tmp_path)
    inner = sim.llm.mock_fn

    def fn(role, user):
        if role == "generator" and sim.state["round"] == 2:
            raise RuntimeError("budget reached")
        return inner(role, user)
    sim.llm.mock_fn = fn
    with pytest.raises(RuntimeError):
        sim.run(3)
    man = json.loads((tmp_path / "it" / "export" / "manifest.json").read_text())
    assert man["status"] == "failed"
    assert man["rounds_completed"] == 1


def test_manifest_has_calibration_while_running(tmp_path):
    sim = make(tmp_path)
    sim.run(1)
    (tmp_path / "it" / "summary.json").unlink()          # as during a run, before the summary exists
    from sim.export import export_run
    export_run(str(tmp_path / "it"), status="running")
    man = json.loads((tmp_path / "it" / "export" / "manifest.json").read_text())
    assert man["calibration"]["p0"] == pytest.approx(sim.cal["p0"])


# ---------------------------------------------------------------- follow-ups: determinism, preview shortcuts
def test_same_seed_gives_the_same_run(tmp_path):
    runs = []
    for k in (1, 2):
        sim = make(tmp_path / str(k), strategy={"decision_model": "random"})
        sim.run(3)
        runs.append([(r["chosen_scenario"], r["profit"], r["stocks_after_update"]) for r in sim.history])
    assert runs[0] == runs[1]


def test_preview_shortcuts_match_the_full_computation(tmp_path):
    sim = make(tmp_path)
    sim.step()
    t, H = sim.state["round"], sim.cfg["strategy"]["preview_horizon_months"]
    base = sim.project(sim.state["firms"], sim.state["exogenous"], t, H)
    assert sim.impact_preview(t, [], base) == sim._impact_preview(t, [], base, H)
    eff = [{"firm_id": "F1", "market_id": "M1", "target": "marginal_cost", "op": "mul", "value": 0.97, "note": "x"}]
    first = sim.impact_preview(t, eff, base)
    first["F1"]["delta_profit_from_x"] = -999            # callers may mutate; the cache must not be affected
    assert sim.impact_preview(t, eff, base) == sim._impact_preview(t, eff, base, H)
