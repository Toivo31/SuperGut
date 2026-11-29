import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest
from sim.llm import BudgetExceeded


def test_experiment_reserves_retries_and_blocks_before_network(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2]))
    module = importlib.import_module('experiments.persona_run')
    sent = []
    client = SimpleNamespace(cfg={'model': 'google/gemini-2.5-flash-lite', 'max_tokens': 100},
                             _post=lambda messages, model: sent.append(messages))
    capped = module.CappedClient(client, cap=0.00055)
    messages = [{'role': 'user', 'content': 'x'}]
    capped.post(messages)
    capped.post(messages)
    with pytest.raises(BudgetExceeded):
        capped.post(messages)
    assert len(sent) == 2
    with pytest.raises(RuntimeError, match='rates only cover'):
        capped.post(messages, 'other-model')
    assert len(sent) == 2
