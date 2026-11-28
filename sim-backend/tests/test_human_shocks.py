"""Human shocks (docs/control-protocol.md, part 2): exogenous events a person injects at a pause point.
All runs use the mock LLM and the DM, so they are free and deterministic."""
import json
import os
import subprocess
import sys
import threading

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


def test_bad_inbox_shock_does_not_stop_the_run(tmp_path):
    sim = mk(tmp_path, rounds=2, control={})
    C.write_inbox(sim.out_dir, [{"kind": "shock", "target": "growth_pct_yr", "op": "set", "value": 10},
                                {"kind": "shock", "target": "tariff_pct", "op": "set", "value": "high"}])
    sim.run()
    assert sim.history[0]["exogenous"]["M1"]["growth_pct_yr"] == 10
    assert any(x["status"] == "rejected" and "value" in x["reason"] for x in handled(sim))


def test_shocks_replay_and_export(tmp_path):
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
    man = json.load(open(os.path.join(a.out_dir, "export", "manifest.json")))
    assert man["interventions"] == {"moves": 1, "shocks": 2, "rejected": 0}
    rounds = json.load(open(os.path.join(a.out_dir, "export", "rounds.json")))
    assert any(x.startswith("Shock: tariff_pct for F1 0 -> 10") for x in rounds[1]["interventions"])
    assert any("ended" in x for x in rounds[3]["interventions"])


def test_shock_after_exit_resume(tmp_path):
    sim = mk(tmp_path, rounds=3, control={"pause_at": ["1:round_end"], "pause_mode": "exit"})
    with pytest.raises(C.PauseExit):
        sim.run()
    C.write_inbox(sim.out_dir, [{"kind": "shock", "firm_id": "F2", "target": "tariff_pct", "op": "set", "value": 12}])
    sim2 = Simulation.resume(sim.out_dir)
    sim2.run()
    assert sim2.history[1]["exogenous"]["M1"]["tariff_pct"]["F2"] == 12


def test_shock_validation():
    ok, errs = C.validate_record({"kind": "shock", "target": "tariff_pct", "op": "set", "value": 5, "at": "moves"},
                                 ["F1", "F2"], ["M1"])
    assert not errs and [r["firm_id"] for r in ok] == ["F1", "F2"]
    _, errs = C.validate_record({"kind": "shock", "target": "capacity", "op": "mul", "value": 0.9}, ["F1"], ["M1"])
    assert errs and "firm_id" in errs[0]


def test_cli_shock(tmp_path):
    sim = mk(tmp_path, rounds=1, control={})
    C.Controller._status(sim.ctl, "running", 1, "round_start")
    out = subprocess.run([sys.executable, os.path.join(HERE, "ctl.py"), sim.out_dir, "shock", "tariff_pct", "set", "9",
                          "--firm", "F1"], capture_output=True, text=True, cwd=HERE)
    assert out.returncode == 0, out.stderr
    sim.run()
    assert sim.history[0]["exogenous"]["M1"]["tariff_pct"]["F1"] == 9


def test_http_shocks_route(tmp_path):
    sys.path.insert(0, HERE)
    import serve
    from http.server import ThreadingHTTPServer
    import urllib.request
    d = tmp_path / "x"
    sim = mk(tmp_path, run_id="x", rounds=1, control={})
    C.Controller._status(sim.ctl, "running", 1, "round_start")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), serve.make_handler(serve.Runs(str(tmp_path))))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        body = json.dumps([{"target": "tariff_pct", "firm_id": "F2", "op": "set", "value": 8},
                           {"target": "bad", "value": 1}]).encode()
        rq = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/runs/x/shocks", data=body, method="POST")
        with urllib.request.urlopen(rq, timeout=10) as resp:
            r = json.loads(resp.read())
        assert len(r["accepted"]) == 1 and len(r["rejected"]) == 1
    finally:
        srv.shutdown()
    sim.run()
    assert sim.history[0]["exogenous"]["M1"]["tariff_pct"]["F2"] == 8
    assert os.path.isdir(d)
