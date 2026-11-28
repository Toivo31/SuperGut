"""CLI: python run.py [--config my.json] [--rounds 3] [--mock] [--apply-mode sample|ev] [--decision uniform|random|http|python:mod:Cls] [--no-decision-model]
Human controls (docs/control-protocol.md): [--dm] [--control] [--interventions plan.json] [--pause-at 6:moves ...] [--pause-every moves] [--pause-mode wait|exit]
Exit codes: 0 done, 3 paused in exit mode (add records, then --resume)."""
import argparse
import json
import sys

from sim import Simulation, load_config
from sim.control import PauseExit

ap = argparse.ArgumentParser()
ap.add_argument("--config")
ap.add_argument("--rounds", type=int)
ap.add_argument("--mock", action="store_true", help="canned LLM outputs, no network, no cost")
ap.add_argument("--apply-mode", choices=["sample", "ev"])
ap.add_argument("--decision", help="uniform | random | http | python:module:ClassName")
ap.add_argument("--no-decision-model", action="store_true", help="switch the decision model off; use the fallback")
ap.add_argument("--run-id")
ap.add_argument("--firm-model", help="OpenRouter model for the firm agents, e.g. anthropic/claude-haiku-5.5")
ap.add_argument("--judge-model", help="OpenRouter model for the judge: scenario writer, evaluator, DM roles")
ap.add_argument("--resume", help="continue a killed live run from runs/<id>/checkpoint.pkl (give the run folder)")
ap.add_argument("--dm", action="store_true", help="dungeon master on (the default since 2026-11-28; kept for old scripts)")
ap.add_argument("--no-dm", action="store_true", help="legacy flow: dungeon master off, effects straight from the evaluator LLM")
ap.add_argument("--control", action="store_true", help="enable human controls: the control inbox and pause file")
ap.add_argument("--interventions", help="JSON file: a list of planned move/shock records (implies --control)")
ap.add_argument("--pause-at", action="append", default=[], help="round:point, e.g. 6:moves (implies --control)")
ap.add_argument("--pause-every", action="append", default=[], help="pause at this point every round (implies --control)")
ap.add_argument("--pause-mode", choices=["wait", "exit"], help="wait (default) or exit with a checkpoint at round ends")
a = ap.parse_args()
ov = {}
if a.rounds: ov["rounds"] = a.rounds
if a.mock: ov.setdefault("llm", {})["mock"] = True
if a.firm_model: ov.setdefault("llm", {})["firm_model"] = a.firm_model
if a.judge_model: ov.setdefault("llm", {})["judge_model"] = a.judge_model
if a.apply_mode: ov.setdefault("strategy", {})["apply_mode"] = a.apply_mode
if a.decision: ov.setdefault("strategy", {})["decision_model"] = a.decision
if a.no_decision_model: ov.setdefault("strategy", {})["decision_model_enabled"] = False
if a.dm: ov.setdefault("dm", {})["enabled"] = True
if a.no_dm: ov.setdefault("dm", {})["enabled"] = False
if a.control or a.interventions or a.pause_at or a.pause_every or a.pause_mode:
    c = ov.setdefault("control", {})
    c["enabled"] = True
    if a.interventions:
        with open(a.interventions) as fh:
            plan = json.load(fh)
        c["interventions"] = plan if isinstance(plan, list) else plan.get("records", [plan])
    if a.pause_at: c["pause_at"] = a.pause_at
    if a.pause_every: c["pause_every"] = a.pause_every
    if a.pause_mode: c["pause_mode"] = a.pause_mode
if a.resume:
    sim = Simulation.resume(a.resume)
    print(f"resuming {sim.run_id} after round {len(sim.history)}")
else:
    cfg = load_config(a.config, ov)
    sim = Simulation(cfg, run_id=a.run_id)
try:
    s = sim.run()
except PauseExit as e:
    print(str(e))
    sys.exit(3)
print(json.dumps({k: s[k] for k in ("run_id", "rounds", "npv", "llm_cost_usd", "llm_calls", "llm_fallbacks")}, indent=1))
print("calibration:", json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in s["calibration"].items()}))
for r in s["timeseries"]:
    print(r["round"], r["firm_id"], f"p={r['price_M1']:.4f} s={r['share_M1']:.4f} profit={r['profit']:.3f} scen={r['chosen_scenario']} | {r['move'][:70]}")
