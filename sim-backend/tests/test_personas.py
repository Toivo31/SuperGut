import json

from sim import Simulation, load_config


def test_persona_is_private_and_activates_on_configured_round(tmp_path):
    persona = {'name': 'Rocket Man', 'instructions': 'Build a moon base', 'active_from_round': 2}
    sim = Simulation(load_config(overrides={'llm': {'mock': True}, 'output_dir': str(tmp_path),
        'strategy': {'preview_horizon_months': 0, 'firm_personas': {'F1': persona}}}), run_id='persona')
    sim.step()
    sim.step()
    calls = [c for c in sim.llm.calls if c['role'] == 'firm:F1']
    assert 'persona' not in json.loads(calls[0]['user'].split('):\n', 1)[1])['private']
    assert json.loads(calls[1]['user'].split('):\n', 1)[1])['private']['persona'] == persona
    assert 'persistent persona' in calls[1]['system']
    for call in sim.llm.calls:
        if call['role'] == 'firm:F2':
            assert 'Rocket Man' not in call['user']
