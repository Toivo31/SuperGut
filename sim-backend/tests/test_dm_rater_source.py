"""dm.rater_source "decision_model": the decision model sets DC levels; the LLM rater is the fallback."""
import io
import json
from unittest.mock import patch

from sim import Simulation, load_config
from examples.decision_model.project_calm import ProjectCALM

CALM = "python:examples.decision_model.project_calm:ProjectCALM"


def _sim(tmp_path, source="decision_model"):
    cfg = load_config(None, {"llm": {"mock": True}, "output_dir": str(tmp_path), "rounds": 1,
                             "strategy": {"decision_model": CALM},
                             "dm": {"enabled": True, "odds_model": "d20", "outcome_source": "d20",
                                    "rater_source": source, "dynamics": {"rater": True, "events": True}}})
    return Simulation(cfg, run_id="rater")


def fake_service(sent):
    """A /predict stand-in: rating questions favour 'hard' and cost 1.4; scenario questions get flat odds."""
    def respond(req, timeout):
        body = json.loads(req.data)
        sent.append(body)
        rows = []
        for q in body["questions"]:
            n = len(q["choices"])
            if q["question"].endswith("How hard is this move?"):
                rows.append([.05, .15, .6, .15, .05])
            elif "real cost" in q["question"]:
                rows.append([.02, .03, .05, .2, .5, .15, .05])
            else:
                rows.append([1 / n] * n)
        return io.BytesIO(json.dumps({"probabilities": rows, "bundle_id": "test",
                                      "timing_ms": {"total": 5}}).encode())
    return respond


def test_rate_moves_batches_all_moves_in_one_blind_call():
    sent = []
    req = {"moves": {"A": {"move": "Open a sales office in Texas", "aims_at": ["market_access up"], "similar": 1},
                     "B": {"move": "Fund R&D on a quieter pump", "aims_at": ["appeal up"], "similar": 0}},
           "levels": ["routine", "standard", "hard", "very_hard", "near_impossible"],
           "dc_table": {"routine": 10, "standard": 15, "hard": 20, "very_hard": 25, "near_impossible": 30},
           "multipliers": [0.33, 0.5, 0.7, 1.0, 1.4, 2.0, 3.0]}
    with patch("examples.decision_model.project_calm.urlopen", side_effect=fake_service(sent)):
        out = ProjectCALM().rate_moves(req)
    assert len(sent) == 1 and len(sent[0]["questions"]) == 4
    assert out["A"]["level"] == "hard" and out["A"]["dc_expected"] == 20.0
    assert out["A"]["multiplier"] == 1.4
    assert out["_meta"]["model_id"] == "project-calm:test"


def test_round_uses_decision_model_ratings(tmp_path):
    sent = []
    sim = _sim(tmp_path)
    with patch("examples.decision_model.project_calm.urlopen", side_effect=fake_service(sent)):
        sim.run()
    ratings = sim.gm.ratings_log[0]["ratings"]
    assert ratings and all(r["rater"] == "decision_model" and r["level"] == "hard" for r in ratings.values())
    rate_calls = [b for b in sent if b["questions"][0]["question"].endswith("How hard is this move?")]
    assert len(rate_calls) == 1                          # one batched call per round
    assert "state" not in rate_calls[0]["context"] and "budget" not in json.dumps(rate_calls[0])   # blind
    roles = [c.get("role") for c in getattr(sim.llm, "calls", [])]
    assert "dm_rater" not in roles


def test_unreachable_decision_model_falls_back_to_llm_rater(tmp_path):
    sim = _sim(tmp_path)
    with patch("examples.decision_model.project_calm.urlopen", side_effect=OSError("connection refused")):
        sim.run()
    ratings = sim.gm.ratings_log[0]["ratings"]
    assert ratings and all(r["rater"] == "llm" and "used LLM rater" in r["rater_note"] for r in ratings.values())


def test_default_is_llm_rater(tmp_path):
    sim = _sim(tmp_path, source="llm")
    sim.run()
    assert all(r["rater"] == "llm" and "rater_note" not in r for r in sim.gm.ratings_log[0]["ratings"].values())
