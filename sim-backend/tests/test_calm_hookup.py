"""End-to-end check of the Project CALM hookup against a mock /predict server (no Mac, no weights)."""
import json
import os

from tools.verify_calm import MockCALM, check_run, mock_scores, run_sim


def test_calm_decides_every_round_and_its_scores_are_used(tmp_path):
    with MockCALM() as m:
        run_dir, sim = run_sim(m.url, 2, str(tmp_path))
    ok, lines, rows = check_run(run_dir)
    assert ok, lines
    assert len(m.requests) == 2
    req = m.requests[0]
    assert set(req) == {"context", "questions"} and "code_prior" not in json.dumps(req)
    ctx = json.loads(req["context"])
    assert set(ctx) == {"state", "strategic_moves", "horizon"}
    r1 = sim.history[0]
    expect = mock_scores(req["questions"][0]["choices"])
    got = [r1["probabilities"][s["scenario_id"]] for s in r1["scenarios"]]
    assert all(abs(a - b) < 1e-9 for a, b in zip(got, expect))


def test_token_limit_rejection_is_logged_as_fallback(tmp_path):
    with MockCALM(max_tokens=50) as m:
        run_dir, _ = run_sim(m.url, 1, str(tmp_path))
    ok, lines, rows = check_run(run_dir)
    assert not ok and not rows[0]["calm"]
    assert "HTTPError" in rows[0]["warning"] and "fallback" in rows[0]["warning"]


def test_unreachable_service_is_logged_as_fallback(tmp_path):
    run_dir, _ = run_sim("http://127.0.0.1:9/predict", 1, str(tmp_path))
    ok, _, rows = check_run(run_dir)
    assert not ok and rows[0]["warning"]


def test_check_run_without_export(tmp_path):
    ok, lines, _ = check_run(str(tmp_path))
    assert not ok and "rounds.json" in lines[0]
