"""DM tier 1 dynamics (research 'Nonlinear dynamics for the DM'): parameter registry, bounded price multiplier,
precedent book, event pool, log-space input cap. Thresholds are from the report or stated here."""
import json
import math
import os

import numpy as np
import pytest

from sim import Simulation, load_config
from sim.engine import cap_log_multipliers
from sim.events import EventPool
from sim.params import LABELS, P, registry
from sim.precedents import PrecedentBook, combine, jaccard, tokens


def mk(tmp_path, rounds=3, **dyn):
    dyn = dyn or {"rater": True, "events": True}
    cfg = load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": rounds,
                             "dm": {"enabled": True, "dynamics": dyn}})
    return Simulation(cfg, run_id="dyn")


# ------------------------------------------------------------------ registry
def test_every_parameter_has_label_and_source():
    for k, v in registry().items():
        assert v["label"] in LABELS, k
        assert v.get("source"), k
    with pytest.raises(KeyError):
        P("no_such_parameter")


def test_tariff_transition_rows_sum_to_one():
    for row in P("tariff_regime_monthly_transitions"):
        assert abs(sum(row) - 1) < 1e-12


# ------------------------------------------------------------------ bounded multiplier
def test_novel_ruling_is_shrunk_and_stays_in_band():
    m, a = combine(3.0, "novel", [], 0.0)
    assert 1 < m < 3                                    # weight 0.7 toward the menu pick, soft clip at ln 3
    h = P("band_novel_log")
    assert math.isclose(m, math.exp(h * math.tanh(0.7 * math.log(3) / h)), rel_tol=1e-9)
    m, _ = combine(0.33, "novel", [], 0.0)
    assert 0.33 < m < 1


def _prec(m, s=1.0):
    return {"pid": "X", "m_final": m, "similarity": s, "age_weight": 1.0}


def test_band_narrows_with_three_precedents():
    _, a1 = combine(3.0, "distinguish", [_prec(1.0)], 0.0)
    _, a3 = combine(3.0, "distinguish", [_prec(1.0)] * 3, 0.0)
    assert a1["band_half_width_log"] == P("band_novel_log")
    assert a3["band_half_width_log"] == P("band_precedented_log")


def test_follow_outside_tolerance_becomes_distinguish():
    _, a = combine(2.0, "follow", [_prec(1.0)], 0.0)
    assert a["decision"] == "distinguish" and "reclassified" in a
    m, a = combine(1.0, "follow", [_prec(1.2)], 0.0)      # ln 1.2 = 0.18, inside the 0.22 tolerance
    assert a["decision"] == "follow" and m > 1


def test_joint_cap_on_level_shift_plus_price():
    m, a = combine(3.0, "novel", [], 1.0)               # hard (+1 logit) and dear: total capped at 1.5
    assert a["joint_cap_bound"] and math.isclose(math.log(m), 0.5, rel_tol=1e-9)
    m, a = combine(3.0, "novel", [], 3.0)               # near impossible: no room left for a price shift
    assert m == 1.0


def test_multiplier_scales_coverage_and_conserves_money(tmp_path):
    sim = mk(tmp_path)
    gm = sim.gm
    nm = gm.normalise({f: {"move": f"{f} funds R&D for a next-generation separator.", "budget_raw": 20,
                           "rationale": "t"} for f in sim.firm_ids})
    aim = [{"firm_id": "F1", "input": "appeal", "direction": "up", "size_pct": 2, "kind": "funded", "cause_quote": "t"}]
    aims = {f: ([{**aim[0], "firm_id": f}], "test") for f in sim.firm_ids}
    base = gm.price_moves(nm, [], aims, {})
    rt = {"F1": {"level": "standard", "m_final": 2.0}}
    dear = gm.price_moves(nm, [], aims, rt)
    assert math.isclose(dear["F1"]["coverage"], base["F1"]["coverage"] / 2, rel_tol=1e-9)
    assert dear["F1"]["allotment"] <= base["F1"]["allotment"] + 1e-12   # a dearer plan buys less list value
    assert dear["F2"]["coverage"] == base["F2"]["coverage"]


# ------------------------------------------------------------------ precedent book
def test_constitution_is_seeded_from_anchor_moves(tmp_path):
    sim = mk(tmp_path)
    recs = sim.gm.book.records
    assert recs and all(r["status"] == "constitutional" for r in recs)
    assert all(r["level"] != "no_roll" for r in recs)


def test_retrieval_needs_similar_text_and_direction(tmp_path):
    sim = mk(tmp_path)
    b = sim.gm.book
    b.add({"round": 1, "move": "Fund R&D for a next-generation separator product", "tokens": tokens(
        "Fund R&D for a next-generation separator product"), "signs": ["appeal:up"], "level": "hard",
        "m_llm": 1.4, "m_final": 1.27, "decision": "novel", "outcome": None, "status": "active"})
    aim = [{"input": "appeal", "direction": "up", "size_pct": 2}]
    hit = b.retrieve("Fund R&D for a next-generation separator", aim, 2)
    assert any(p["move"].startswith("Fund R&D for a next") for p in hit)
    miss = b.retrieve("Fund R&D for a next-generation separator", [{"input": "capacity", "direction": "up",
                                                                     "size_pct": 2}], 2)
    assert not any(p["move"].startswith("Fund R&D for a next") for p in miss)
    assert jaccard(tokens("open a sales office"), tokens("sales office opening")) > 0.3


# ------------------------------------------------------------------ event pool
def test_event_hazards_match_pool_probabilities(tmp_path):
    """Base-rate check without LLMs: disruption frequency at normal utilisation is p0 within 4 binomial SDs."""
    sim = mk(tmp_path, events=True)
    sim.step()
    pool = sim.events
    n, hits = 3000, 0
    for t in range(2, 2 + n):
        out = pool.draw(t)
        hits += sum(1 for r in out["log"] if r["mechanism"] == "supply_disruption" and r["outcome"])
        pool.st["pending"] = []                       # isolate the hazard from scheduled consequences
    trials = n * len(sim.firm_ids)
    p = P("disruption_p0_monthly")
    assert abs(hits - trials * p) < 4 * math.sqrt(trials * p * (1 - p))


def test_every_draw_is_logged_with_p_and_uniform(tmp_path):
    sim = mk(tmp_path, events=True)
    sim.step()
    out = sim.events.draw(2)
    mechs = {r["mechanism"] for r in out["log"]}
    assert {"uncertainty", "tariff_regime", "ad_petition", "supply_disruption"} <= mechs
    assert all(0 <= r["p"] <= 1 and 0 <= r["draw"] < 1 and r["outcome"] == (r["draw"] < r["p"])
               for r in out["log"] if r["mechanism"] != "tariff_regime")


def test_disruption_is_reversed_exactly(tmp_path):
    sim = mk(tmp_path, events=True)
    sim.step()
    pool = sim.events
    f = sim.firm_ids[0]
    before = sim.compute_x(f, sim.market_ids[0])
    eff = [pool._fx(f, "capacity", "mul", 0.7, "t"), pool._fx(f, "marginal_cost", "mul", 1.1, "t")]
    inv = [pool._fx(f, "capacity", "mul", 1 / 0.7, "t"), pool._fx(f, "marginal_cost", "mul", 1 / 1.1, "t")]
    sim.apply_effects(1, eff)
    sim.apply_effects(1, inv)
    after = sim.compute_x(f, sim.market_ids[0])
    for k in ("capacity", "marginal_cost"):
        assert math.isclose(before[k], after[k], rel_tol=1e-12)


def test_log_cap_clips_composed_multipliers():
    eff = [{"target": "appeal", "op": "mul", "value": 1.8, "firm_id": "F1"},
           {"target": "appeal", "op": "mul", "value": 1.6, "firm_id": "F1"},
           {"target": "appeal", "op": "mul", "value": 1.1, "firm_id": "F2"}]
    out, log = cap_log_multipliers(eff)
    f1 = sum(math.log(e["value"]) for e in out if e["firm_id"] == "F1")
    assert math.isclose(f1, P("x_log_cap")[1], rel_tol=1e-9) and len(log) == 1
    assert out[2]["value"] == 1.1


# ------------------------------------------------------------------ integration
def test_mock_run_with_dynamics(tmp_path):
    sim = mk(tmp_path, rounds=6)
    sim.run()
    for r in sim.history:
        assert all(x["ok"] for x in r["dm"]["ledger"]), r["dm"]["ledger"]
        for s in r["scenarios"]:
            if s["driver"] == "outside_event":
                assert not [e for e in s["effects"] if e["target"] not in ("dm_funded", "dm_cash")]
        assert "events" in r and "state" in r["events"]
    rated = [m for r in sim.history for m in r["dm"]["moves"].values() if m.get("rating")]
    assert rated and all(P("rater_menu")[0] <= m["rating"]["m_final"] <= P("rater_menu")[-1] for m in rated)
    assert any(p.get("outcome") for p in sim.gm.book.records if p["status"] != "constitutional")
    ex = os.path.join(str(tmp_path), "dyn", "export")
    for f in ("events.json", "ratings.json", "precedents.json", "parameters_used.json"):
        assert os.path.exists(os.path.join(ex, f)), f
    man = json.load(open(os.path.join(ex, "manifest.json")))
    assert "ratings.json" in man["files"]
    assert "sk-" not in open(os.path.join(ex, "parameters_used.json")).read()


def test_dynamics_off_leaves_slice1_unchanged(tmp_path):
    cfg = load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": 2, "dm": {"enabled": True}})
    sim = Simulation(cfg, run_id="s1")
    sim.run()
    assert sim.events is None and sim.gm.book is None
    assert all(m["level"] in ("standard", "no_roll") for r in sim.history for m in r["dm"]["moves"].values())


# ------------------------------------------------------------------ D&D rulebook and DC kept inside the DM
def test_d20_check_matches_dnd_table():
    from sim.rulebook import d20_bands, scenario_mix
    p = d20_bands("standard", 4)              # DC 15, +4: meet it on 11+ -> 50%
    assert p["success"] == pytest.approx(0.5) and p["success_with_cost"] == pytest.approx(0.1)
    assert p["partial"] == pytest.approx(0.1) and p["failure"] == pytest.approx(0.3)
    assert sum(d20_bands("hard", 4).values()) == pytest.approx(1.0)
    assert d20_bands("near_impossible", 4)["success"] == 0.0
    m = scenario_mix("near_impossible", 4, 6)
    assert m["success_like"] == 1 and m["shortfall"] == 5    # a long shot still gets its success scenario
    assert scenario_mix("routine", 4, 6)["success_like"] == 5


def test_dc_shapes_plan_and_stays_out_of_the_request(tmp_path):
    cfg = load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": 2,
                             "dm": {"enabled": True, "odds_model": "d20", "dynamics": {"rater": True, "events": True}}})
    sim = Simulation(cfg, run_id="dc")
    sim.run()
    r = sim.history[-1]
    assert r["dm"]["log"]["dc_mix"], "the DC plan was not built"
    req = json.load(open(os.path.join(str(tmp_path), "dc", r["decision_request_file"])))
    for f, mv in req["dm"]["moves"].items():
        assert not {"level", "odds", "coverage", "m"} & set(mv), mv.keys()
    assert all("code_prior" not in s for s in req["scenarios"])
    nar = [c for c in sim.llm.calls if c["role"] == "dm_narrator"][-1]
    assert "DC " in nar["system"] and "works in" in nar["system"]


def test_collisions_reach_the_narrator():
    from sim.dm import collisions, guessed_aim, scenario_plan_dc
    g = {f: guessed_aim("Open a distributor network in a new US region") for f in ("F1", "F2", "F3")}
    coll = collisions(g, ["F1", "F2", "F3"])
    assert coll == {"market_access": ["F1", "F2", "F3"]}
    mix = {f: {"level": "standard", "dc": 15, "success_like": 4, "shortfall": 2} for f in g}
    assert "INTERACTIONS" in scenario_plan_dc(["F1", "F2", "F3"], 6, mix, coll)


# ------------------------------------------------------------------ tail events
def test_tail_events_are_asked_for_and_labelled(tmp_path):
    from sim.dm import NARRATOR_SYSTEM, _tail
    assert "tail event" in NARRATOR_SYSTEM and '"tail"' in NARRATOR_SYSTEM
    assert [_tail(x) for x in ("negative", "Positive", None, "none", True, False, "yes")] == \
        ["negative", "positive", "none", "none", "negative", "none", "negative"]
    sim = mk(tmp_path, rounds=2)
    sim.run()
    sc = [s for r in sim.history for s in r["scenarios"]]
    assert all(s.get("tail") in ("negative", "positive", "none") for s in sc)
    assert any(s["tail"] == "negative" for s in sc)
    for r in sim.history:                                # tails still pass the money and payoff checks
        assert all(x["ok"] for x in r["dm"]["ledger"])


def test_every_judging_prompt_has_the_neutrality_rule():
    from sim.dm import MAPPER_SYSTEM, NARRATOR_SYSTEM
    from sim.rater import RATER_SYSTEM
    for p in (NARRATOR_SYSTEM, RATER_SYSTEM, MAPPER_SYSTEM):
        assert "strictly neutral" in p


# ------------------------------------------------------------------ odds vs an over-ambitious aim (live UI run, 2026-11-28)
def test_overambitious_aim_does_not_zero_the_odds(tmp_path):
    """F2 aimed market access 0.9 -> 1.0 with EUR 6.3M: list price ~EUR 276M, so coverage 0.02 gave 0% odds although
    the success scenario still paid the full budget-limited allotment. Odds now measure delivering that allotment."""
    sim = mk(tmp_path)
    gm = sim.gm
    nm = gm.normalise({f: {"move": f"{f} expands distribution into the remaining regions.", "budget_raw": 6.3,
                           "rationale": "t"} for f in sim.firm_ids})
    big = {f: ([{"firm_id": f, "input": "market_access", "direction": "up", "size_pct": 10, "kind": "funded",
                 "cause_quote": "t"}], "test") for f in sim.firm_ids}
    small = {f: ([{**big[f][0][0], "size_pct": 1}], "test") for f in sim.firm_ids}
    rt = {f: {"level": "standard", "m_final": 1.0} for f in sim.firm_ids}
    a, b = gm.price_moves(nm, [], big, rt)["F2"], gm.price_moves(nm, [], small, rt)["F2"]
    assert a["coverage"] < 0.1 and a["coverage_for_odds"] == 1.0
    assert a["odds"]["success"] > 0.2                       # standard DC at coverage 1, not 0%
    assert b["odds"]["success"] >= a["odds"]["success"]     # a modest, fully funded aim is never worse
    assert gm.ys.pct_for("F2", "market_access", gm.ys.price("F2", "market_access", 2)) == pytest.approx(2, abs=1e-3)


# ------------------------------------------------------------------ invented outside hits (live UI run, 2026-11-28)
def _ext_scenario(firm, inp, pct=20):
    return {"scenario_id": "s9", "driver": "rival_reaction", "cause": "t", "tags": {}, "rejected": [],
            "lines_llm": [{"firm_id": firm, "input": inp, "direction": "down", "size_pct": pct, "kind": "external",
                           "cause_quote": "technicians run out"}]}


@pytest.mark.parametrize("rule,coll,expect", [
    ("collision", {"market_access": ["F2", "F3"]}, 0.85),   # colliding firm, contested input: kept, capped at 15%
    ("collision", {"customer_base": ["F2", "F3"]}, None),   # collision on another input: dropped
    ("pool_only", {"market_access": ["F2", "F3"]}, None),
    ("free", {}, 0.80)])
def test_external_rule(tmp_path, rule, coll, expect):
    sim = mk(tmp_path)
    gm = sim.gm
    gm.cfg["external_rule"] = rule
    gm.round_collisions = coll
    inp = "market_access" if expect != 0.80 else "capacity"
    s = _ext_scenario("F2", inp)
    nm = gm.normalise({f: {"move": "hold", "budget_raw": 0, "rationale": "t"} for f in sim.firm_ids})
    eff, _ = gm.build_effects(1, s, nm, gm.price_moves(nm, [], {f: ([], "t") for f in sim.firm_ids}, {}))
    ext = [e for e in eff if e["target"] == inp]
    if expect is None:
        assert not ext and s["rejected"]
    else:
        assert ext and ext[0]["value"] == pytest.approx(expect)


def test_narrator_is_told_to_make_moves_interact():
    from sim.dm import NARRATOR_SYSTEM
    assert "how the moves affect each other" in NARRATOR_SYSTEM and "did nothing related" in NARRATOR_SYSTEM
def test_rater_rates_this_months_step_not_the_vision():
    from sim.rater import rater_system
    assert "not the firm's long-term vision" in rater_system()


# ------------------------------------------------------------------ roll first, then the story (dm.outcome_source)
def test_d20_roll_degrees():
    import numpy as np
    from sim.dm import roll_d20
    rng = np.random.default_rng(0)
    rs = [roll_d20(rng, "standard", 4) for _ in range(4000)]
    share = {o: sum(r["outcome"] == o for r in rs) / len(rs) for o in ("success", "success_with_cost", "partial", "failure")}
    assert abs(share["success"] - 0.5) < 0.03 and abs(share["failure"] - 0.3) < 0.03   # matches d20_bands
    for r in rs[:50]:
        m = r["d20"] + 4 - 15
        assert r["margin"] == m and (r["outcome"] == "success") == (m >= 0)
    assert roll_d20(rng, "no_roll", 0)["outcome"] == "success"


def _rolled_sim(tmp_path, src="d20", rounds=2):
    cfg = load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": rounds,
                             "dm": {"enabled": True, "odds_model": "d20", "outcome_source": src,
                                    "dynamics": {"rater": True, "events": True}}})
    return Simulation(cfg, run_id="roll")


def test_roll_first_every_scenario_keeps_the_rolled_outcome(tmp_path):
    sim = _rolled_sim(tmp_path)
    sim.run()
    for r in sim.history:
        rolls = r["dm"]["log"]["rolls"]
        movers = [f for f, m in r["dm"]["moves"].items() if m["level"] != "no_roll"]
        assert set(rolls) == set(movers)                     # every mover has an outcome row
        for s in r["scenarios"]:
            for f, x in rolls.items():
                assert s["tags"][f] == x["outcome"]
        for f in movers:
            assert r["dm"]["moves"][f]["roll"]["outcome"] in ("success", "success_with_cost", "partial", "failure")
        assert all(x["ok"] for x in r["dm"]["ledger"])
    nar = [c for c in sim.llm.calls if c["role"] == "dm_narrator"][-1]
    assert "ALREADY ROLLED" in nar["system"] and "wild" in nar["system"]


def test_jev_without_roll_outcomes_falls_back_to_d20(tmp_path):
    sim = _rolled_sim(tmp_path, "jev", rounds=1)
    sim.run()
    rolls = sim.history[0]["dm"]["log"]["rolls"]
    assert rolls and all("used d20" in r.get("note", "") for r in rolls.values())


def test_serendipity_is_small_and_labelled(tmp_path):
    sim = _rolled_sim(tmp_path, rounds=1)
    gm = sim.gm
    gm.round_collisions = {}
    nm = gm.normalise({f: {"move": f"{f} funds R&D for a new pump.", "budget_raw": 10, "rationale": "t"}
                       for f in sim.firm_ids})
    s = {"scenario_id": "s9", "driver": "moves", "cause": "t", "tags": {f: "failure" for f in sim.firm_ids},
         "rejected": [], "lines_llm": [{"firm_id": "F1", "input": "market_access", "direction": "up", "size_pct": 10,
                                        "kind": "external", "cause_quote": "test rig draws an aerospace customer"},
                                       {"firm_id": "F2", "input": "capacity", "direction": "down", "size_pct": 10,
                                        "kind": "external", "cause_quote": "unrelated hit"}]}
    info = gm.price_moves(nm, [], {f: ([], "t") for f in sim.firm_ids}, {})
    eff, _ = gm.build_effects(1, s, nm, info)
    ser = [e for e in eff if e.get("effect_class") == "serendipity"]
    assert len(ser) == 1 and ser[0]["value"] == pytest.approx(1.06)        # capped at serendipity_max_pct
    assert not [e for e in eff if e["target"] == "capacity"]                # rival hit without a collision: dropped


def test_roll_first_prompt_drops_the_mix_rules(tmp_path):
    sim = _rolled_sim(tmp_path, rounds=1)
    sim.run()
    nar = [c for c in sim.llm.calls if c["role"] == "dm_narrator"][-1]["system"]
    assert "already rolled by the referee" in nar and "needs at least one scenario where its move" not in nar


def test_side_effects_of_own_move_and_budget_always_paid(tmp_path):
    """Live UI run 2026-11-29: a near-impossible move (empty aim) was never charged, and narrated side
    consequences never became effects, so every scenario had the same rows."""
    sim = _rolled_sim(tmp_path, rounds=1)
    gm = sim.gm
    gm.round_collisions = {}
    nm = gm.normalise({"F1": {"move": "Build a moon base.", "budget_raw": 10, "rationale": "t"},
                       "F2": {"move": "Hold course.", "budget_raw": 0, "rationale": "t"},
                       "F3": {"move": "F3 funds R&D for a new pump.", "budget_raw": 10, "rationale": "t"}})
    s = {"scenario_id": "s9", "driver": "moves", "cause": "t", "tags": {"F1": "failure", "F3": "failure"},
         "rejected": [], "lines_llm": [
             {"firm_id": "F1", "input": "customer_base", "direction": "down", "size_pct": 10, "kind": "side",
              "cause_quote": "the failure hurts its reputation"},
             {"firm_id": "F3", "input": "customer_base", "direction": "up", "size_pct": 5, "kind": "side",
              "cause_quote": "test rig draws an aerospace customer"},
             {"firm_id": "F2", "input": "customer_base", "direction": "down", "size_pct": 5, "kind": "side",
              "cause_quote": "F2 did nothing"}]}
    info = gm.price_moves(nm, [], {"F1": ([], "none"), "F2": ([], "none"), "F3": ([], "t")}, {})
    eff, _ = gm.build_effects(1, s, nm, info)
    cash = {e["firm_id"]: e["value"] for e in eff if e["target"] == "dm_cash"}
    assert cash["F1"] == pytest.approx(-10) and "F2" not in cash       # empty aim: budget still paid
    side = {e["firm_id"]: e for e in eff if e.get("effect_class") in ("serendipity", "side_cost")}
    assert side["F1"]["value"] == pytest.approx(0.90) and side["F1"]["effect_class"] == "side_cost"
    assert side["F3"]["value"] == pytest.approx(1.05) and side["F3"]["effect_class"] == "serendipity"
    assert "F2" not in side and s["rejected"]                          # a firm that held course is not hit
    gm.cfg["side_downside"] = False
    s["rejected"] = []
    eff, _ = gm.build_effects(1, s, nm, info)
    assert not [e for e in eff if e.get("effect_class") == "side_cost"]
