"""Dashboard rounds preserve diagnostics and reuse saved results after restart."""
import importlib
from pathlib import Path
import uuid

from examples.decision_model.project_calm import ProjectCALM


def test_dashboard_round_diagnostics_and_completed_round_reuse(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    dashboard = importlib.import_module("market_server")
    monkeypatch.setattr(dashboard, "RUNS", tmp_path)
    monkeypatch.setattr(dashboard, "sessions", {})
    calls = []

    def evaluate(self, request):
        calls.append(request)
        ids = [s["scenario_id"] for s in request["scenarios"]]
        return {"schema_version": request["schema_version"], "round": request["round"],
                "model_id": "project-calm:test", "probabilities": {key: 1 / len(ids) for key in ids},
                "inference": {"cache": {"embedding_hits": 2}, "timing_ms": {"total": 7}}}

    monkeypatch.setattr(ProjectCALM, "evaluate", evaluate)
    payload = {"session": str(uuid.uuid4()), "round": 1, "auto": True, "mode": "sample"}
    result = dashboard.advance(payload, mock=True)
    assert result["inference"]["decision"]["cache"]["embedding_hits"] == 2
    assert result["inference"]["llm"]
    assert all(call["cached_tokens"] == 0 for call in result["inference"]["llm"])
    assert dashboard.advance(payload, mock=True) == result
    dashboard.sessions.clear()  # Reopen the checkpoint and saved UI response.
    assert dashboard.advance(payload, mock=True) == result
    assert len(calls) == 1
