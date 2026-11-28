"""CLI: python run.py [--config my.json] [--rounds 3] [--mock] [--apply-mode sample|ev] [--decision uniform|random|http|python:mod:Cls] [--no-decision-model]"""
import argparse
import json

from sim import Simulation, load_config

ap = argparse.ArgumentParser()
ap.add_argument("--config")
ap.add_argument("--rounds", type=int)
ap.add_argument("--mock", action="store_true", help="canned LLM outputs, no network, no cost")
ap.add_argument("--apply-mode", choices=["sample", "ev"])
ap.add_argument("--decision", help="uniform | random | http | python:module:ClassName")
ap.add_argument("--no-decision-model", action="store_true", help="switch the decision model off; use the fallback")
ap.add_argument("--run-id")
ap.add_argument("--resume", help="continue a killed live run from runs/<id>/checkpoint.pkl (give the run folder)")
a = ap.parse_args()
ov = {}
if a.rounds: ov["rounds"] = a.rounds
if a.mock: ov.setdefault("llm", {})["mock"] = True
if a.apply_mode: ov.setdefault("strategy", {})["apply_mode"] = a.apply_mode
if a.decision: ov.setdefault("strategy", {})["decision_model"] = a.decision
if a.no_decision_model: ov.setdefault("strategy", {})["decision_model_enabled"] = False
if a.resume:
    sim = Simulation.resume(a.resume)
    print(f"resuming {sim.run_id} after round {len(sim.history)}")
else:
    cfg = load_config(a.config, ov)
    sim = Simulation(cfg, run_id=a.run_id)
s = sim.run()
print(json.dumps({k: s[k] for k in ("run_id", "rounds", "npv", "llm_cost_usd", "llm_calls", "llm_fallbacks")}, indent=1))
print("calibration:", json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in s["calibration"].items()}))
for r in s["timeseries"]:
    print(r["round"], r["firm_id"], f"p={r['price_M1']:.4f} s={r['share_M1']:.4f} profit={r['profit']:.3f} scen={r['chosen_scenario']} | {r['move'][:70]}")
