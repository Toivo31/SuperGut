"""Opt-in Project CALM bridge to the separate localhost MLX service.

These scores are experimental candidate-relative preferences, not calibrated
market outcome probabilities. No model dependencies are loaded in the simulator.
"""
import json
import math
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class ProjectCALM:
    model_id = 'project-calm'

    def __init__(self, seed=0, url=None, timeout=60):
        self.url = url or os.environ.get('PROJECT_CALM_URL', 'http://127.0.0.1:8765/predict')
        self.timeout = timeout

    def evaluate(self, request):
        scenarios = request['scenarios']
        ids = [scenario['scenario_id'] for scenario in scenarios]
        if len(ids) < 2 or len(set(ids)) != len(ids):
            raise ValueError('CALM needs at least two uniquely identified scenarios')
        choices = ['\n'.join([str(s[key]) for key in ('title', 'narrative', 'cause', 'mechanism')
                              if s.get(key)] + effects_line(s)) for s in scenarios]
        if not all(choice.strip() for choice in choices):
            raise ValueError('Every scenario needs descriptive text')
        # The state grows over the run; if the full context exceeds the scorer's token limit,
        # retry with leaner levels instead of falling back to equal odds.
        for level in range(len(DROP_LEVELS)):
            payload = {'context': build_context(request, level), 'questions': [{
                'question': 'Which candidate scenario is most plausible for next month?',
                'choices': choices,
            }]}
            body = json.dumps(payload, allow_nan=False).encode()
            req = Request(self.url, data=body, headers={'Content-Type': 'application/json'}, method='POST')
            try:
                with urlopen(req, timeout=self.timeout) as response:
                    result = json.load(response)
                break
            except HTTPError as error:
                detail = error.read().decode(errors='replace')
                if error.code != 400 or 'tokens' not in detail or level == len(DROP_LEVELS) - 1:
                    raise
        probabilities = result['probabilities']
        if not isinstance(probabilities, list) or len(probabilities) != 1:
            raise ValueError('Unexpected CALM response shape')
        row = probabilities[0]
        if len(row) != len(ids) or any(isinstance(p, bool) or not isinstance(p, (int, float))
                                      or not math.isfinite(p) or p < 0 for p in row):
            raise ValueError('Invalid CALM probabilities')
        total = sum(row)
        if total <= 0:
            raise ValueError('Empty CALM probability mass')
        return {'schema_version': request['schema_version'], 'round': request['round'],
                'model_id': 'project-calm:' + str(result['bundle_id']),
                'probabilities': {key: p / total for key, p in zip(ids, row)},
                'inference': {key: result[key] for key in ('timing_ms', 'cache') if key in result},
                'notes': 'Experimental candidate-relative scores; uncalibrated for market outcomes.'}


# Keys dropped at each leanness level; the scorer (1536-token limit) never truncates input.
# Level 0 removes detail that repeats other fields (profit_breakdown repeats last_profit,
# my_recent_moves repeats strategic_moves); later levels keep only core firm and market state.
DROP_LEVELS = [
    {'profit_breakdown', 'my_recent_moves', 'firm_id'},
    {'profit_breakdown', 'my_recent_moves', 'firm_id', 'parameters', 'npv_to_date', 'x'},
    {'profit_breakdown', 'my_recent_moves', 'firm_id', 'parameters', 'npv_to_date', 'x',
     'exogenous', 'stocks', 'utilisation'},
]


def build_context(request, level=0):
    """Stable state serialization permits cache reuse for unchanged state/moves.
    Excludes outcomes, IDs, impact previews, code priors and source metadata."""
    return json.dumps({
        'state': compact(request['state'], drop=DROP_LEVELS[level], digits=4 if level == 0 else 3),
        'strategic_moves': {key: {'move': value['move']}
                            for key, value in request.get('strategic_moves', {}).items()},
        'horizon': 'next month',
    }, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def compact(value, drop=DROP_LEVELS[0], digits=4):
    """Round floats and drop the given keys so the state fits the scorer's token limit."""
    if isinstance(value, float):
        return float(f"{value:.{digits}g}") if math.isfinite(value) else value
    if isinstance(value, dict):
        return {key: compact(item, drop, digits) for key, item in value.items() if key not in drop}
    if isinstance(value, list):
        return [compact(item, drop, digits) for item in value]
    return value


def effects_line(scenario, limit=12):
    """The scenario's effects on inputs and stocks as one short line, so the scorer sees what each outcome does,
    not only its story. Empty when the scenario has none (the DM path sends no raw effects)."""
    effects = scenario.get('effects') or []
    if not effects:
        return []
    parts = []
    for e in effects[:limit]:
        value = e.get('value')
        amount = f"x{value:.3g}" if e.get('op') == 'mul' else f"{value:+.3g}" if isinstance(value, (int, float)) else str(value)
        parts.append(f"{e.get('firm_id') or 'market'} {e.get('target') or e.get('input')} {amount}")
    return ['Effects: ' + '; '.join(parts)]
