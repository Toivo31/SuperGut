"""Twelve-month persona experiment; requires live OpenRouter and a local CALM service."""
import argparse
import copy
import json
from pathlib import Path
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sim-backend'))
from sim import Simulation, load_config
from sim.llm import BudgetExceeded
from examples.decision_model.project_calm import ProjectCALM


def compact_state(state):
    """Deliberate input reduction for CALM's 1536-token training limit.

    Keep current economic state; omit logs, duplicated profit breakdowns,
    lifetime NPV and parameter descriptions. No outcomes or priors are added.
    """
    def rounded(value):
        if isinstance(value, dict):
            return {k: rounded(v) for k, v in value.items()}
        if isinstance(value, list):
            return [rounded(v) for v in value]
        if isinstance(value, float):
            return round(value, 3)
        return value
    return rounded({'round': state['round'],
        'firms': {f: {k: v[k] for k in ('cash', 'x', 'last_profit') if k in v}
                  for f, v in state['firms'].items()},
        'markets': {m: {k: v[k] for k in ('prices', 'shares') if k in v}
                    for m, v in state['markets'].items()},
        'exogenous': {m: {k: v[k] for k in ('tariff_pct', 'input_cost_index', 'growth_pct_yr') if k in v}
                      for m, v in state['exogenous'].items()}})


class CompactCALM(ProjectCALM):
    def evaluate(self, request):
        reduced = dict(request, state=compact_state(request['state']))
        return super().evaluate(reduced)


class CappedClient:
    """Reserve worst-case token charges before each paid attempt, including retries.

    Rates are checked against OpenRouter's live model catalog by the deployer.
    UTF-8 bytes conservatively bound prompt tokens, plus message framing.
    No tools, web search, reasoning mode, or cache-write surcharge is enabled.
    """
    def __init__(self, client, cap=0.50):
        self.client, self.cap, self.reserved = client, cap, 0.0
        self.lock = threading.Lock()
        self.original = client._post

    def post(self, messages, model=None):
        if (model or self.client.cfg['model']) != 'google/gemini-2.5-flash-lite':
            raise RuntimeError('Budget reservation rates only cover Gemini Flash Lite')
        prompt_upper = len(json.dumps(messages, ensure_ascii=False).encode()) + 2048
        upper = prompt_upper * 0.0000001 + self.client.cfg['max_tokens'] * 0.0000004
        with self.lock:
            if self.reserved + upper > self.cap:
                raise BudgetExceeded('Experiment request reservation cap reached')
            self.reserved += upper
        return self.original(messages, model)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--rounds', type=int, default=12)
    parser.add_argument('--output', default='experiment_results')
    parser.add_argument('--resume', action='store_true', help='Continue the saved run to --rounds, preserving reservations')
    parser.add_argument('--mock', action='store_true', help='Canned agents and code priors; pipeline test only')
    args = parser.parse_args()
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    personas = json.loads((ROOT / 'experiments/personas.json').read_text())
    cfg = load_config(overrides={'seed': 42, 'rounds': args.rounds, 'output_dir': str(output),
        'llm': {'mock': args.mock, 'model': 'google/gemini-2.5-flash-lite',
                'role_models': {}, 'max_tokens': 4500, 'budget_usd_per_run': 0.50,
                'retries': 1, 'prompt_cache': False},
        'strategy': {'firm_personas': personas, 'preview_horizon_months': 120,
                     'decision_model': 'prior' if args.mock else 'python:experiments.persona_run:CompactCALM'},
        'dm': {'enabled': True, 'odds_model': 'd20', 'outcome_source': 'd20',
               'dynamics': {'rater': True, 'events': True}}})
    cfg['llm']['role_models'] = {}
    prior_reservation = 0.0
    if args.resume:
        prior = json.loads((output/'accounting.json').read_text())
        if bool(prior['mock']) != args.mock:
            raise ValueError('Resume must preserve the original mock/live mode')
        sim = Simulation.resume(str(output/'personas'))
        sim.out_dir = str(output/'personas')
        sim.cfg['output_dir'] = str(output)
        sim.cfg['rounds'] = args.rounds
        sim.cfg['strategy']['decision_model'] = cfg['strategy']['decision_model']
        cfg = sim.cfg
        prior_reservation = prior['openrouter_reservation_usd']
    else:
        if (output/'personas').exists():
            raise FileExistsError('Existing run: use --resume or a fresh output directory')
        sim = Simulation(cfg, run_id='personas', decision_model=None if args.mock else CompactCALM(timeout=120))
    capped = CappedClient(sim.llm, cap=max(0, 0.50-prior_reservation))
    sim.llm._post = capped.post
    # The bound budget wrapper has a lock; checkpoints store the original method.
    Path(sim.out_dir).mkdir(parents=True, exist_ok=True)
    saved_cfg = copy.deepcopy(cfg)
    saved_cfg['llm']['api_key'] = '<redacted>'
    (Path(sim.out_dir)/'config.json').write_text(json.dumps(saved_cfg, indent=2))
    (Path(sim.out_dir)/'calibration.json').write_text(json.dumps(sim.cal, indent=2, default=float))
    rows = json.loads((output/'timeline.json').read_text()) if args.resume else []
    if len(rows) != len(sim.history):
        raise ValueError('Saved history and validated timeline disagree; inspect the failed round')
    try:
        for month in range(len(rows)+1, args.rounds+1):
            started = time.monotonic()
            record = sim.step()
            decision = record['decision_response']
            if not args.mock and (decision.get('fallback_used') or any(c.get('fallback') for c in record['llm_calls'])):
                raise RuntimeError(f'Month {month} used a fallback; inspect saved logs before continuing')
            rows.append({'month': month, 'elapsed_s': round(time.monotonic()-started, 3),
                'scorer': decision['model_id'], 'inference': decision.get('inference', {}),
                'moves': record['moves'], 'dm': record.get('dm'), 'profit': record['profit'],
                'prices': record['markets']['M1']['prices'], 'shares': record['markets']['M1']['shares'],
                'chosen_scenario': record['chosen_scenario'], 'probabilities': record['probabilities']})
            sim.llm._post = capped.original
            sim._checkpoint()
            sim.llm._post = capped.post
            (output/'timeline.json').write_text(json.dumps(rows, indent=2, default=float))
            print(json.dumps({'month': month, 'elapsed_s': rows[-1]['elapsed_s'],
                              'cost_usd': sim.llm.cost_usd, 'reserved_usd': prior_reservation+capped.reserved}), flush=True)
    finally:
        sim.llm._post = capped.original
        sim._checkpoint()
        (output/'accounting.json').write_text(json.dumps({'openrouter_actual_usd': sim.llm.cost_usd,
            'openrouter_reservation_usd': prior_reservation+capped.reserved, 'completed_months': len(rows),
            'mock': args.mock, 'personas': personas}, indent=2))
    (Path(sim.out_dir)/'summary.json').write_text(json.dumps(sim.summary(), indent=2, default=float))
    sim._export("complete")


if __name__ == '__main__':
    main()
