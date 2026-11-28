"""Human controls (docs/control-protocol.md): pause points, human moves, shocks, replay, CLI and HTTP API.
All runs use the mock LLM and the DM, so they are free and deterministic."""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

import pytest

from sim import Simulation, load_config
from sim import control as C

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW_OFF = {"preview_horizon_months": 0}


def mk(tmp_path, run_id="t", rounds=3, control=None, dm=True, **ov):
    base = {"llm": {"mock": True}, "output_dir": str(tmp_path), "dm": {"enabled": dm}, "rounds": rounds,
            "strategy": dict(PREVIEW_OFF), "report": False}
    if control is not None:
        base["control"] = {"enabled": True, "poll_s": 0.05, **control}
    base.update(ov)
    return Simulation(load_config(None, base), run_id=run_id)


def run(tmp_path, **kw):
    sim = mk(tmp_path, **kw)
    sim.run()
    return sim


def prices(sim, t):
    return sim.history[t - 1]["markets"]["M1"]["prices"]


def shares(sim, t):
    return sim.history[t - 1]["markets"]["M1"]["shares"]


def handled(sim):
    with open(os.path.join(sim.out_dir, "control", "interventions.json")) as fh:
        return json.load(fh)["handled"]


# ------------------------------------------------------------------ off by default, nothing changes
def test_controls_on_without_records_change_nothing(tmp_path):
    a = run(tmp_path / "a")
    b = run(tmp_path / "b", control={})
    assert a.ctl is None and not os.path.exists(os.path.join(a.out_dir, "control"))
    for ra, rb in zip(a.history, b.history):
        assert ra["markets"]["M1"]["prices"] == rb["markets"]["M1"]["prices"]
        assert ra["moves"] == rb["moves"]
        assert ra["chosen_scenario"] == rb["chosen_scenario"]
    ua = sorted(c["user"] for c in a.llm.calls)   # firm calls finish in thread order
    ub = sorted(c["user"] for c in b.llm.calls)
    assert ua == ub, "prompts must be byte-identical when no intervention is made"
    man = json.load(open(os.path.join(a.out_dir, "export", "manifest.json")))
    assert man["controls_used"] is False and "interventions.json" not in man["files"]


# ------------------------------------------------------------------ human moves: same pricing as LLM moves
def test_human_move_is_priced_like_the_same_llm_move(tmp_path):
    base = run(tmp_path / "base")
    llm_move = base.history[1]["moves"]["F1"]
    rec = {"kind": "move", "round": 2, "firm_id": "F1", "move": llm_move["move"],
           "budget_eur_m": llm_move["budget_requested_eur_m"], "rationale": llm_move["rationale"]}
    hum = run(tmp_path / "hum", control={"interventions": [rec]})
    h = hum.history[1]
    assert h["moves"]["F1"]["source"] == "human" and base.history[1]["moves"]["F1"]["source"] == "llm"
    for k in ("budget_eur_m", "cash_capped", "no_roll"):
        assert h["moves"]["F1"][k] == llm_move[k]
    for k in ("allotment", "odds", "aim", "level"):
        assert h["dm"]["moves"]["F1"][k] == base.history[1]["dm"]["moves"]["F1"][k]
    assert h["applied"] == base.history[1]["applied"]
    assert prices(hum, 3) == prices(base, 3)
    # the LLM was not asked for F1 in round 2
    n_firm_calls = [sum(1 for c in s.llm.calls if c["role"] == "firm:F1") for s in (base, hum)]
    assert n_firm_calls[1] == n_firm_calls[0] - 1


def test_human_budget_above_cash_is_capped(tmp_path):
    rec = {"kind": "move", "round": 1, "firm_id": "F2", "move": "Build three new plants across the US.",
           "budget_eur_m": 1e6}
    sim = run(tmp_path, rounds=1, control={"interventions": [rec]})
    mv = sim.history[0]["moves"]["F2"]
    assert bool(mv["cash_capped"]) and mv["budget_eur_m"] < 1e6
    assert mv["budget_eur_m"] <= sim.state["firms"]["F2"]["stocks"]["cash"] + 200   # at most the cash it had


def test_human_move_rejected_without_dm(tmp_path):
    rec = {"kind": "move", "round": 1, "firm_id": "F1", "move": "Cut prices.", "budget_eur_m": 0}
    sim = run(tmp_path, rounds=1, dm=False, control={"interventions": [rec]})
    h = handled(sim)
    assert h[0]["status"] == "rejected" and "dm.enabled" in h[0]["reason"]
    assert sim.history[0]["moves"]["F1"]["source"] in ("llm", "fallback")


def test_move_for_all_firms(tmp_path):
    rec = {"kind": "move", "round": 1, "firm_id": "*", "move": "Hold course and protect cash.", "budget_eur_m": 0}
    sim = run(tmp_path, rounds=1, control={"interventions": [rec]})
    assert all(sim.history[0]["moves"][f]["source"] == "human" for f in sim.firm_ids)
    assert not any(c["role"].startswith("firm:") for c in sim.llm.calls)


# ------------------------------------------------------------------ shocks
def test_tariff_shock_raises_price_and_cuts_share(tmp_path):
    base = run(tmp_path / "b", rounds=2)
    rec = {"kind": "shock", "round": 2, "at": "round_start", "firm_id": "F1", "target": "tariff_pct",
           "op": "set", "value": 15, "headline": "US raises duty on F1 imports"}
    sh = run(tmp_path / "s", rounds=2, control={"interventions": [rec]})
    assert prices(sh, 1) == prices(base, 1)
    p0, p1 = prices(base, 2)[0], prices(sh, 2)[0]
    assert 1.10 < p1 / p0 < 1.16, "pass-through ~0.9 of a 15% cost rise"
    assert shares(sh, 2)[0] < shares(base, 2)[0] and shares(sh, 2)[1] > shares(base, 2)[1]
    assert sh.history[1]["exogenous"]["M1"]["tariff_pct"]["F1"] == 15
    firm_prompts = [c["user"] for c in sh.llm.calls if c["role"].startswith("firm:")]
    assert any("US raises duty on F1 imports" in u for u in firm_prompts), "headline reaches the firm LLMs"


def test_market_wide_shock_applies_once(tmp_path):
    rec = {"kind": "shock", "round": 1, "firm_id": "*", "target": "input_cost_index", "op": "mul", "value": 1.05}
    sim = run(tmp_path, rounds=1, control={"interventions": [rec]})
    assert sim.history[0]["exogenous"]["M1"]["input_cost_index"] == pytest.approx(1.05)
    assert len([x for x in handled(sim) if x["status"] == "applied"]) == 1


def test_temporary_shock_is_undone_exactly(tmp_path):
    rec = {"kind": "shock", "round": 2, "target": "interest_rate_pct_yr", "op": "add", "value": 2.5,
           "duration_rounds": 1}
    sim = run(tmp_path, rounds=3, control={"interventions": [rec]})
    r = [h["exogenous"]["M1"]["interest_rate_pct_yr"] for h in sim.history]
    assert r == [3.0, 5.5, 3.0]


def test_firm_input_shock_and_bad_records(tmp_path):
    recs = [{"kind": "shock", "round": 1, "firm_id": "F3", "target": "capacity", "op": "mul", "value": 0.9},
            {"kind": "shock", "round": 1, "firm_id": "F3", "target": "capacity", "op": "mul", "value": 0.9,
             "duration_rounds": 2},
            {"kind": "shock", "round": 1, "target": "nonsense", "value": 1},
            {"kind": "shock", "round": 1, "firm_id": "F1", "target": "wildcard", "op": "add", "value": 500,
             "note": "a court fine for a patent dispute"}]
    sim = mk(tmp_path, rounds=1, control={"interventions": recs})
    k0 = sim.compute_x("F3", "M1")["capacity"]
    sim.run()
    h = handled(sim)
    assert [x["status"] for x in h].count("applied") == 1 and [x["status"] for x in h].count("rejected") == 3
    assert sim.history[0]["x"]["F3"]["M1"]["capacity"] == pytest.approx(0.9 * k0)


def test_bad_inbox_file_does_not_stop_the_run(tmp_path):
    sim = mk(tmp_path, rounds=2, control={})
    inbox = os.path.join(sim.out_dir, "control", "inbox")
    with open(os.path.join(inbox, "0_bad.json"), "w") as fh:
        fh.write("{not json")
    C.write_inbox(sim.out_dir, [{"kind": "shock", "target": "growth_pct_yr", "op": "set", "value": 10}])
    sim.run()
    assert os.path.exists(os.path.join(sim.out_dir, "control", "rejected", "0_bad.json"))
    assert sim.history[0]["exogenous"]["M1"]["growth_pct_yr"] == 10


# ------------------------------------------------------------------ replay and export
def test_replay_from_applied_log_reproduces_the_run(tmp_path):
    recs = [{"kind": "shock", "round": 2, "firm_id": "F1", "target": "tariff_pct", "op": "add", "value": 10},
            {"kind": "move", "round": 2, "firm_id": "F2", "move": "Open a service hub in Texas.", "budget_eur_m": 8},
            {"kind": "shock", "round": 3, "target": "growth_pct_yr", "op": "set", "value": 6, "duration_rounds": 1}]
    a = run(tmp_path / "a", rounds=4, control={"interventions": recs})
    with open(os.path.join(a.out_dir, "interventions_applied.json")) as fh:
        plan = json.load(fh)
    assert len(plan) == 3
    b = run(tmp_path / "b", rounds=4, control={"interventions": plan})
    for ra, rb in zip(a.history, b.history):
        assert ra["markets"]["M1"]["prices"] == rb["markets"]["M1"]["prices"]
        assert ra["moves"] == rb["moves"]
    exp = os.path.join(a.out_dir, "export")
    man = json.load(open(os.path.join(exp, "manifest.json")))
    assert man["controls_used"] and man["interventions"] == {"moves": 1, "shocks": 2, "rejected": 0}
    rounds = json.load(open(os.path.join(exp, "rounds.json")))
    assert rounds[1]["move_sources"]["F2"] == "human" and any("Human set F2" in x for x in rounds[1]["interventions"])
    dec = json.load(open(os.path.join(exp, "decisions.json")))
    assert dec["F2"][1]["move_source"] == "human" and dec["F1"][1]["move_source"] == "llm"
    assert os.path.exists(os.path.join(exp, "interventions.csv"))


# ------------------------------------------------------------------ live pause (wait mode) and exit mode
def test_live_pause_wait_mode(tmp_path):
    sim = mk(tmp_path, rounds=3, control={"pause_at": ["2:review"]})
    th = threading.Thread(target=sim.run)
    th.start()
    for _ in range(400):
        st = C.read_status(sim.out_dir)
        if st and st["state"] == "paused":
            break
        time.sleep(0.05)
    assert st["state"] == "paused" and st["round"] == 2 and st["at"] == "review"
    view = json.load(open(os.path.join(sim.out_dir, st["view"])))
    assert view["firms"]["F1"]["llm_move"]["move"] and "price_list" in view["firms"]["F1"]
    C.write_inbox(sim.out_dir, [{"kind": "move", "firm_id": "F3", "move": "Discount spare parts 10%.", "budget_eur_m": 1}])
    C.request_pause(sim.out_dir)   # also pause again at the next point, then release twice
    C.request_resume(sim.out_dir)
    th.join(timeout=60)
    assert not th.is_alive()
    assert sim.history[1]["moves"]["F3"]["source"] == "human"
    assert C.read_status(sim.out_dir)["state"] == "complete"


def test_exit_mode_and_resume(tmp_path):
    sim = mk(tmp_path, rounds=3, control={"pause_at": ["1:round_end"], "pause_mode": "exit"})
    with pytest.raises(C.PauseExit):
        sim.run()
    st = C.read_status(sim.out_dir)
    assert st["state"] == "paused" and st["exited"]
    C.write_inbox(sim.out_dir, [{"kind": "shock", "firm_id": "F2", "target": "tariff_pct", "op": "set", "value": 12}])
    sim2 = Simulation.resume(sim.out_dir)
    sim2.run()
    assert len(sim2.history) == 3
    assert sim2.history[1]["exogenous"]["M1"]["tariff_pct"]["F2"] == 12
    assert C.read_status(sim.out_dir)["state"] == "complete"


def test_stop_ends_after_the_round(tmp_path):
    sim = mk(tmp_path, rounds=5, control={})
    C.request_stop(sim.out_dir)
    sim.run()
    assert len(sim.history) == 1 and C.read_status(sim.out_dir)["state"] == "stopped"


def test_validate_record_errors():
    ok, errs = C.validate_record({"kind": "move", "firm_id": "F1", "move": "x", "budget_eur_m": "lots"}, ["F1"], ["M1"])
    assert errs and not ok
    ok, errs = C.validate_record({"kind": "shock", "target": "tariff_pct", "op": "set", "value": 5, "at": "moves"},
                                 ["F1", "F2"], ["M1"])
    assert not errs and [r["firm_id"] for r in ok] == ["F1", "F2"]
    _, errs = C.validate_record({"kind": "move", "firm_id": "F1", "move": "x", "at": "round_end"}, ["F1"], ["M1"])
    assert errs


# ------------------------------------------------------------------ CLI and HTTP API
def test_cli_queues_and_rejects(tmp_path):
    sim = mk(tmp_path, rounds=1, control={})
    cli = [sys.executable, os.path.join(HERE, "ctl.py"), sim.out_dir]
    C.Controller._status(sim.ctl, "running", 1, "round_start")
    out = subprocess.run(cli + ["move", "F9", "x"], capture_output=True, text=True, cwd=HERE)
    assert out.returncode != 0 and "unknown firm_id" in out.stderr
    out = subprocess.run(cli + ["shock", "tariff_pct", "set", "9", "--firm", "F1"], capture_output=True, text=True, cwd=HERE)
    assert out.returncode == 0, out.stderr
    sim.run()
    assert sim.history[0]["exogenous"]["M1"]["tariff_pct"]["F1"] == 9


def _req(url, method="GET", body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_http_api_pause_move_shock_resume(tmp_path):
    sys.path.insert(0, HERE)
    import serve
    from http.server import ThreadingHTTPServer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(serve.Runs(str(tmp_path))))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    U = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        code, r = _req(U + "/runs", "POST", {"run_id": "ui", "rounds": 2, "mock": True, "dm": True,
                                             "pause_at": ["1:moves"],
                                             "config": {"strategy": PREVIEW_OFF, "report": False}})
        assert code == 201
        for _ in range(600):
            code, st = _req(U + "/runs/ui/status")
            if st.get("state") == "paused":
                break
            time.sleep(0.1)
        assert st["state"] == "paused" and st["accepts"] == ["move", "shock"]
        code, view = _req(U + "/runs/ui/view")
        assert code == 200 and set(view["firms"]) == {"F1", "F2", "F3"}
        code, r = _req(U + "/runs/ui/moves", "POST", {"firm_id": "F1", "move": "Sign a US distributor.", "budget_eur_m": 4})
        assert code == 200 and len(r["accepted"]) == 1
        code, r = _req(U + "/runs/ui/shocks", "POST", [{"target": "tariff_pct", "firm_id": "F2", "op": "set", "value": 8},
                                                        {"target": "bad", "value": 1}])
        assert len(r["accepted"]) == 1 and len(r["rejected"]) == 1
        code, _ = _req(U + "/runs/ui/resume", "POST")
        assert code == 202
        for _ in range(600):
            code, st = _req(U + "/runs/ui/status")
            if st.get("state") in ("complete", "failed"):
                break
            time.sleep(0.1)
        assert st["state"] == "complete"
        code, ivs = _req(U + "/runs/ui/interventions")
        assert {x["kind"] for x in ivs["handled"] if x["status"] == "applied"} == {"move", "shock"}
        code, man = _req(U + "/runs/ui/export/manifest.json")
        assert code == 200 and man["controls_used"]
        assert _req(U + "/runs/ui/export/..%2Fconfig.json")[0] == 400
        assert _req(U + "/runs/ui/pause", "POST")[0] == 409
    finally:
        srv.shutdown()
