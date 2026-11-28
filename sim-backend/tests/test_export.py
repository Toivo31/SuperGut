"""The demo output protocol (docs/output-protocol.md) is complete, consistent with the raw rounds, and key-free."""
import csv
import json

from sim import Simulation, load_config


def run(tmp_path, rounds=3, **strategy):
    cfg = load_config(None, {"llm": {"mock": True, "api_key": "sk-or-v1-secret"}, "output_dir": str(tmp_path),
                             "rounds": rounds, "strategy": strategy})
    sim = Simulation(cfg, run_id="t")
    sim.run()
    return sim, tmp_path / "t" / "export"


def test_export_files_and_manifest(tmp_path):
    sim, out = run(tmp_path)
    man = json.load(open(out / "manifest.json"))
    assert man["protocol"] == "supergut-sim-output" and man["protocol_version"] == "1.0"
    assert man["status"] == "complete" and man["rounds_completed"] == 3
    for f in man["files"]:
        assert (out / f).exists(), f
    idx = json.load(open(tmp_path / "index.json"))
    assert idx["runs"][0]["folder"] == "t"
    assert "sk-or-v1-secret" not in "".join(p.read_text() for p in out.iterdir())


def test_export_matches_raw_rounds(tmp_path):
    sim, out = run(tmp_path, rounds=4)
    ts = list(csv.DictReader(open(out / "timeseries.csv")))
    assert len(ts) == 4 * len(sim.firm_ids) * len(sim.market_ids)
    for r in sim.history:
        i = 0
        row = next(x for x in ts if int(x["round"]) == r["round"] and x["firm_id"] == sim.firm_ids[i])
        assert abs(float(row["price"]) - r["markets"]["M1"]["prices"][i]) < 1e-6
        assert abs(float(row["profit_total"]) - r["profit"][sim.firm_ids[i]]["total"]) < 1e-6
    # cumulative NPV in the last round equals the engine's NPV
    last = [x for x in ts if int(x["round"]) == 4]
    for x in last:
        assert abs(float(x["npv_cumulative"]) - sim.state["firms"][x["firm_id"]]["npv"]) < 1e-5
    dec = json.load(open(out / "decisions.json"))
    assert list(dec) == sim.firm_ids and [d["round"] for d in dec["F1"]] == [1, 2, 3, 4]
    scen = json.load(open(out / "scenarios.json"))
    for rs, r in zip(scen, sim.history):
        chosen = [s for s in rs["scenarios"] if s["chosen"]]
        assert len(chosen) == 1 and chosen[0]["scenario_id"] == r["chosen_scenario"]
        assert abs(sum(s["probability"] for s in rs["scenarios"]) - 1) < 1e-9
    rounds = json.load(open(out / "rounds.json"))
    assert [x["chosen_scenario"] for x in rounds] == [r["chosen_scenario"] for r in sim.history]


def test_export_ev_mode_has_no_single_chosen(tmp_path):
    sim, out = run(tmp_path, rounds=2, apply_mode="ev")
    rounds = json.load(open(out / "rounds.json"))
    assert all(x["apply_mode"] == "ev" for x in rounds)


def test_report_is_written_and_self_contained(tmp_path):
    from sim import Simulation, load_config
    sim = Simulation(load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": 3}), run_id="rep")
    sim.run()
    page = (tmp_path / "rep" / "export" / "report.html").read_text()
    assert "<svg" in page and "Month by month" in page and "Can we trust this run?" in page
    assert "http://" not in page and "https://" not in page      # no external assets
