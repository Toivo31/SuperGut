"""The shipped default runs the dungeon master (dm.enabled, d20 odds, rater + event pool; decided 2026-11-28).
Most tests were written against the legacy flow, so they pin the old defaults here; DM tests opt in explicitly
with {"dm": {"enabled": True, ...}}. test_default_config_runs_the_dm checks the shipped default itself."""
import pytest

from sim import config as _config

LEGACY_DM = {"enabled": False, "odds_model": "logistic", "dynamics": {"rater": False, "events": False}}


@pytest.fixture(autouse=True)
def legacy_dm_defaults(request, monkeypatch):
    if request.node.get_closest_marker("shipped_defaults"):
        yield
        return
    dm = {**_config.DEFAULT_CONFIG["dm"], **{k: v for k, v in LEGACY_DM.items() if k != "dynamics"},
          "dynamics": dict(LEGACY_DM["dynamics"])}
    monkeypatch.setitem(_config.DEFAULT_CONFIG, "dm", dm)
    yield


def pytest_configure(config):
    config.addinivalue_line("markers", "shipped_defaults: run with the shipped config defaults (DM on)")
