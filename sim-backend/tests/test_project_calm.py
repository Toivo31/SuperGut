"""Exercise the HTTP bridge without loading MLX or weights."""
import copy
import io
import json
from unittest.mock import patch
import pytest
from examples.decision_model.project_calm import ProjectCALM


def request():
    return {'schema_version': '0.1', 'round': 3, 'state': {'cash': 10},
            'strategic_moves': {'F1': {'move': 'Invest in R&D', 'rationale': 'private'}},
            'scenarios': [{'scenario_id': 's2', 'title': 'Delay', 'narrative': 'Delivery slips.', 'code_prior': .9},
                          {'scenario_id': 's1', 'title': 'Success', 'narrative': 'Delivery improves.', 'impact_preview': {'oracle': 7}}]}


def test_order_identity_and_state_serialization():
    sent = []
    def respond(req, timeout):
        sent.append(json.loads(req.data))
        return io.BytesIO(json.dumps({'probabilities': [[.25, .75]], 'bundle_id': 'sealed-a',
                                     'cache': {'embedding_hits': 1}, 'timing_ms': {'total': 8}}).encode())
    with patch('examples.decision_model.project_calm.urlopen', side_effect=respond):
        model = ProjectCALM();a = request();result = model.evaluate(a)
        b = copy.deepcopy(a);b['round'] += 1;b['scenarios'].reverse();model.evaluate(b)
    assert result['probabilities'] == {'s2': .25, 's1': .75}
    assert result['inference'] == {'cache': {'embedding_hits': 1}, 'timing_ms': {'total': 8}}
    assert result['round'] == 3 and result['model_id'] == 'project-calm:sealed-a'
    assert sent[0]['context'] == sent[1]['context']
    assert 'private' not in sent[0]['context'] and 'code_prior' not in json.dumps(sent[0])
    assert 'impact_preview' not in json.dumps(sent[0])
    assert sent[0]['questions'][0]['choices'][0] == 'Delay\nDelivery slips.'


def test_invalid_probability_response_raises_for_existing_simulator_fallback():
    payload = io.BytesIO(b'{"probabilities":[[true,0]],"bundle_id":"bad"}')
    with patch('examples.decision_model.project_calm.urlopen', return_value=payload):
        with pytest.raises(ValueError, match='Invalid CALM'):
            ProjectCALM().evaluate(request())
