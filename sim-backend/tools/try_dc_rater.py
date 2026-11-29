"""Live check of the decision model as DC rater, against a running service (default http://127.0.0.1:8765/predict).

    python tools/try_dc_rater.py [--url URL] [--no-round]

1. Rates 10 moves, from routine to absurd, in one batched call, and prints level, expected DC, multiplier, time.
2. Runs one sim round (mock LLM firms/narrator, real decision model for the rater and the scenario pick) and
   prints who rated each move. Exit code 0 only if both used the decision model."""
import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.decision_model.project_calm import ProjectCALM  # noqa: E402
from sim.params import P  # noqa: E402
from sim.rater import RATER_LEVELS  # noqa: E402

MOVES = [
    ("Run a two-week sales push with existing key accounts", "customer_base up"),
    ("Hire two field service engineers in Ohio", "customer_base up"),
    ("Open a sales and service office in Texas", "market_access up"),
    ("Renegotiate steel supply contracts for a 3% unit-cost cut", "marginal_cost up"),
    ("Fund R&D on a quieter, more efficient dosing pump", "appeal up"),
    ("Build a second assembly line in Brno", "capacity up"),
    ("Acquire a large US rival with borrowed money", "market_access up"),
    ("Launch a consumer smartphone brand", "appeal up"),
    ("Cut unit cost to zero with a perpetual-motion pump", "marginal_cost up"),
    ("Build a separator plant on Mars", "capacity up"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8765/predict")
    ap.add_argument("--no-round", action="store_true")
    a = ap.parse_args()
    labels = "ABCDEFGHIJ"
    req = {"moves": {labels[i]: {"move": m, "aims_at": [aim], "similar": 0} for i, (m, aim) in enumerate(MOVES)},
           "levels": list(RATER_LEVELS), "dc_table": dict(P("dc_table")), "multipliers": list(P("rater_menu"))}
    t0 = time.perf_counter()
    out = ProjectCALM(url=a.url, timeout=300).rate_moves(req)
    secs = time.perf_counter() - t0
    print(f"rate_moves: {len(MOVES)} moves in one call, {secs:.1f} s, model {out['_meta']['model_id']}")
    for i, (m, _) in enumerate(MOVES):
        r = out[labels[i]]
        top = max(r["level_probs"], key=r["level_probs"].get)
        print(f"  {r['level']:<16} DC {r['dc_expected']:5.1f}  x{r['multiplier']:<4} (top {top} "
              f"{r['level_probs'][top]:.0%})  {m}")
    ok = True
    if not a.no_round:
        from sim import Simulation, load_config
        cfg = load_config(None, {"llm": {"mock": True}, "output_dir": tempfile.mkdtemp(), "rounds": 1,
                                 "strategy": {"decision_model": "python:examples.decision_model.project_calm:ProjectCALM"},
                                 "dm": {"enabled": True, "odds_model": "d20", "outcome_source": "d20",
                                        "rater_source": "decision_model", "dynamics": {"rater": True, "events": True}}})
        import os
        os.environ["PROJECT_CALM_URL"] = a.url
        sim = Simulation(cfg, run_id="try_dc_rater")
        t0 = time.perf_counter()
        sim.run()
        print(f"\nsim round (mock LLM): {time.perf_counter() - t0:.1f} s")
        for f, r in sim.gm.ratings_log[0]["ratings"].items():
            print(f"  {f}: rater={r['rater']} level={r['level']} x{r['multiplier']} {r.get('rater_note', '')}")
            ok &= r["rater"] == "decision_model"
        rnd = sim.history[0]
        resp = rnd.get("decision_response") or {}
        print("  scenario pick:", resp.get("model_id"), "fallback" if resp.get("fallback_used") else "ok",
              rnd.get("probability_warning") or "")
        ok &= str(resp.get("model_id", "")).startswith("project-calm") and not resp.get("fallback_used")
    print("\nRESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
